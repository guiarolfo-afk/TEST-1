# Organizador de Descargas para Chrome OS Flex

Organiza automaticamente los archivos que descargas en tu Chromebook: fotos,
videos, audio, documentos, software, datos, capturas de pantalla, disenos,
proyectos y comprimidos, cada uno en su propia subcarpeta y con un nombre
claro. Funciona en segundo plano con un icono discreto en la bandeja del
sistema. No necesita internet ni permisos de administrador.

## ¿Que hace exactamente?

1. Vigila tu carpeta de Descargas (`/mnt/chromeos/MyFiles/Downloads/` por
   defecto).
2. Cuando aparece un archivo nuevo, espera a que termine de descargarse.
3. Analiza el archivo (extension, nombre y, si hace falta, su contenido).
4. Lo mueve a una subcarpeta segun su tipo (`fotos/`, `documentos/`,
   `clips-video/`, etc.), creandola si no existe.
5. Le pone un nombre mas claro, por ejemplo `2026-07-13_vacaciones-playa.jpg`.
6. Apunta todo lo que hace en un archivo `_organizer.log` dentro de la propia
   carpeta de Descargas, para que puedas revisarlo cuando quieras.

## Instalacion (paso a paso)

1. Abre la app **Terminal** en tu Chromebook con Chrome OS Flex (el icono con
   una pantalla negra, en el cajon de aplicaciones de Linux).
2. Copia la carpeta de esta app dentro de tu entorno Linux (por ejemplo,
   arrastrandola desde la app "Archivos" hasta "Archivos de Linux", o
   descomprimiendola ahi directamente).
3. En la Terminal, entra en la carpeta del proyecto y ejecuta:

   ```bash
   bash instalar-organizador.sh
   ```

4. El script te pedira tu contrasena una vez (para instalar unos paquetes del
   sistema) y luego instalara todo automaticamente. Tarda unos minutos.
5. Al terminar, se abrira una ventana de bienvenida. Elige la carpeta que
   quieres que se organice (por defecto, la de Descargas de Chrome OS) y
   pulsa "Empezar a organizar".
6. La ventana se cerrara y aparecera un icono en la bandeja del sistema
   (junto al reloj, abajo a la derecha). ¡Ya esta funcionando!

A partir de ahora, cada archivo que descargues desde Chrome se organizara
solo en la carpeta correspondiente.

## El icono de la bandeja

Haz click derecho sobre el icono para ver estas opciones:

- **Estado**: te dice si esta activo o en pausa, y cuantos archivos hay
  pendientes de organizar.
- **Abrir carpeta**: abre la carpeta vigilada en el gestor de archivos.
- **Configurar...**: abre la ventana para cambiar la carpeta vigilada, el
  tiempo de espera, o editar la configuracion avanzada.
- **Ver log**: abre el archivo `_organizer.log` para ver todo lo que se ha
  movido y por que.
- **Pausar / Reanudar**: detiene o reactiva la organizacion automatica sin
  cerrar la app.
- **Iniciar con el sistema**: activa o desactiva que la app se abra sola cada
  vez que enciendes el entorno Linux.
- **Salir**: cierra la app por completo.

## Volver a abrir la app

Si cerraste la app, puedes volver a abrirla de dos formas:

- Desde el **menu de aplicaciones de Linux** (icono de "Linux" en el cajon de
  apps de Chrome OS), buscando "Organizador de Descargas".
- Desde la Terminal, escribiendo: `downloads-organizer`

## Activar el inicio automatico

Durante la instalacion se te pregunta si quieres que la app arranque sola.
Si prefieres decidirlo despues:

1. Abre la app (menu de aplicaciones o `downloads-organizer` en la Terminal).
2. Haz click derecho en el icono de la bandeja.
3. Selecciona **"Iniciar con el sistema"**.

Con esto, la app se abrira sola cada vez que inicies el entorno Linux de tu
Chromebook. Si ademas quieres que Linux arranque solo al encender el
Chromebook, ve a **Configuracion de Chrome OS → Linux (Beta) → Activar
"Iniciar Linux al iniciar sesion"**.

## Anadir una categoria nueva (sin tocar codigo)

Toda la configuracion vive en un archivo de texto que puedes editar tu mismo:

1. Abre la app **Archivos** de Chrome OS.
2. En el panel izquierdo, entra en **"Archivos de Linux"**.
3. Ve a la carpeta `.config` → `downloads-organizer` (si no la ves, activa
   "Mostrar archivos ocultos" en el menu de tres puntos).
4. Abre `config.yaml` con un editor de texto (click derecho → Abrir con →
   Editor de texto).
5. Copia el bloque de una categoria existente y pegalo debajo, cambiando el
   nombre, las extensiones y la carpeta destino. Por ejemplo:

   ```yaml
   subtitulos:
     extensiones: [srt, ass, vtt]
     carpeta: "subtitulos"
     renombrar: "limpiar"
     prioridad: 20
   ```

