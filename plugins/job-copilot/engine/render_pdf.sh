#!/bin/bash
# Render an HTML file to PDF with headless Chrome.
# Usage: scripts/render_pdf.sh input.html output.pdf
set -euo pipefail
IN="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
OUT="$2"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer \
  --print-to-pdf="$OUT" "file://$IN" 2>/dev/null
echo "Wrote $OUT"
