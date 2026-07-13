"""Deteccion de fecha para imagenes: EXIF si existe, si no mtime."""

from datetime import datetime
from pathlib import Path
from typing import Optional


def fecha_exif_o_mtime(ruta: Path) -> datetime:
    fecha = _leer_fecha_exif(ruta)
    if fecha is not None:
        return fecha
    return datetime.fromtimestamp(ruta.stat().st_mtime)


def _leer_fecha_exif(ruta: Path) -> Optional[datetime]:
    try:
        from PIL import Image
        from PIL.ExifTags import TAGS
    except ImportError:
        return None

    try:
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            pass

        with Image.open(ruta) as img:
            exif = img.getexif()
            if not exif:
                return None

            campos_fecha = ("DateTimeOriginal", "DateTime", "DateTimeDigitized")
            valores = {}
            for tag_id, valor in exif.items():
                nombre = TAGS.get(tag_id, tag_id)
                if nombre in campos_fecha:
                    valores[nombre] = valor

            for campo in campos_fecha:
                if campo in valores:
                    try:
                        return datetime.strptime(str(valores[campo]), "%Y:%m:%d %H:%M:%S")
                    except ValueError:
                        continue
    except Exception:
        return None

    return None


def es_imagen_valida(ruta: Path) -> bool:
    try:
        from PIL import Image
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            pass
        with Image.open(ruta) as img:
            img.verify()
        return True
    except Exception:
        return False


def nombre_descriptivo(ruta: Path) -> str:
    """Sin metadata util de titulo en fotos: se usa el nombre original limpio."""
    return ruta.stem
