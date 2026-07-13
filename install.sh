#!/usr/bin/env bash
#
# Instalador del Organizador de Descargas para Chrome OS Flex (contenedor Linux).
# Uso: bash install.sh
#
set -euo pipefail

APP_NAME="downloads-organizer"
INSTALL_DIR="$HOME/.local/share/$APP_NAME"
BIN_DIR="$HOME/.local/bin"
DESKTOP_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"
CONFIG_DIR="$HOME/.config/$APP_NAME"
VENV_DIR="$INSTALL_DIR/venv"

# Directorio donde esta este script (los archivos fuente de la app)
SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "=========================================================="
echo " Instalando el Organizador de Descargas"
echo "=========================================================="

# ---------------------------------------------------------------
# 1. Dependencias del sistema
# ---------------------------------------------------------------
echo
echo "[1/7] Instalando paquetes del sistema (puede pedir tu contrasena)..."

sudo apt-get update -qq

PAQUETES_BASE=(
  python3
  python3-venv
  python3-pip
  python3-tk
  python3-gi
  python3-gi-cairo
  gir1.2-gtk-3.0
  libmagic1
  libjpeg-dev
  zlib1g-dev
)
sudo apt-get install -y "${PAQUETES_BASE[@]}"

# El paquete de AppIndicator cambia de nombre segun la version de Debian/Ubuntu.
if sudo apt-get install -y gir1.2-ayatanaappindicator3-0.1 2>/dev/null; then
  echo "  -> Usando libayatana-appindicator"
elif sudo apt-get install -y gir1.2-appindicator3-0.1 2>/dev/null; then
  echo "  -> Usando libappindicator3"
else
  echo "  AVISO: no se pudo instalar el paquete de AppIndicator."
  echo "  El icono en la bandeja podria no verse. pystray usara un modo alternativo."
fi

# ---------------------------------------------------------------
# 2. Entorno virtual Python (con acceso a paquetes del sistema para GTK)
# ---------------------------------------------------------------
echo
echo "[2/7] Creando entorno virtual de Python..."
mkdir -p "$INSTALL_DIR"
python3 -m venv --system-site-packages "$VENV_DIR"

# ---------------------------------------------------------------
# 3. Dependencias Python
# ---------------------------------------------------------------
echo
echo "[3/7] Instalando dependencias de Python (esto puede tardar unos minutos)..."
"$VENV_DIR/bin/pip" install --upgrade pip -q
"$VENV_DIR/bin/pip" install -r "$SOURCE_DIR/requirements.txt" -q

# ---------------------------------------------------------------
# 4. Copiar la aplicacion
# ---------------------------------------------------------------
echo
echo "[4/7] Copiando la aplicacion a $INSTALL_DIR ..."
for archivo in app.py watcher.py classifier.py renamer.py tray_app.py config_ui.py paths.py \
               config_default.yaml corrections_default.yaml downloads-organizer.desktop; do
  cp "$SOURCE_DIR/$archivo" "$INSTALL_DIR/"
done
cp -r "$SOURCE_DIR/detectors" "$INSTALL_DIR/"

mkdir -p "$CONFIG_DIR"

# ---------------------------------------------------------------
# 5. Lanzador y acceso directo del menu de aplicaciones
# ---------------------------------------------------------------
echo
echo "[5/7] Creando el acceso directo en el menu de aplicaciones..."
mkdir -p "$BIN_DIR" "$DESKTOP_DIR"

cat > "$BIN_DIR/$APP_NAME" <<EOF
#!/usr/bin/env bash
# Registra siempre la salida en arranque.log (ademas de mostrarla si se
# ejecuta desde una terminal), para poder diagnosticar fallos al abrir
# la app desde el menu de aplicaciones, donde no se ve ninguna terminal.
mkdir -p "$CONFIG_DIR"
exec "$VENV_DIR/bin/python3" "$INSTALL_DIR/app.py" "\$@" 2>&1 | tee -a "$CONFIG_DIR/arranque.log"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

sed "s|__EXEC__|$BIN_DIR/$APP_NAME|g" "$SOURCE_DIR/downloads-organizer.desktop" > "$DESKTOP_DIR/downloads-organizer.desktop"
chmod +x "$DESKTOP_DIR/downloads-organizer.desktop"
cp "$DESKTOP_DIR/downloads-organizer.desktop" "$INSTALL_DIR/downloads-organizer.desktop"

# ---------------------------------------------------------------
# 6. Autostart opcional
# ---------------------------------------------------------------
echo
echo "[6/7] Configurando el inicio automatico..."
read -r -p "    ¿Quieres que la app se inicie sola cada vez que arranques Linux? [S/n]: " respuesta
respuesta=${respuesta:-S}
if [[ "$respuesta" =~ ^[Ss]$ ]]; then
  mkdir -p "$AUTOSTART_DIR"
  cp "$DESKTOP_DIR/downloads-organizer.desktop" "$AUTOSTART_DIR/downloads-organizer.desktop"
  echo "    Inicio automatico activado. (Puedes cambiarlo despues desde el icono de la bandeja)."
else
  echo "    Inicio automatico NO activado. Podras activarlo luego desde el icono de la bandeja."
fi

# ---------------------------------------------------------------
# 7. Primera ejecucion
# ---------------------------------------------------------------
echo
echo "[7/7] Iniciando la app por primera vez..."
echo
echo "=========================================================="
echo " ¡Instalacion completa!"
echo "=========================================================="
echo " La app se abrira ahora. Elige la carpeta que quieres"
echo " organizar y quedara minimizada en la bandeja del sistema."
echo
echo " La proximas veces puedes abrirla desde el menu de"
echo " aplicaciones de Linux, buscando 'Organizador de Descargas'."
echo "=========================================================="

nohup "$BIN_DIR/$APP_NAME" >/dev/null 2>&1 &
disown

echo
echo "Listo. La app esta en marcha (revisa la bandeja del sistema)."
