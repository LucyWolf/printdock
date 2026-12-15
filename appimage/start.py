"""Start der AppImage-Fassung.

Die AppImage bringt Python, Qt, pycups und Pillow mit und dazu printdock.py in der Fassung, mit der sie gebaut
wurde. Updates kommen wie bei der normalen Installation als signierte printdock.py (geprueft beim Herunterladen)
nach ~/.local/share/printdock. Ist die dortige Fassung neuer, laeuft sie – so muss die AppImage selbst nur selten
neu, und der Schutz durch die Signatur bleibt derselbe.
"""
import os
import re
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLED = os.path.join(HERE, "printdock.py")
USER = os.path.join(os.path.expanduser("~/.local/share/printdock"), "printdock.py")


def version(path):
    try:
        with open(path, encoding="utf-8") as f:
            m = re.search(r'^APP_VERSION = "([0-9.]+)"', f.read(), re.M)
        return tuple(int(x) for x in m.group(1).split(".")) if m else ()
    except (OSError, ValueError):
        return ()


chosen = USER if version(USER) > version(BUNDLED) else BUNDLED
os.environ["PRINTDOCK_APPIMAGE_BUNDLED"] = BUNDLED
sys.argv[0] = chosen
runpy.run_path(chosen, run_name="__main__")
