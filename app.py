#!/usr/bin/env python3
"""Punto de entrada: Organizador de Descargas para Chrome OS Flex / Linux."""

import sys

import paths


def main():
    config_existia = paths.config_file().exists()
    paths.bootstrap_config_files()

    from classifier import ConfigManager
    config_manager = ConfigManager()

    if not config_existia:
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

    from tray_app import TrayApp
    tray = TrayApp(organizador)
    tray.ejecutar()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(0)
