#!/usr/bin/env bash
# Punto de entrada con nombre amigable para el usuario final.
# Simplemente ejecuta install.sh, que contiene toda la logica de instalacion.
set -euo pipefail
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec bash "$DIR/install.sh" "$@"
