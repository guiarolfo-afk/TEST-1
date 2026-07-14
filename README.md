# Organizador de Descargas para Chrome OS Flex

Organiza automaticamente los archivos que descargas en tu Chromebook: fotos,
videos, audio, documentos, software, datos, capturas de pantalla, disenos,
proyectos y comprimidos, cada uno en su propia subcarpeta y con un nombre
claro. Funciona en segundo plano sin ventanas molestas; se controla desde un
Panel de control que abres cuando lo necesitas. No necesita internet ni
permisos de administrador.

> **Nota:** Chrome OS no soporta iconos de bandeja del sistema para apps de
> Linux (es una limitacion de la plataforma, no de esta app), asi que en vez
> de un icono junto al reloj, esta app se controla con una ventana normal
> llamada "Panel de control" que abres solo cuando quieres ver el estado,
> pausarla o revisar el log.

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
6. La ventana se cerrara y la app quedara organizando tus archivos en
   segundo plano (sin ninguna ventana visible). ¡Ya esta funcionando!

A partir de ahora, cada archivo que descargues desde Chrome se organizara
solo en la carpeta correspondiente.

## El Panel de control

Como la app corre sin ventana, para verla en accion abre **"Organizador de
Descargas - Panel de control"** desde el menu de aplicaciones de Linux (o
escribe `downloads-organizer-panel` en la Terminal). Ahi encontraras:

- **Estado**: te dice si esta activo o en pausa, la carpeta vigilada, y
  cuantos archivos hay pendientes de organizar.
- **Pausar / Reanudar**: detiene o reactiva la organizacion automatica sin
  cerrar la app.
- **Abrir carpeta**: abre la carpeta vigilada en el gestor de archivos.
- **Ver log**: abre el archivo `_organizer.log` para ver todo lo que se ha
  movido y por que.
- **Configurar...**: abre la ventana para cambiar la carpeta vigilada, el
  tiempo de espera, o editar la configuracion avanzada.
- **Detener la app**: apaga por completo la organizacion en segundo plano.

Puedes cerrar la ventana del Panel de control en cualquier momento: la
organizacion en segundo plano sigue funcionando igual, la ventana solo
sirve para consultarla y controlarla.

## Volver a abrir la app

Si detuviste la app (boton "Detener la app" del panel, o cerraste la
Terminal donde la lanzaste manualmente), puedes volver a abrirla de dos
formas:

- Desde el **menu de aplicaciones de Linux** (icono de "Linux" en el cajon de
  apps de Chrome OS), buscando "Organizador de Descargas".
- Desde la Terminal, escribiendo: `downloads-organizer`

## Activar el inicio automatico

Durante la instalacion se te pregunta si quieres que la app arranque sola
cada vez que inicies el entorno Linux de tu Chromebook. Si prefieres
activarlo o desactivarlo despues, edita manualmente el acceso directo en
`~/.config/autostart/downloads-organizer.desktop` (copialo ahi para
activarlo, o borralo para desactivarlo) — puedes hacerlo con la app
"Archivos" → "Archivos de Linux" → `.config/autostart`.

Si ademas quieres que el propio entorno Linux arranque solo al encender el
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

## Preguntas frecuentes

**¿Necesito estar conectado a internet?**
No. Todo el analisis y la organizacion se hace en tu propio Chromebook.

**¿Necesito permisos de administrador?**
Solo la primera vez, para instalar unos paquetes del sistema durante la
instalacion (`sudo apt-get install`). El uso diario no requiere nada especial.

**¿Puedo vigilar otra carpeta que no sea Descargas?**
Si. Desde "Configurar..." en el Panel de control, o editando
`carpeta_vigilada` en `config.yaml`.

**¿Por que no hay un icono junto al reloj como en Windows o Mac?**
Porque Chrome OS no soporta ese tipo de icono para apps de Linux. Es una
limitacion de la plataforma. El Panel de control cumple la misma funcion:
lo abres cuando quieres ver que esta pasando.

**¿Donde se instala todo?**

- La aplicacion: `~/.local/share/downloads-organizer/`
- El programa para abrirla desde la Terminal: `~/.local/bin/downloads-organizer`
- El panel de control desde la Terminal: `~/.local/bin/downloads-organizer-panel`
- La configuracion: `~/.config/downloads-organizer/config.yaml`
- Las correcciones manuales: `~/.config/downloads-organizer/corrections.yaml`
- El registro de actividad: `_organizer.log`, dentro de la propia carpeta
  vigilada (junto a tus descargas).

## Estructura del proyecto (para quien quiera mirar el codigo)

```
downloads-organizer/
├── app.py                          # Punto de entrada (corre en segundo plano, sin ventana)
├── watcher.py                      # Vigilancia de la carpeta y organizacion
├── classifier.py                   # Clasificacion por extension/contenido/correcciones
├── renamer.py                      # Reglas de renombrado (kebab-case, fechas, etc.)
├── config_ui.py                    # Panel de control y ventanas de configuracion (Tkinter)
├── paths.py                        # Rutas de instalacion/configuracion
├── detectors/
│   ├── image.py                    # Fecha EXIF de fotos
│   ├── executable.py               # Nombre real de instaladores (.exe, .deb)
│   ├── document.py                 # Titulo de PDFs/DOCX/EPUB
│   └── data.py                     # Tema de archivos de datos (CSV/JSON/Excel)
├── install.sh                      # Instalador
├── instalar-organizador.sh         # Alias amigable de install.sh
├── config_default.yaml             # Configuracion por defecto
├── corrections_default.yaml        # Correcciones por defecto (vacio)
├── requirements.txt                # Dependencias de Python
├── downloads-organizer.desktop        # Acceso directo / autostart (app en segundo plano)
└── downloads-organizer-panel.desktop  # Acceso directo al Panel de control
```
