#!/usr/bin/env python3
"""Punto de entrada: Organizador de Descargas para Chrome OS Flex / Linux."""

import sys
import traceback
from datetime import datetime

import paths


def _registrar_fallo_arranque(exc: BaseException):
    """Deja constancia del fallo (arranque.log) y avisa al usuario si hay entorno grafico.

    Sin esto, un fallo al abrir la app desde el menu de aplicaciones o desde
    `downloads-organizer` no deja ningun rastro visible: el proceso termina y
    no aparece ni ventana ni icono, dando la sensacion de que "no abre nada".
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    detalle = traceback.format_exc()
    try:
        with open(paths.arranque_log_file(), "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] FALLO AL INICIAR:\n{detalle}\n")
    except Exception:
        pass

    print(f"FALLO AL INICIAR: {exc}\n{detalle}", file=sys.stderr)

    try:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Organizador de Descargas",
            "La app no pudo iniciarse.\n\n"
            f"Error: {exc}\n\n"
            f"Detalles guardados en:\n{paths.arranque_log_file()}",
        )
        root.destroy()
    except Exception:
        pass


def _log_arranque(mensaje: str):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with open(paths.arranque_log_file(), "a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] {mensaje}\n")
    except Exception:
        pass


def main():
    _log_arranque("Arrancando la app...")
    config_existia = paths.config_file().exists()
    paths.bootstrap_config_files()

    from classifier import ConfigManager
    config_manager = ConfigManager()

    if not config_existia:
        _log_arranque("Primera ejecucion: mostrando asistente de bienvenida.")
        import config_ui
        carpeta_elegida = config_ui.asistente_primera_vez()

        config_manager.config["carpeta_vigilada"] = carpeta_elegida
        import yaml
        with open(paths.config_file(), "w", encoding="utf-8") as f:
            yaml.safe_dump(config_manager.config, f, allow_unicode=True, sort_keys=False)
        config_manager.recargar(force=True)

    from watcher import Organizador
    organizador = Organizador(config_manager)
    organizador.iniciar()
    _log_arranque(f"Organizador vigilando: {organizador.cm.carpeta_vigilada}")

    from tray_app import TrayApp
    _log_arranque("Creando icono de la bandeja del sistema...")
    tray = TrayApp(organizador)
    _log_arranque("Icono creado. Entrando en el bucle de la bandeja (icon.run).")
    tray.ejecutar()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
    except Exception as exc:
        _registrar_fallo_arranque(exc)
        sys.exit(1)
