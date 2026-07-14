"""Resolucion de rutas para Chrome OS Flex / Linux (contenedor Debian)."""

import os
import shutil
from pathlib import Path

APP_NAME = "downloads-organizer"

CHROMEOS_DOWNLOADS = Path("/mnt/chromeos/MyFiles/Downloads")


def home() -> Path:
    return Path.home()


def config_dir() -> Path:
    d = home() / ".config" / APP_NAME
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_file() -> Path:
    return config_dir() / "config.yaml"


def corrections_file() -> Path:
    return config_dir() / "corrections.yaml"


def state_file() -> Path:
    return config_dir() / "state.json"


def pausa_flag_file() -> Path:
    return config_dir() / "pausado.flag"


def detener_flag_file() -> Path:
    return config_dir() / "detener.flag"


def app_install_dir() -> Path:
    return home() / ".local" / "share" / APP_NAME


def default_source_dir() -> Path:
    """Instalado en Chrome OS Flex? usa la carpeta de Descargas de ChromeOS."""
    if CHROMEOS_DOWNLOADS.exists():
        return CHROMEOS_DOWNLOADS
    fallback = home() / "Downloads"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback


def bootstrap_config_files():
    """Copia config_default.yaml / corrections_default.yaml la primera vez."""
    install_dir = app_install_dir()

    cfg = config_file()
    if not cfg.exists():
        default_cfg = install_dir / "config_default.yaml"
        if default_cfg.exists():
            shutil.copyfile(default_cfg, cfg)

    corr = corrections_file()
    if not corr.exists():
        default_corr = install_dir / "corrections_default.yaml"
        if default_corr.exists():
            shutil.copyfile(default_corr, corr)
        else:
            corr.write_text("correcciones: []\n", encoding="utf-8")


def log_file_for(watched_folder: Path) -> Path:
    return Path(watched_folder) / "_organizer.log"


def errores_dir(watched_folder: Path) -> Path:
    d = Path(watched_folder) / "_errores"
    d.mkdir(parents=True, exist_ok=True)
    return d


def duplicados_dir(watched_folder: Path) -> Path:
    d = Path(watched_folder) / "_duplicados"
    d.mkdir(parents=True, exist_ok=True)
    return d
