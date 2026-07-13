"""Carga de configuracion (con recarga en caliente) y clasificacion de archivos."""

import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

import yaml

import paths

try:
    import magic  # python-magic
except ImportError:
    magic = None


MIME_A_CATEGORIA = {
    "image/": "fotos",
    "video/": "clips-video",
    "audio/": "audio",
    "application/pdf": "documentos",
    "application/zip": "comprimidos",
    "application/x-rar": "comprimidos",
    "application/x-7z-compressed": "comprimidos",
    "application/gzip": "comprimidos",
    "application/x-executable": "software",
    "application/x-msdownload": "software",
    "application/vnd.debian.binary-package": "software",
    "application/json": "datos",
    "text/csv": "datos",
}


@dataclass
class Resultado:
    categoria: str          # nombre de la subcarpeta destino
    estrategia: str         # como renombrar: fecha_exif, fecha, producto, tema_datos,
                             # contenido_documento, captura, limpiar
    razon: str = ""


class ConfigManager:
    """Carga config.yaml y corrections.yaml, y los recarga si cambian en disco."""

    def __init__(self):
        self.config: Dict = {}
        self.corrections: List[Dict] = []
        self._config_mtime = 0.0
        self._corrections_mtime = 0.0
        self._ultima_revision = 0.0
        self.recargar(force=True)

    def _cargar_yaml(self, ruta: Path, defecto):
        if not ruta.exists():
            return defecto
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                datos = yaml.safe_load(f)
            return datos if datos is not None else defecto
        except Exception:
            return defecto

    def recargar(self, force: bool = False):
        ahora = time.time()
        intervalo = self.config.get("recarga_config", 5) if self.config else 5
        if not force and (ahora - self._ultima_revision) < intervalo:
            return
        self._ultima_revision = ahora

        cfg_path = paths.config_file()
        corr_path = paths.corrections_file()

        try:
            cfg_mtime = cfg_path.stat().st_mtime if cfg_path.exists() else 0.0
        except OSError:
            cfg_mtime = 0.0
        try:
            corr_mtime = corr_path.stat().st_mtime if corr_path.exists() else 0.0
        except OSError:
            corr_mtime = 0.0

        if force or cfg_mtime != self._config_mtime:
            self.config = self._cargar_yaml(cfg_path, {})
            self._config_mtime = cfg_mtime

        if force or corr_mtime != self._corrections_mtime:
            datos = self._cargar_yaml(corr_path, {"correcciones": []})
            self.corrections = datos.get("correcciones") or []
            self._corrections_mtime = corr_mtime

    @property
    def carpeta_vigilada(self) -> Path:
        return Path(self.config.get("carpeta_vigilada") or paths.default_source_dir())

    @property
    def tiempo_estabilidad(self) -> int:
        return int(self.config.get("tiempo_estabilidad", 20))

    @property
    def categorias(self) -> Dict:
        return self.config.get("categorias", {})

    @property
    def ignorar_patrones(self) -> List[str]:
        return self.config.get("ignorar_patrones", [r"^\.", r"^_"])

    @property
    def carpetas_reservadas(self) -> List[str]:
        return self.config.get("carpetas_reservadas", [])


class Classifier:
    def __init__(self, config_manager: ConfigManager):
        self.cm = config_manager

    def debe_ignorarse(self, nombre_archivo: str) -> bool:
        for patron in self.cm.ignorar_patrones:
            try:
                if re.search(patron, nombre_archivo, re.IGNORECASE):
                    return True
            except re.error:
                continue
        return False

    def clasificar(self, ruta: Path) -> Resultado:
        self.cm.recargar()

        nombre = ruta.name
        ext = ruta.suffix.lower().lstrip(".")

        correccion = self._buscar_correccion(nombre, ext)
        if correccion:
            return Resultado(categoria=correccion, estrategia="limpiar", razon="correccion de usuario")

        categorias = self.cm.categorias

        candidatas = []
        for clave, datos in categorias.items():
            extensiones = [str(e).lower() for e in (datos.get("extensiones") or [])]
            if ext in extensiones:
                candidatas.append((datos.get("prioridad", 0), clave, datos))

        candidatas.sort(key=lambda t: -t[0])

        for _, clave, datos in candidatas:
            patrones_nombre = datos.get("patrones_nombre")
            if patrones_nombre:
                if any(re.search(p, nombre, re.IGNORECASE) for p in patrones_nombre):
                    return Resultado(
                        categoria=datos.get("carpeta", clave),
                        estrategia=datos.get("renombrar", "limpiar"),
                        razon=f"categoria '{clave}' por patron de nombre",
                    )
            else:
                return Resultado(
                    categoria=datos.get("carpeta", clave),
                    estrategia=datos.get("renombrar", "limpiar"),
                    razon=f"categoria '{clave}' por extension",
                )

        # Ninguna categoria coincide por extension: intenta MIME real del archivo
        categoria_mime = self._categoria_por_mime(ruta)
        if categoria_mime:
            return Resultado(categoria=categoria_mime, estrategia="limpiar", razon="detectado por contenido (MIME)")

        return Resultado(categoria="otros", estrategia="limpiar", razon="sin categoria conocida")

    def _buscar_correccion(self, nombre: str, ext: str) -> Optional[str]:
        for regla in self.cm.corrections:
            ext_regla = str(regla.get("extension", "")).lower().lstrip(".")
            patron = regla.get("patron", "")
            destino = regla.get("carpeta_destino")
            if not destino:
                continue
            if ext_regla and ext_regla != ext:
                continue
            if patron:
                try:
                    if not re.search(patron, nombre, re.IGNORECASE):
                        continue
                except re.error:
                    continue
            return destino
        return None

    def _categoria_por_mime(self, ruta: Path) -> Optional[str]:
        if magic is None:
            return None
        try:
            tipo = magic.from_file(str(ruta), mime=True)
        except Exception:
            return None

        for prefijo, categoria in MIME_A_CATEGORIA.items():
            if tipo.startswith(prefijo) or tipo == prefijo:
                return categoria
        return None
