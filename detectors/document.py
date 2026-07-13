"""Extraccion de un titulo razonable a partir del contenido de documentos."""

import re
from pathlib import Path
from typing import Optional

MAX_LINEA = 80


def titulo_desde_contenido(ruta: Path) -> str:
    ext = ruta.suffix.lower()

    titulo = None
    if ext == ".pdf":
        titulo = _titulo_desde_pdf(ruta)
    elif ext == ".docx":
        titulo = _titulo_desde_docx(ruta)
    elif ext == ".epub":
        titulo = _titulo_desde_epub(ruta)

    return titulo or ruta.stem


def _primera_linea_util(texto: str) -> Optional[str]:
    for linea in texto.splitlines():
        linea = linea.strip()
        if len(linea) >= 4 and len(linea) <= MAX_LINEA and not linea.isdigit():
            return linea
    return None


def _titulo_desde_pdf(ruta: Path) -> Optional[str]:
    try:
        import pdfplumber
    except ImportError:
        return None

    try:
        with pdfplumber.open(str(ruta)) as pdf:
            meta_titulo = (pdf.metadata or {}).get("Title")
            if meta_titulo and meta_titulo.strip():
                return meta_titulo.strip()

            if pdf.pages:
                texto = pdf.pages[0].extract_text() or ""
                return _primera_linea_util(texto)
    except Exception:
        return None

    return None


def _titulo_desde_docx(ruta: Path) -> Optional[str]:
    try:
        import docx
    except ImportError:
        return None

    try:
        doc = docx.Document(str(ruta))
        titulo_core = doc.core_properties.title
        if titulo_core and titulo_core.strip():
            return titulo_core.strip()
        for parrafo in doc.paragraphs:
            texto = parrafo.text.strip()
            if len(texto) >= 4:
                return texto[:MAX_LINEA]
    except Exception:
        return None

    return None


def _titulo_desde_epub(ruta: Path) -> Optional[str]:
    try:
        import zipfile
        with zipfile.ZipFile(ruta) as z:
            for nombre in z.namelist():
                if nombre.endswith(".opf"):
                    contenido = z.read(nombre).decode("utf-8", errors="ignore")
                    m = re.search(r"<dc:title[^>]*>(.*?)</dc:title>", contenido, re.IGNORECASE | re.DOTALL)
                    if m:
                        return re.sub(r"\s+", " ", m.group(1)).strip()
    except Exception:
        return None

    return None


def es_documento_valido(ruta: Path) -> bool:
    ext = ruta.suffix.lower()
    if ext == ".pdf":
        try:
            import pdfplumber
            with pdfplumber.open(str(ruta)) as pdf:
                return len(pdf.pages) > 0
        except Exception:
            return False
    return True
