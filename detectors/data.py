"""Inferir el tema de un archivo de datos (csv/xlsx/json) a partir de sus columnas."""

import json
from pathlib import Path
from typing import List, Optional

TEMAS = {
    "ventas": ["venta", "importe", "total", "factura", "precio", "ingreso", "revenue", "sale"],
    "clientes": ["cliente", "customer", "email", "telefono", "contacto", "direccion"],
    "productos": ["producto", "sku", "stock", "inventario", "product", "articulo"],
    "empleados": ["empleado", "salario", "nomina", "employee", "salary", "departamento"],
    "finanzas": ["gasto", "presupuesto", "balance", "cuenta", "pago", "budget"],
    "marketing": ["campana", "click", "impresion", "ctr", "conversion", "lead"],
}


def tema_datos(ruta: Path) -> str:
    columnas = _leer_columnas(ruta)
    if not columnas:
        return ruta.stem

    columnas_norm = [c.strip().lower() for c in columnas]
    texto_columnas = " ".join(columnas_norm)

    for tema, palabras_clave in TEMAS.items():
        if any(palabra in texto_columnas for palabra in palabras_clave):
            return tema

    return ruta.stem


def _leer_columnas(ruta: Path) -> Optional[List[str]]:
    ext = ruta.suffix.lower()
    try:
        if ext in (".csv", ".tsv"):
            return _columnas_csv(ruta, "\t" if ext == ".tsv" else ",")
        if ext in (".xlsx", ".xls"):
            return _columnas_excel(ruta)
        if ext == ".json":
            return _columnas_json(ruta)
        if ext == ".parquet":
            return _columnas_parquet(ruta)
    except Exception:
        return None
    return None


def _columnas_csv(ruta: Path, separador: str) -> Optional[List[str]]:
    with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
        primera_linea = f.readline()
    if not primera_linea:
        return None
    return primera_linea.strip().split(separador)


def _columnas_excel(ruta: Path) -> Optional[List[str]]:
    try:
        import pandas as pd
        df = pd.read_excel(ruta, nrows=0)
        return list(df.columns)
    except Exception:
        return None


def _columnas_parquet(ruta: Path) -> Optional[List[str]]:
    try:
        import pandas as pd
        df = pd.read_parquet(ruta)
        return list(df.columns)
    except Exception:
        return None


def _columnas_json(ruta: Path) -> Optional[List[str]]:
    with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
        datos = json.load(f)

    if isinstance(datos, list) and datos and isinstance(datos[0], dict):
        return list(datos[0].keys())
    if isinstance(datos, dict):
        return list(datos.keys())
    return None


def es_datos_valido(ruta: Path) -> bool:
    ext = ruta.suffix.lower()
    try:
        if ext == ".json":
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                json.load(f)
            return True
        if ext in (".csv", ".tsv"):
            with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                f.readline()
            return True
    except Exception:
        return False
    return True