6. Guarda el archivo. La app detecta el cambio solo y lo aplica en unos
   segundos, sin que tengas que reiniciar nada.

## Corregir una clasificacion equivocada

Si un archivo termino en la carpeta que no era:

1. Mueve manualmente ese archivo a la carpeta correcta (arrastralo con la app
   Archivos).
2. Abre `~/.config/downloads-organizer/corrections.yaml` con un editor de
   texto (mismo camino que arriba).
3. Anade una regla indicando la extension, una palabra o patron que aparezca
   en el nombre, y la carpeta correcta. Por ejemplo, para que los `.srt` de
   Netflix vayan siempre a "subtitulos":

   ```yaml
   correcciones:
     - extension: "srt"
       patron: "netflix"
       carpeta_destino: "subtitulos"
   ```

4. Guarda el archivo. La proxima vez que llegue un archivo parecido, ira
   directo a la carpeta correcta.

## Casos especiales que ya estan cubiertos

- Los archivos ocultos (que empiezan por punto) se ignoran.
- Los archivos con nombre que empieza por `_` no se tocan.
- Si un archivo se sigue descargando (su tamano cambia), la app espera hasta
  20 segundos antes de moverlo.
- Si un archivo parece estar corrupto o no se puede leer, se mueve a una
  carpeta `_errores/` y se explica el motivo en el log.
- Si llega un archivo identico (mismo contenido) a otro que ya existe, se
  conserva el mas reciente y el otro se mueve a `_duplicados/`.
- Las subcarpetas que crea la propia app (`fotos/`, `documentos/`, etc.) no
  se vigilan como si fueran descargas nuevas.

## La app no abre despues de instalar

Si la instalacion termino con "¡Instalacion completa!" pero no ves ninguna
ventana ni icono en la bandeja:

1. Abre una Terminal y ejecuta:

   ```bash
   cat ~/.config/downloads-organizer/arranque.log
   ```

   Ahi queda registrado cada intento de arranque. Si ves un error (por
   ejemplo, algo relacionado con `AppIndicator`, `Gtk` o un modulo de
   Python que falta), ese es el motivo real.

2. Si el archivo termina en la linea `Entrando en el bucle de la bandeja
   (icon.run)` sin ningun error despues, la app **si esta corriendo** en
   segundo plano (sigue organizando tus descargas), pero Chrome OS no esta
   mostrando el icono de la bandeja. Esto pasa si el contenedor Linux no
   tiene soporte de `AppIndicator` activo. Comprueba con:

   ```bash
   ps aux | grep app.py
   ```

   Si aparece el proceso, esta activo aunque no lo veas. Puedes cerrarlo con
   `kill <PID>` si necesitas reiniciarlo.

3. Prueba a ejecutar la app directamente desde la Terminal (sin pasar por
   el menu de aplicaciones) para ver el error al instante:

   ```bash
   downloads-organizer
   ```

## Preguntas frecuentes

**¿Necesito estar conectado a internet?**
No. Todo el analisis y la organizacion se hace en tu propio Chromebook.

**¿Necesito permisos de administrador?**
Solo la primera vez, para instalar unos paquetes del sistema durante la
instalacion (`sudo apt-get install`). El uso diario no requiere nada especial.

**¿Puedo vigilar otra carpeta que no sea Descargas?**
Si. Desde "Configurar..." en el icono de la bandeja, o editando
`carpeta_vigilada` en `config.yaml`.

**¿Donde se instala todo?**

- La aplicacion: `~/.local/share/downloads-organizer/`
- El programa para abrirla desde la Terminal: `~/.local/bin/downloads-organizer`
- La configuracion: `~/.config/downloads-organizer/config.yaml`
- Las correcciones manuales: `~/.config/downloads-organizer/corrections.yaml`
- El registro de actividad: `_organizer.log`, dentro de la propia carpeta
  vigilada (junto a tus descargas).

## Estructura del proyecto (para quien quiera mirar el codigo)

```
downloads-organizer/
├── app.py                 # Punto de entrada
├── watcher.py              # Vigilancia de la carpeta y organizacion
├── classifier.py           # Clasificacion por extension/contenido/correcciones
├── renamer.py               # Reglas de renombrado (kebab-case, fechas, etc.)
├── tray_app.py              # Icono en la bandeja del sistema
├── config_ui.py             # Ventanas de configuracion (Tkinter)
├── paths.py                 # Rutas de instalacion/configuracion
├── detectors/
│   ├── image.py             # Fecha EXIF de fotos
│   ├── executable.py        # Nombre real de instaladores (.exe, .deb)
│   ├── document.py          # Titulo de PDFs/DOCX/EPUB
│   └── data.py               # Tema de archivos de datos (CSV/JSON/Excel)
├── install.sh                # Instalador
├── instalar-organizador.sh   # Alias amigable de install.sh
├── config_default.yaml        # Configuracion por defecto
├── corrections_default.yaml   # Correcciones por defecto (vacio)
├── requirements.txt            # Dependencias de Python
└── downloads-organizer.desktop # Acceso directo / autostart
```
