#!/usr/bin/env python3
"""Druckervorlagen pruefen (laeuft bei jeder Aenderung unter vorlagen/ auf GitHub):
gueltiges JSON, Versionsnummer vorhanden, und bei geaenderten Vorlagen hoeher als vorher – nie rueckwaerts.
Ohne hoehere Nummer bieten installierte PrintDocks „Vorlage aktualisieren“ gar nicht erst an."""
import glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = sys.argv[1] if len(sys.argv) > 1 else "HEAD~1"
vt = lambda v: tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])
fehler = 0
for path in sorted(glob.glob(os.path.join(ROOT, "vorlagen", "*.json"))):
    rel = os.path.relpath(path, ROOT)
    try:
        data = json.load(open(path, encoding="utf-8"))
    except ValueError as e:
        print(f"FEHLER {rel}: kein gültiges JSON ({e})"); fehler += 1; continue
    if not data:
        continue
    ver = data.get("version")
    if not ver or not re.fullmatch(r"\d+\.\d+\.\d+", str(ver)):
        print(f"FEHLER {rel}: \"version\" fehlt oder hat nicht die Form 1.0.0"); fehler += 1; continue
    if any(int(x) > 99 for x in str(ver).split(".")[1:]):
        print(f"FEHLER {rel}: eine Stelle über 99 ({ver})"); fehler += 1
    bild = str(data.get("bild") or "")
    if bild:
        import base64
        try:
            raw = base64.b64decode(bild.split(",", 1)[1], validate=True) if bild.startswith("data:image/png;base64,") else b""
        except ValueError:
            raw = b""
        if not raw.startswith(b"\x89PNG"):
            print(f"FEHLER {rel}: \"bild\" muss ein eingebettetes PNG sein (data:image/png;base64,…)"); fehler += 1
        elif len(raw) > 150 * 1024:
            print(f"FEHLER {rel}: Bild zu groß ({len(raw) // 1024} KB, höchstens 150 KB)"); fehler += 1
    pap = data.get("papiere")
    if pap is not None and not (isinstance(pap, list) and all(isinstance(m, str) and
                                re.fullmatch(r"[a-z0-9]+_[a-z0-9.-]+_[\d.]+x[\d.]+(mm|in)", m) for m in pap)):
        print(f"FEHLER {rel}: \"papiere\" muss eine Liste von PWG-Namen sein (z. B. iso_a4_210x297mm)"); fehler += 1
    old = subprocess.run(["git", "-C", ROOT, "show", f"{BASE}:{rel}"], capture_output=True, text=True)
    if old.returncode != 0:
        continue   # neue Vorlage
    try:
        before = json.loads(old.stdout)
    except ValueError:
        continue
    if before == data:
        continue
    bv = before.get("version")
    if bv and vt(ver) <= vt(bv):
        print(f"FEHLER {rel}: geändert, aber Version {ver} ist nicht höher als vorher ({bv})"); fehler += 1
print(f"Vorlagen geprüft, {fehler} Fehler")
sys.exit(1 if fehler else 0)
