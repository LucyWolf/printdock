#!/bin/bash
# Baut PrintDock-x86_64.AppImage. Laeuft im Release-Workflow (ubuntu) und laesst sich lokal in einem
# Ubuntu-Container nachstellen. Braucht: curl, gcc, libcups2-dev (fuer pycups), file.
#
#   appimage/bauen.sh [ZIELORDNER]
#
# Aufbau: fertiges Python als AppImage (python-appimage, manylinux_2_28 – PySide6 braucht glibc 2.28), darin
# PySide6, Pillow, pycups; dazu printdock.py und appimage/start.py. Was PrintDock nicht braucht (QtWebEngine,
# Qt3D, QtQuick …), fliegt raus – sonst waere die Datei mehrere hundert MB gross.
set -euo pipefail
cd "$(dirname "$0")/.."
OUT="${1:-$PWD}"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

PY_URL="https://github.com/niess/python-appimage/releases/download/python3.12/python3.12.15-cp312-cp312-manylinux_2_28_x86_64.AppImage"
TOOL_URL="https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-x86_64.AppImage"

curl -fsSL -o "$WORK/python.AppImage" "$PY_URL"
curl -fsSL -o "$WORK/appimagetool" "$TOOL_URL"
chmod +x "$WORK/python.AppImage" "$WORK/appimagetool"
(cd "$WORK" && ./python.AppImage --appimage-extract >/dev/null)
APPDIR="$WORK/squashfs-root"
PY="$APPDIR/opt/python3.12/bin/python3.12"

"$PY" -m pip install -q --no-warn-script-location --upgrade pip
"$PY" -m pip install -q --no-warn-script-location "PySide6==6.10.*" "pillow==11.*" "pycups==2.*"

# Unbenutzte Qt-Teile entfernen (PrintDock braucht QtCore, QtGui, QtWidgets, QtPdf, QtPrintSupport, QtDBus)
SITE="$("$PY" -c 'import site; print(site.getsitepackages()[0])')"
Q="$SITE/PySide6"
rm -rf "$Q"/Qt/lib/libQt6WebEngine* "$Q"/Qt/lib/libQt63D* "$Q"/Qt/lib/libQt6Quick* "$Q"/Qt/lib/libQt6Qml* \
       "$Q"/Qt/lib/libQt6Multimedia* "$Q"/Qt/lib/libQt6Charts* "$Q"/Qt/lib/libQt6DataVisualization* \
       "$Q"/Qt/lib/libQt6Graphs* "$Q"/Qt/lib/libQt6Designer* "$Q"/Qt/lib/libQt6Location* "$Q"/Qt/lib/libQt6Sensors* \
       "$Q"/Qt/lib/libQt6Bluetooth* "$Q"/Qt/lib/libQt6Nfc* "$Q"/Qt/lib/libQt6SpatialAudio* "$Q"/Qt/lib/libQt6Pdf[QW]uick* \
       "$Q"/Qt/libexec/QtWebEngineProcess "$Q"/Qt/resources "$Q"/Qt/translations/qtwebengine* \
       "$Q"/Qt/qml "$Q"/Qt/plugins/qmltooling "$Q"/Qt/plugins/sceneparsers "$Q"/Qt/plugins/renderers \
       "$Q"/Qt/plugins/multimedia "$Q"/Qt/plugins/designer "$Q"/Qt/plugins/geometryloaders \
       "$Q"/QtWebEngine* "$Q"/Qt3D* "$Q"/QtQuick* "$Q"/QtQml* "$Q"/QtMultimedia* "$Q"/QtCharts* \
       "$Q"/QtDataVisualization* "$Q"/QtGraphs* "$Q"/QtDesigner* "$Q"/QtLocation* "$Q"/QtSensors* \
       "$Q"/QtBluetooth* "$Q"/QtNfc* "$Q"/QtSpatialAudio* "$Q"/designer "$Q"/assistant "$Q"/linguist \
       "$Q"/lupdate "$Q"/lrelease "$Q"/qmlls "$Q"/qmlformat "$Q"/qmllint "$Q"/examples "$Q"/include "$Q"/glue
find "$APPDIR" -name __pycache__ -prune -exec rm -rf {} +

# Wirklich startfaehig? Alle Module laden, die PrintDock benutzt
QT_QPA_PLATFORM=offscreen "$PY" -c "
from PySide6 import QtCore, QtGui, QtWidgets, QtPdf, QtPrintSupport
import cups, PIL.Image
print('Module ok, Qt', QtCore.qVersion())"

# PrintDock dazu; Start ueber appimage/start.py (neuere signierte Fassung aus ~/.local/share/printdock bevorzugt)
mkdir -p "$APPDIR/opt/printdock"
cp printdock.py printdock.py.sig appimage/start.py "$APPDIR/opt/printdock/"
rm -f "$APPDIR"/*.desktop "$APPDIR"/*.png "$APPDIR"/*.svg "$APPDIR/.DirIcon" "$APPDIR"/usr/share/applications/*.desktop \
      "$APPDIR"/usr/share/metainfo/*.xml
cp appimage/printdock.desktop "$APPDIR/printdock.desktop"
cp appimage/printdock.png "$APPDIR/printdock.png"
cp appimage/printdock.png "$APPDIR/.DirIcon"
# In der Python-AppImage ist AppRun ein Symlink auf python3.12 – ohne rm wuerde cat durch ihn hindurchschreiben
rm -f "$APPDIR/AppRun"
cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/bash
HERE="$(dirname "$(readlink -f "$0")")"
export PYTHONNOUSERSITE=1
unset PYTHONHOME PYTHONPATH
exec "$HERE/opt/python3.12/bin/python3.12" -s "$HERE/opt/printdock/start.py" "$@"
EOF
chmod +x "$APPDIR/AppRun"

ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$WORK/appimagetool" --no-appstream "$APPDIR" "$OUT/PrintDock-x86_64.AppImage" >/dev/null
ls -l "$OUT/PrintDock-x86_64.AppImage"
