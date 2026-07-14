"""Vigilancia de la carpeta de descargas y organizacion automatica de archivos."""

import hashlib
import json
import queue
import shutil
import threading
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

import paths
from classifier import Classifier, ConfigManager, Resultado
from renamer import construir_nombre_con_fecha, construir_nombre_simple, nombre_unico
from detectors import data as det_data
from detectors import document as det_doc
from detectors import executable as det_exec
from detectors import image as det_image


class Organizador:
    def __init__(self, config_manager: ConfigManager):
        self.cm = config_manager
        self.clasificador = Classifier(config_manager)

        self._cola: "queue.Queue[Path]" = queue.Queue()
        self._en_proceso = set()
        self._lock = threading.Lock()
        self._pausado = threading.Event()
        self._detener = threading.Event()
        self._hash_cache = {}  # Path(carpeta) -> {sha256: Path(archivo)}

        self._observer: Optional[Observer] = None
        self._hilo_trabajador: Optional[threading.Thread] = None
        self._hilo_reescaneo: Optional[threading.Thread] = None
        self._hilo_control: Optional[threading.Thread] = None

    # ---------------- control ----------------
    # No hay icono de bandeja en Chrome OS Flex (Crostini no soporta el
    # protocolo de systray), asi que pausar/reanudar se controla con un
    # archivo bandera que puede tocar cualquier proceso (p. ej. el panel
    # de control abierto desde el menu de aplicaciones).

    def pausar(self):
        self._pausado.set()
        try:
            paths.pausa_flag_file().touch()
        except OSError:
            pass

    def reanudar(self):
        self._pausado.clear()
        try:
            paths.pausa_flag_file().unlink(missing_ok=True)
        except OSError:
            pass

    def esta_pausado(self) -> bool:
        return self._pausado.is_set()

    def debe_salir(self) -> bool:
        return self._detener.is_set()

    def estado(self) -> dict:
        return {
            "carpeta": str(self.cm.carpeta_vigilada),
            "pausado": self.esta_pausado(),
            "pendientes": self._cola.qsize(),
        }

    def iniciar(self):
        carpeta = self.cm.carpeta_vigilada
        carpeta.mkdir(parents=True, exist_ok=True)

        if paths.pausa_flag_file().exists():
            self._pausado.set()

        self._hilo_trabajador = threading.Thread(target=self._bucle_trabajador, daemon=True)
        self._hilo_trabajador.start()

        handler = _Handler(self)
        self._observer = Observer()
        self._observer.schedule(handler, str(carpeta), recursive=False)
        self._observer.start()

        self._hilo_reescaneo = threading.Thread(target=self._bucle_reescaneo, daemon=True)
        self._hilo_reescaneo.start()

        self._hilo_control = threading.Thread(target=self._bucle_control, daemon=True)
        self._hilo_control.start()

        self._escanear_carpeta()
        self.log(f"Organizador iniciado. Vigilando: {carpeta}")

    def detener(self):
        self._detener.set()
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=5)
        self.log("Organizador detenido.")

    def _bucle_control(self):
        """Sincroniza el estado con archivos en disco para que un panel de
        control externo (sin icono de bandeja) pueda pausar/reanudar, pedir
        que la app se detenga, y leer el estado actual sin acceso directo a
        este proceso."""
        while not self._detener.is_set():
            if paths.detener_flag_file().exists():
                try:
                    paths.detener_flag_file().unlink(missing_ok=True)
                except OSError:
                    pass
                self.detener()
                break

            flag_activo = paths.pausa_flag_file().exists()
            if flag_activo and not self._pausado.is_set():
                self._pausado.set()
            elif not flag_activo and self._pausado.is_set():
                self._pausado.clear()

            try:
                with open(paths.state_file(), "w", encoding="utf-8") as f:
                    json.dump(self.estado(), f)
            except OSError:
                pass

            time.sleep(2)

    # ---------------- logging ----------------

    def log(self, mensaje: str):
        carpeta = self.cm.carpeta_vigilada
        log_path = paths.log_file_for(carpeta)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"[{timestamp}] {mensaje}\n")
        except Exception:
            pass

    # ---------------- deteccion de nuevos archivos ----------------

    def encolar(self, ruta: Path):
        with self._lock:
            if ruta in self._en_proceso:
                return
            self._en_proceso.add(ruta)
        self._cola.put(ruta)

    def _escanear_carpeta(self):
        carpeta = self.cm.carpeta_vigilada
        try:
            for item in carpeta.iterdir():
                if item.is_file():
                    self.encolar(item)
        except FileNotFoundError:
            pass

    def _bucle_reescaneo(self):
        """Red de seguridad: por si watchdog pierde algun evento en el contenedor Linux."""
        while not self._detener.is_set():
            time.sleep(30)
            if not self._pausado.is_set():
                self._escanear_carpeta()

    # ---------------- procesamiento ----------------

    def _bucle_trabajador(self):
        while not self._detener.is_set():
            try:
                ruta = self._cola.get(timeout=1)
            except queue.Empty:
                continue

            if self._pausado.is_set():
                time.sleep(1)
                self._cola.put(ruta)
                continue

            try:
                self._procesar(ruta)
            except Exception:
                self.log(f"ERROR inesperado procesando '{ruta.name}': {traceback.format_exc(limit=2)}")
            finally:
                with self._lock:
                    self._en_proceso.discard(ruta)

    def _procesar(self, ruta: Path):
        if not ruta.exists() or ruta.is_dir():
            return

        nombre = ruta.name
        carpeta_vigilada = self.cm.carpeta_vigilada

        if ruta.parent != carpeta_vigilada:
            return  # solo se organiza el nivel superior de la carpeta vigilada

        if self.clasificador.debe_ignorarse(nombre):
            return

        if not self._esperar_estabilidad(ruta):
            return

        if not ruta.exists():
            return

        resultado = self.clasificador.clasificar(ruta)
        categoria = resultado.categoria

        destino_dir = carpeta_vigilada / categoria
        destino_dir.mkdir(parents=True, exist_ok=True)

        valido, razon_error = self._validar_archivo(ruta, resultado)
        if not valido:
            self._mover_a_errores(ruta, razon_error)
            return

        try:
            sha = self._sha256(ruta)
        except Exception as e:
            self._mover_a_errores(ruta, f"no se pudo leer el archivo para calcular su hash: {e}")
            return

        existente = self._buscar_duplicado(destino_dir, sha)
        if existente is not None:
            self._resolver_duplicado(ruta, existente, sha)
            return

        nuevo_nombre = self._construir_nombre(ruta, resultado)
        nombre_final = nombre_unico(destino_dir, nuevo_nombre)
        destino_final = destino_dir / nombre_final

        shutil.move(str(ruta), str(destino_final))
        self._registrar_hash(destino_dir, sha, destino_final)
        self.log(f"MOVIDO '{nombre}' -> '{categoria}/{nombre_final}' ({resultado.razon})")

    def _esperar_estabilidad(self, ruta: Path) -> bool:
        """Espera a que el tamano del archivo deje de cambiar (descarga en curso)."""
        tiempo_max = self.cm.tiempo_estabilidad
        transcurrido = 0
        anterior = -1

        while transcurrido <= tiempo_max:
            if not ruta.exists():
                return False
            try:
                actual = ruta.stat().st_size
            except OSError:
                return False

            if actual == anterior:
                return True

            anterior = actual
            time.sleep(1)
            transcurrido += 1

        try:
            return ruta.exists() and ruta.stat().st_size == anterior
        except OSError:
            return False

    def _validar_archivo(self, ruta: Path, resultado: Resultado) -> Tuple[bool, str]:
        try:
            if resultado.estrategia == "fecha_exif" or resultado.categoria == "fotos":
                if not det_image.es_imagen_valida(ruta):
                    return False, "imagen corrupta o ilegible"
            elif resultado.estrategia == "contenido_documento":
                if not det_doc.es_documento_valido(ruta):
                    return False, "documento corrupto o ilegible"
            elif resultado.estrategia == "tema_datos":
                if not det_data.es_datos_valido(ruta):
                    return False, "archivo de datos corrupto o con formato invalido"
        except Exception as e:
            return False, f"error validando el archivo: {e}"
        return True, ""

    def _construir_nombre(self, ruta: Path, resultado: Resultado) -> str:
        ext = ruta.suffix
        estrategia = resultado.estrategia

        try:
            if estrategia == "captura":
                dt = datetime.fromtimestamp(ruta.stat().st_ctime)
                return construir_nombre_con_fecha(dt, ruta.stem, ext)

            if estrategia == "fecha_exif":
                dt = det_image.fecha_exif_o_mtime(ruta)
                return construir_nombre_con_fecha(dt, ruta.stem, ext)

            if estrategia == "fecha":
                dt = datetime.fromtimestamp(ruta.stat().st_mtime)
                return construir_nombre_con_fecha(dt, ruta.stem, ext)

            if estrategia == "producto":
                nombre_prod = det_exec.nombre_producto(ruta)
                return construir_nombre_simple(nombre_prod, ext)

            if estrategia == "tema_datos":
                tema = det_data.tema_datos(ruta)
                dt = datetime.fromtimestamp(ruta.stat().st_mtime)
                return construir_nombre_con_fecha(dt, tema, ext)

            if estrategia == "contenido_documento":
                titulo = det_doc.titulo_desde_contenido(ruta)
                return construir_nombre_simple(titulo, ext)
        except Exception:
            pass

        return construir_nombre_simple(ruta.stem, ext)

    # ---------------- hashes y duplicados ----------------

    def _sha256(self, ruta: Path) -> str:
        h = hashlib.sha256()
        with open(ruta, "rb") as f:
            for bloque in iter(lambda: f.read(1024 * 1024), b""):
                h.update(bloque)
        return h.hexdigest()

    def _indice_para(self, carpeta: Path) -> dict:
        if carpeta not in self._hash_cache:
            indice = {}
            if carpeta.exists():
                for item in carpeta.iterdir():
                    if item.is_file():
                        try:
                            indice[self._sha256(item)] = item
                        except Exception:
                            continue
            self._hash_cache[carpeta] = indice
        return self._hash_cache[carpeta]

    def _buscar_duplicado(self, carpeta: Path, sha: str) -> Optional[Path]:
        return self._indice_para(carpeta).get(sha)

    def _registrar_hash(self, carpeta: Path, sha: str, ruta: Path):
        self._indice_para(carpeta)[sha] = ruta

    def _resolver_duplicado(self, nuevo: Path, existente: Path, sha: str):
        carpeta_vigilada = self.cm.carpeta_vigilada
        dup_dir = paths.duplicados_dir(carpeta_vigilada)

        try:
            mtime_nuevo = nuevo.stat().st_mtime
            mtime_existente = existente.stat().st_mtime if existente.exists() else -1
        except OSError:
            mtime_nuevo, mtime_existente = 0, 0

        if mtime_nuevo > mtime_existente:
            destino_dup = dup_dir / nombre_unico(dup_dir, existente.name)
            shutil.move(str(existente), str(destino_dup))
            shutil.move(str(nuevo), str(existente))
            self._registrar_hash(existente.parent, sha, existente)
            self.log(
                f"DUPLICADO '{nuevo.name}': version mas reciente de '{existente.name}', "
                f"la version anterior se movio a _duplicados/{destino_dup.name}"
            )
        else:
            destino_dup = dup_dir / nombre_unico(dup_dir, nuevo.name)
            shutil.move(str(nuevo), str(destino_dup))
            self.log(
                f"DUPLICADO '{nuevo.name}': contenido identico a '{existente.name}' (ya existente y mas reciente), "
                f"movido a _duplicados/{destino_dup.name}"
            )

    def _mover_a_errores(self, ruta: Path, razon: str):
        carpeta_vigilada = self.cm.carpeta_vigilada
        err_dir = paths.errores_dir(carpeta_vigilada)
        try:
            nombre_final = nombre_unico(err_dir, ruta.name)
            shutil.move(str(ruta), str(err_dir / nombre_final))
            self.log(f"ERROR '{ruta.name}': {razon}. Movido a _errores/{nombre_final}")
        except Exception as e:
            self.log(f"ERROR '{ruta.name}': {razon}. Ademas fallo al mover a _errores/: {e}")


class _Handler(FileSystemEventHandler):
    def __init__(self, organizador: Organizador):
        self.organizador = organizador

    def on_created(self, event):
        if event.is_directory:
            return
        self.organizador.encolar(Path(event.src_path))

    def on_moved(self, event):
        if event.is_directory:
            return
        self.organizador.encolar(Path(event.dest_path))

    def on_modified(self, event):
        if event.is_directory:
            return
        self.organizador.encolar(Path(event.src_path))
