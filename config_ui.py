"""Dialogos Tkinter: asistente de primera vez, panel de control y configuracion.

Chrome OS Flex (Crostini) no soporta iconos de bandeja del sistema para apps
Linux, asi que el control de la app (ver estado, pausar, ver log, detener)
se hace con esta ventana, abrible en cualquier momento desde el menu de
aplicaciones de Linux. Se comunica con el proceso en segundo plano mediante
archivos simples (pausado.flag, detener.flag, state.json) en vez de una
conexion directa, porque cada uno corre en su propio proceso.
"""

import json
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


def _leer_estado() -> dict:
    estado_path = paths.state_file()
    if not estado_path.exists():
        return {}
    try:
        with open(estado_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _carpeta_actual() -> Path:
    estado = _leer_estado()
    if estado.get("carpeta"):
        return Path(estado["carpeta"])
    config = _cargar_config()
    return Path(config.get("carpeta_vigilada", str(paths.default_source_dir())))


def _abrir_ruta(ruta: Path):
    try:
        subprocess.Popen(["xdg-open", str(ruta)])
    except FileNotFoundError:
        messagebox.showinfo("Abrir", f"Abre esto manualmente:\n{ruta}")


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
    """Ventana completa de configuracion (accesible desde el Panel de control)."""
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

    ttk.Button(
        fila_avanzado, text="Editar categorias (config.yaml)",
        command=lambda: _abrir_ruta(paths.config_file()),
    ).pack(side="left", padx=(0, 10))

    ttk.Button(
        fila_avanzado, text="Editar correcciones (corrections.yaml)",
        command=lambda: _abrir_ruta(paths.corrections_file()),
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


def abrir_panel_control():
    """Panel principal: estado, pausar/reanudar, carpeta, log y detener.

    Chrome OS Flex no muestra un icono de bandeja, asi que esta ventana
    (abrible en cualquier momento desde el menu de aplicaciones) es el
    punto de control. Habla con el proceso en segundo plano a traves de
    archivos (pausado.flag, detener.flag, state.json), no en memoria.
    """
    root = tk.Tk()
    root.title("Organizador de Descargas - Panel de control")
    root.geometry("440x340")
    root.resizable(False, False)

    contenedor = ttk.Frame(root, padding=20)
    contenedor.pack(fill="both", expand=True)

    ttk.Label(contenedor, text="Organizador de Descargas", font=("Sans", 14, "bold")).pack(anchor="w")

    etiqueta_estado = ttk.Label(contenedor, text="Consultando estado...", justify="left")
    etiqueta_estado.pack(anchor="w", pady=(10, 15))

    texto_pausar = tk.StringVar(value="Pausar")

    def refrescar():
        estado = _leer_estado()
        if not estado:
            etiqueta_estado.config(
                text=(
                    "No se detecta la app corriendo en segundo plano.\n"
                    "Abrela desde el menu de aplicaciones de Linux, o\n"
                    "escribe 'downloads-organizer' en la Terminal."
                )
            )
            texto_pausar.set("Pausar")
        else:
            texto_estado = "en pausa" if estado.get("pausado") else "activo"
            etiqueta_estado.config(
                text=(
                    f"Estado: {texto_estado}\n"
                    f"Carpeta vigilada: {estado.get('carpeta', '?')}\n"
                    f"Archivos pendientes de procesar: {estado.get('pendientes', 0)}"
                )
            )
            texto_pausar.set("Reanudar" if estado.get("pausado") else "Pausar")

        if root.winfo_exists():
            root.after(2000, refrescar)

    def alternar_pausa():
        flag = paths.pausa_flag_file()
        if flag.exists():
            flag.unlink(missing_ok=True)
        else:
            flag.touch()
        root.after(300, refrescar)

    def abrir_configurar():
        subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--configurar"])

    def detener_app():
        if not messagebox.askyesno(
            "Detener la app",
            "Esto detiene por completo la organizacion automatica de archivos\n"
            "hasta que vuelvas a abrir la app.\n\n¿Seguro que quieres detenerla?",
        ):
            return
        paths.detener_flag_file().touch()
        messagebox.showinfo("Detenido", "Se pidio detener la app. Puede tardar unos segundos.")

    fila1 = ttk.Frame(contenedor)
    fila1.pack(fill="x", pady=(0, 8))
    ttk.Button(fila1, textvariable=texto_pausar, command=alternar_pausa).pack(
        side="left", fill="x", expand=True, padx=(0, 5)
    )
    ttk.Button(fila1, text="Abrir carpeta", command=lambda: _abrir_ruta(_carpeta_actual())).pack(
        side="left", fill="x", expand=True, padx=(5, 0)
    )

    fila2 = ttk.Frame(contenedor)
    fila2.pack(fill="x", pady=(0, 8))
    ttk.Button(
        fila2, text="Ver log", command=lambda: _abrir_ruta(paths.log_file_for(_carpeta_actual()))
    ).pack(side="left", fill="x", expand=True, padx=(0, 5))
    ttk.Button(fila2, text="Configurar...", command=abrir_configurar).pack(
        side="left", fill="x", expand=True, padx=(5, 0)
    )

    ttk.Button(contenedor, text="Detener la app", command=detener_app).pack(fill="x", pady=(15, 0))

    ttk.Label(
        contenedor,
        text="Cerrar esta ventana NO detiene la organizacion en segundo plano.",
        foreground="#666666",
        wraplength=390,
        justify="left",
    ).pack(anchor="w", pady=(15, 0))

    refrescar()
    root.mainloop()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--configurar":
        abrir_configuracion()
    else:
        abrir_panel_control()
