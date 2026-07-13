"""Icono en la bandeja del sistema de Chrome OS (via pystray + GTK)."""

import subprocess
import sys
import webbrowser
from pathlib import Path

from PIL import Image, ImageDraw

import pystray

import paths
from watcher import Organizador


def _crear_imagen_icono(pausado: bool = False) -> Image.Image:
    tam = 64
    color_fondo = (120, 120, 120, 255) if pausado else (66, 133, 244, 255)  # gris si pausado, azul si activo
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Carpeta simple
    draw.rectangle([6, 20, 58, 54], fill=color_fondo, outline=(255, 255, 255, 255), width=2)
    draw.polygon([(6, 20), (22, 20), (28, 12), (44, 12), (44, 20)], fill=color_fondo, outline=(255, 255, 255, 255))

    return img


def _abrir_ruta(ruta: Path):
    try:
        subprocess.Popen(["xdg-open", str(ruta)])
    except FileNotFoundError:
        try:
            webbrowser.open(str(ruta))
        except Exception:
            pass


class TrayApp:
    def __init__(self, organizador: Organizador):
        self.organizador = organizador
        self.icon = pystray.Icon(
            "downloads-organizer",
            icon=_crear_imagen_icono(),
            title="Organizador de Descargas",
            menu=self._construir_menu(),
        )

    def _construir_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("Estado", self._on_estado),
            pystray.MenuItem("Abrir carpeta", self._on_abrir_carpeta),
            pystray.MenuItem("Configurar...", self._on_configurar),
            pystray.MenuItem("Ver log", self._on_ver_log),
            pystray.MenuItem(
                lambda item: "Reanudar" if self.organizador.esta_pausado() else "Pausar",
                self._on_pausar_reanudar,
            ),
            pystray.MenuItem("Iniciar con el sistema", self._on_toggle_autostart, checked=self._autostart_activo),
            pystray.MenuItem("Salir", self._on_salir),
        )

    def _refrescar_menu(self):
        self.icon.menu = self._construir_menu()
        self.icon.icon = _crear_imagen_icono(self.organizador.esta_pausado())

    # ---------------- acciones del menu ----------------

    def _on_estado(self, icon, item):
        estado = self.organizador.estado()
        texto_estado = "en pausa" if estado["pausado"] else "activo"
        mensaje = (
            f"Estado: {texto_estado}\n"
            f"Carpeta vigilada: {estado['carpeta']}\n"
            f"Archivos pendientes de procesar: {estado['pendientes']}"
        )
        icon.notify(mensaje, title="Organizador de Descargas")

    def _on_abrir_carpeta(self, icon, item):
        _abrir_ruta(self.organizador.cm.carpeta_vigilada)

    def _on_ver_log(self, icon, item):
        log_path = paths.log_file_for(self.organizador.cm.carpeta_vigilada)
        if not log_path.exists():
            log_path.write_text("(todavia no hay actividad registrada)\n", encoding="utf-8")
        _abrir_ruta(log_path)

    def _on_configurar(self, icon, item):
        install_dir = paths.app_install_dir()
        script = install_dir / "config_ui.py"
        if not script.exists():
            script = Path(__file__).parent / "config_ui.py"
        python_bin = sys.executable
        subprocess.Popen([python_bin, str(script)])

    def _on_pausar_reanudar(self, icon, item):
        if self.organizador.esta_pausado():
            self.organizador.reanudar()
            self.organizador.log("Organizador reanudado por el usuario.")
        else:
            self.organizador.pausar()
            self.organizador.log("Organizador pausado por el usuario.")
        self._refrescar_menu()

    def _autostart_activo(self, item) -> bool:
        return _autostart_desktop_file().exists()

    def _on_toggle_autostart(self, icon, item):
        destino = _autostart_desktop_file()
        if destino.exists():
            destino.unlink()
        else:
            _crear_autostart_desktop_file(destino)
        self._refrescar_menu()

    def _on_salir(self, icon, item):
        self.organizador.detener()
        icon.stop()

    def ejecutar(self):
        self.icon.run()


def _autostart_desktop_file() -> Path:
    return paths.home() / ".config" / "autostart" / "downloads-organizer.desktop"


def _crear_autostart_desktop_file(destino: Path):
    destino.parent.mkdir(parents=True, exist_ok=True)
    origen = paths.app_install_dir() / "downloads-organizer.desktop"
    contenido = origen.read_text(encoding="utf-8") if origen.exists() else (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Organizador de Descargas\n"
        f"Exec={paths.home()}/.local/bin/downloads-organizer\n"
        "X-GNOME-Autostart-enabled=true\n"
        "NoDisplay=true\n"
    )
    destino.write_text(contenido, encoding="utf-8")
