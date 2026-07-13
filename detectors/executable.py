"""Nombre del producto real para instaladores/ejecutables."""

import re
import subprocess
from pathlib import Path
from typing import Optional


def nombre_producto(ruta: Path) -> str:
    ext = ruta.suffix.lower()

    nombre = None
    if ext == ".exe":
        nombre = _nombre_desde_pe(ruta)
    elif ext == ".deb":
        nombre = _nombre_desde_deb(ruta)
    elif ext in (".appimage",):
        nombre = _nombre_desde_appimage(ruta)

    return nombre or ruta.stem


def _nombre_desde_pe(ruta: Path) -> Optional[str]:
    try:
        import pefile
    except ImportError:
        return None

    try:
        pe = pefile.PE(str(ruta), fast_load=True)
        pe.parse_data_directories(directories=[
            pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"]
        ])

        campos_preferidos = ("ProductName", "FileDescription")
        resultados = {}

        if hasattr(pe, "FileInfo"):
            for entrada in pe.FileInfo:
                for sub in entrada:
                    if hasattr(sub, "StringTable"):
                        for tabla in sub.StringTable:
                            for clave, valor in tabla.entries.items():
                                clave_str = clave.decode(errors="ignore") if isinstance(clave, bytes) else clave
                                valor_str = valor.decode(errors="ignore") if isinstance(valor, bytes) else valor
                                resultados[clave_str] = valor_str.strip()

        pe.close()

        for campo in campos_preferidos:
            if resultados.get(campo):
                return resultados[campo]
    except Exception:
        return None

    return None


def _nombre_desde_deb(ruta: Path) -> Optional[str]:
    try:
        salida = subprocess.run(
            ["dpkg-deb", "-f", str(ruta), "Package"],
            capture_output=True, text=True, timeout=10,
        )
        paquete = salida.stdout.strip()

        salida2 = subprocess.run(
            ["dpkg-deb", "-f", str(ruta), "Description"],
            capture_output=True, text=True, timeout=10,
        )
        descripcion = salida2.stdout.strip().splitlines()[0] if salida2.stdout.strip() else ""

        return descripcion or paquete or None
    except Exception:
        return None


def _nombre_desde_appimage(ruta: Path) -> Optional[str]:
    # Los AppImage no tienen metadata facil de leer sin montarlos; usamos el nombre limpio.
    nombre = ruta.stem
    nombre = re.sub(r"[-_.]?(x86[-_]?64|linux|amd64|v?\d+(\.\d+)*)$", "", nombre, flags=re.IGNORECASE)
    return nombre or None
