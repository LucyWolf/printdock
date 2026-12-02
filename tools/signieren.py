#!/usr/bin/env python3
"""Signaturen für alles, was PrintDock aus dem Netz nachlädt: printdock.py (Updates), Vorlagen, Sprachdateien.

PrintDock nimmt diese Dateien nur an, wenn die Signatur (Datei + ".sig", Ed25519, base64) zum eingebauten
öffentlichen Schlüssel passt. Der geheime Schlüssel liegt nur lokal (nie im Repo, nie bei GitHub):
    ~/.config/printdock-signatur/ed25519.pem

    tools/signieren.py                 alle signierpflichtigen Dateien signieren, die sich geändert haben
    tools/signieren.py DATEI …         genau diese signieren
    tools/signieren.py --pruefen       alle Signaturen prüfen (öffentlicher Schlüssel: tools/signatur.pub)
"""
import base64
import glob
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = os.path.expanduser("~/.config/printdock-signatur/ed25519.pem")
PUB = os.path.join(ROOT, "tools", "signatur.pub")


def pflichtig():
    """Dateien, die PrintDock aus dem Netz lädt und deshalb signiert sein müssen."""
    files = ["printdock.py"]
    files += sorted(os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "vorlagen", "*.json")))
    files += sorted(os.path.relpath(f, ROOT) for f in glob.glob(os.path.join(ROOT, "sprachen", "*.json")))
    return files


def signieren(rel):
    path = os.path.join(ROOT, rel)
    with tempfile.TemporaryDirectory() as t:
        raw = os.path.join(t, "sig")
        subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", KEY, "-rawin", "-in", path, "-out", raw], check=True)
        sig = base64.b64encode(open(raw, "rb").read()).decode() + "\n"
    with open(path + ".sig", "w") as f:
        f.write(sig)


def gueltig(rel):
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path + ".sig"):
        return False
    with tempfile.TemporaryDirectory() as t:
        raw = os.path.join(t, "sig")
        try:
            open(raw, "wb").write(base64.b64decode(open(path + ".sig").read().strip(), validate=True))
        except ValueError:
            return False
        r = subprocess.run(["openssl", "pkeyutl", "-verify", "-pubin", "-inkey", PUB, "-rawin", "-in", path,
                            "-sigfile", raw], capture_output=True)
        return r.returncode == 0


def main(args):
    if args[:1] == ["--pruefen"]:
        kaputt = [f for f in pflichtig() if not gueltig(f)]
        for f in kaputt:
            print(f"Signatur fehlt oder passt nicht: {f}")
        print(f"{len(pflichtig()) - len(kaputt)} von {len(pflichtig())} Signaturen gültig")
        return 1 if kaputt else 0
    if not os.path.exists(KEY):
        print(f"Kein Signierschlüssel unter {KEY} – hier kann nicht signiert werden.")
        return 1
    todo = args or [f for f in pflichtig() if not gueltig(f)]
    for f in todo:
        signieren(f)
        print("signiert:", f)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
