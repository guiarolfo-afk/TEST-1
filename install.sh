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
  libmagic1
  libjpeg-dev
  zlib1g-dev
)
sudo apt-get install -y "${PAQUETES_BASE[@]}"

# Nota: Chrome OS Flex (Crostini) no soporta iconos de bandeja del sistema
# para apps Linux, asi que esta app no usa GTK ni AppIndicator. El control
# se hace con una ventana normal (Tkinter), que si funciona bien.

# ---------------------------------------------------------------
# 2. Entorno virtual Python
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
for archivo in app.py watcher.py classifier.py renamer.py config_ui.py paths.py \
               config_default.yaml corrections_default.yaml \
               downloads-organizer.desktop downloads-organizer-panel.desktop; do
  cp "$SOURCE_DIR/$archivo" "$INSTALL_DIR/"
done
cp -r "$SOURCE_DIR/detectors" "$INSTALL_DIR/"

mkdir -p "$CONFIG_DIR"

# ---------------------------------------------------------------
# 5. Lanzadores y accesos directos del menu de aplicaciones
# ---------------------------------------------------------------
echo
echo "[5/7] Creando los accesos directos en el menu de aplicaciones..."
mkdir -p "$BIN_DIR" "$DESKTOP_DIR"

cat > "$BIN_DIR/$APP_NAME" <<EOF
#!/usr/bin/env bash
exec "$VENV_DIR/bin/python3" "$INSTALL_DIR/app.py" "\$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME"

cat > "$BIN_DIR/$APP_NAME-panel" <<EOF
#!/usr/bin/env bash
exec "$VENV_DIR/bin/python3" "$INSTALL_DIR/config_ui.py" "\$@"
EOF
chmod +x "$BIN_DIR/$APP_NAME-panel"

sed "s|__EXEC__|$BIN_DIR/$APP_NAME|g" "$SOURCE_DIR/downloads-organizer.desktop" > "$DESKTOP_DIR/downloads-organizer.desktop"
chmod +x "$DESKTOP_DIR/downloads-organizer.desktop"
cp "$DESKTOP_DIR/downloads-organizer.desktop" "$INSTALL_DIR/downloads-organizer.desktop"

sed "s|__EXEC__|$BIN_DIR/$APP_NAME-panel|g" "$SOURCE_DIR/downloads-organizer-panel.desktop" > "$DESKTOP_DIR/downloads-organizer-panel.desktop"
chmod +x "$DESKTOP_DIR/downloads-organizer-panel.desktop"
cp "$DESKTOP_DIR/downloads-organizer-panel.desktop" "$INSTALL_DIR/downloads-organizer-panel.desktop"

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
  echo "    Inicio automatico activado. (Puedes cambiarlo despues desde el Panel de control)."
else
  echo "    Inicio automatico NO activado. Podras activarlo luego desde el Panel de control."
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
echo " Nota: Chrome OS no soporta iconos de bandeja del sistema"
echo " para apps Linux, asi que esta app corre en segundo plano"
echo " SIN ventana visible. Para ver el estado, pausarla o"
echo " detenerla, abre 'Organizador de Descargas - Panel de"
echo " control' desde el menu de aplicaciones de Linux."
echo
echo " Ahora se abrira una ventana de bienvenida para elegir la"
echo " carpeta a organizar."
echo "=========================================================="

nohup "$BIN_DIR/$APP_NAME" >"$CONFIG_DIR/arranque.log" 2>&1 &
disown

echo
echo "Listo. La app esta en marcha en segundo plano."
echo "Abre el Panel de control desde el menu de aplicaciones para verificarlo."
