"""Reglas de renombrado: kebab-case, sin acentos, fechas, limpieza de sufijos."""

import re
import unicodedata
from datetime import datetime
from pathlib import Path

MAX_NAME_LEN = 60

SUFIJOS_A_LIMPIAR = [
    "final", "final2", "final-2", "definitivo", "copy", "copia",
    "v1", "v2", "v3", "v4", "v5", "nuevo", "new", "editado",
]

_SUFIJO_RE = re.compile(
    r"[-_ ]+(" + "|".join(re.escape(s) for s in SUFIJOS_A_LIMPIAR) + r")$",
    re.IGNORECASE,
)


def quitar_acentos(texto: str) -> str:
    nfkd = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def slugify(texto: str, max_len: int = MAX_NAME_LEN) -> str:
    if not texto:
        return "archivo"

    texto = quitar_acentos(texto)
    texto = texto.lower()
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    texto = re.sub(r"-{2,}", "-", texto).strip("-")

    # limpia sufijos comunes (final, v2, copy...) de forma repetida
    while True:
        nuevo = _SUFIJO_RE.sub("", texto)
        if nuevo == texto:
            break
        texto = nuevo

    if not texto:
        texto = "archivo"

    return texto[:max_len].strip("-") or "archivo"


def fecha_str(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")


def construir_nombre_con_fecha(dt: datetime, nombre_descriptivo: str, ext: str) -> str:
    slug = slugify(nombre_descriptivo)
    return f"{fecha_str(dt)}_{slug}{ext.lower()}"


def construir_nombre_simple(nombre_descriptivo: str, ext: str) -> str:
    slug = slugify(nombre_descriptivo)
    return f"{slug}{ext.lower()}"


def nombre_unico(destino_dir: Path, nombre_archivo: str) -> str:
    """Evita sobrescribir: agrega -1, -2... si el nombre ya existe."""
    destino = destino_dir / nombre_archivo
    if not destino.exists():
        return nombre_archivo

    stem = Path(nombre_archivo).stem
    ext = Path(nombre_archivo).suffix
    contador = 1
    while True:
        candidato = f"{stem}-{contador}{ext}"
        if not (destino_dir / candidato).exists():
            return candidato
        contador += 1
