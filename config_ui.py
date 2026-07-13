"""Dialogos Tkinter: asistente de primera vez y ventana de configuracion."""

import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import yaml

import paths


def _cargar_config() -> dict:
    cfg_path = paths.config_file()
    if cfg_path.exists():
        with open(cfg_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def _guardar_config(config: dict):
    cfg_path = paths.config_file()
    with open(cfg_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)


def asistente_primera_vez() -> str:
    """Ventana de bienvenida: elegir la carpeta a organizar. Devuelve la ruta elegida."""
    carpeta_elegida = {"valor": str(paths.default_source_dir())}

    root = tk.Tk()
    root.title("Organizador de Descargas - Bienvenida")
    root.geometry("520x260")
    root.resizable(False, False)

    contenedor = ttk.Frame(root, padding=20)
    contenedor.pack(fill="both", expand=True)

    ttk.Label(
        contenedor,
        text="¡Bienvenido al Organizador de Descargas!",
        font=("Sans", 14, "bold"),
    ).pack(pady=(0, 10))

    ttk.Label(
        contenedor,
        text=(
            "Esta app ordena automaticamente los archivos que descargas\n"
            "en carpetas como fotos, videos, audio, documentos, etc.\n\n"
            "Elige la carpeta que quieres que se vigile:"
        ),
        justify="left",
    ).pack(pady=(0, 10), anchor="w")

    fila = ttk.Frame(contenedor)
    fila.pack(fill="x", pady=5)

    variable_ruta = tk.StringVar(value=carpeta_elegida["valor"])
    entrada = ttk.Entry(fila, textvariable=variable_ruta, width=45)
    entrada.pack(side="left", fill="x", expand=True)

    def elegir_carpeta():
        seleccion = filedialog.askdirectory(initialdir=variable_ruta.get() or str(paths.home()))
        if seleccion:
            variable_ruta.set(seleccion)

    ttk.Button(fila, text="Examinar...", command=elegir_carpeta).pack(side="left", padx=(6, 0))

    def confirmar():
        carpeta_elegida["valor"] = variable_ruta.get().strip() or str(paths.default_source_dir())
        root.destroy()

    botones = ttk.Frame(contenedor)
    botones.pack(pady=(20, 0), fill="x")
    ttk.Button(botones, text="Empezar a organizar", command=confirmar).pack(side="right")

    root.protocol("WM_DELETE_WINDOW", confirmar)
    root.mainloop()

    return carpeta_elegida["valor"]


def abrir_configuracion():
    """Ventana completa de configuracion (accesible desde el icono de la bandeja)."""
    config = _cargar_config()

    root = tk.Tk()
    root.title("Configurar Organizador de Descargas")
    root.geometry("560x320")
    root.resizable(False, False)

    contenedor = ttk.Frame(root, padding=20)
    contenedor.pack(fill="both", expand=True)

    ttk.Label(contenedor, text="Configuracion", font=("Sans", 14, "bold")).pack(anchor="w", pady=(0, 15))

    # Carpeta vigilada
    ttk.Label(contenedor, text="Carpeta vigilada:").pack(anchor="w")
    fila_carpeta = ttk.Frame(contenedor)
    fila_carpeta.pack(fill="x", pady=(0, 15))

    variable_ruta = tk.StringVar(value=config.get("carpeta_vigilada", str(paths.default_source_dir())))
    ttk.Entry(fila_carpeta, textvariable=variable_ruta, width=45).pack(side="left", fill="x", expand=True)

    def elegir_carpeta():
        seleccion = filedialog.askdirectory(initialdir=variable_ruta.get() or str(paths.home()))
        if seleccion:
            variable_ruta.set(seleccion)

    ttk.Button(fila_carpeta, text="Examinar...", command=elegir_carpeta).pack(side="left", padx=(6, 0))

    # Tiempo de estabilidad
    ttk.Label(contenedor, text="Segundos de espera antes de mover un archivo (descargas en curso):").pack(
        anchor="w"
    )
    variable_tiempo = tk.IntVar(value=config.get("tiempo_estabilidad", 20))
    ttk.Spinbox(contenedor, from_=3, to=120, textvariable=variable_tiempo, width=8).pack(anchor="w", pady=(0, 15))

    ttk.Label(
        contenedor,
        text=(
            "Para anadir o modificar categorias de archivos, o para corregir\n"
            "clasificaciones, usa los botones de abajo para editar los archivos\n"
            "de configuracion avanzada (se recargan automaticamente)."
        ),
        justify="left",
    ).pack(anchor="w", pady=(0, 10))

    fila_avanzado = ttk.Frame(contenedor)
    fila_avanzado.pack(fill="x", pady=(0, 15))

    def abrir_archivo(ruta: Path):
        try:
            subprocess.Popen(["xdg-open", str(ruta)])
        except FileNotFoundError:
            messagebox.showinfo("Abrir archivo", f"Abre este archivo manualmente:\n{ruta}")

    ttk.Button(
        fila_avanzado, text="Editar categorias (config.yaml)",
        command=lambda: abrir_archivo(paths.config_file()),
    ).pack(side="left", padx=(0, 10))

    ttk.Button(
        fila_avanzado, text="Editar correcciones (corrections.yaml)",
        command=lambda: abrir_archivo(paths.corrections_file()),
    ).pack(side="left")

    def guardar():
        nueva_carpeta = variable_ruta.get().strip()
        if not nueva_carpeta:
            messagebox.showerror("Error", "Debes indicar una carpeta valida.")
            return

        config["carpeta_vigilada"] = nueva_carpeta
        config["tiempo_estabilidad"] = int(variable_tiempo.get())
        _guardar_config(config)
        messagebox.showinfo(
            "Guardado",
            "Configuracion guardada. Los cambios se aplicaran automaticamente\n"
            "en unos segundos (o reinicia la app para aplicarlos ya).",
        )
        root.destroy()

    ttk.Button(contenedor, text="Guardar", command=guardar).pack(anchor="e")

    root.mainloop()


if __name__ == "__main__":
    abrir_configuracion()
