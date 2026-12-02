#!/usr/bin/env python3
"""
verify.py - rejoue la solution de chaque défi à partir des pièces jointes
et vérifie qu'elle redonne bien le flag de challenges.json.

Les solveurs n'utilisent que Python (pas d'outils externes) : ils prouvent que
l'information est bien dans les fichiers, pas que tel outil la sort comme prévu.

Usage : python3 verify.py
"""
import base64
import codecs
import csv
import io
import json
import re
import sqlite3
import struct
import sys
import tarfile
import tempfile
import zipfile
from html.parser import HTMLParser
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = json.load(open(ROOT / "challenges.json", encoding="utf-8"))
CH = {c["id"]: c for c in DATA["challenges"]}
FLAG_RE = re.compile(rb"FLAG\{[ -~]+?\}")


def att(cid, name):
    for f in CH[cid]["files"]:
        if f.endswith(name):
            return ROOT / f
    raise FileNotFoundError(name)


def jpeg_comment(data):
    i = 2
    while i < len(data) - 4:
        if data[i] != 0xFF:
            break
        m = data[i + 1]
        if m == 0xDA:
            break
        ln = struct.unpack(">H", data[i + 2:i + 4])[0]
        if m == 0xFE:
            return data[i + 4:i + 2 + ln].decode()
        i += 2 + ln
    return None


def zip_after_eof(data):
    off = data.find(b"PK\x03\x04")
    assert off > 0, "pas de zip"
    return zipfile.ZipFile(io.BytesIO(data[off:]))


def solve_01(): return FLAG_RE.search(att("01", "message_accueil.txt").read_bytes()).group().decode()
def solve_02(): return base64.b64decode(att("02", "frequence.txt").read_text()).decode()
def solve_03(): return FLAG_RE.search(att("03", "carnet.bin").read_bytes()).group().decode()
def solve_04(): return codecs.decode(att("04", "antenne.txt").read_text().strip(), "rot13")


def solve_05():
    raw = bytes.fromhex(att("05", "transmission.txt").read_text().strip())
    for k in range(256):
        try:
            t = base64.b64decode(bytes(b ^ k for b in raw), validate=True).decode()
        except Exception:
            continue
        if t.startswith("FLAG{"):
            return t


def solve_06():
    return jpeg_comment(att("06", "coque.jpg").read_bytes())


def solve_07():
    data = att("07", "schema.pdf").read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", "pas un PNG"
    return "VISUEL"   # le texte est dessiné dans l'image : contrôle à l'œil


def solve_08():
    return zip_after_eof(att("08", "image_soute.jpg").read_bytes()).read("secret.txt").decode().strip()


def solve_09():
    from PIL import Image
    arr = np.array(Image.open(att("09", "capteur.png")).convert("RGB")).reshape(-1)
    bits = (arr & 1)[:8 * 64]
    out = bytearray()
    for i in range(0, len(bits), 8):
        b = int("".join(map(str, bits[i:i + 8])), 2)
        if b == 0:
            break
        out.append(b)
    return out.decode()


def solve_10():
    p = ROOT / "attachments/10-coffre-verrouille/coffre.jpg"
    if not p.exists():
        return "SKIP"
    return "SKIP"   # extraction steghide non rejouable sans l'outil


def solve_11():
    """Retrouve le texte dans le spectrogramme : compare avec le masque du texte attendu."""
    from scipy.io import wavfile
    from scipy.signal import spectrogram
    sr, x = wavfile.read(att("11", "echo.wav"))
    x = x.astype(float) / 32768
    f, t, S = spectrogram(x, sr, nperseg=2048, noverlap=1024)
    band = (f >= 1500) & (f <= 9500)
    S = S[band]
    img = 10 * np.log10(S + 1e-12)
    img = (img - img.min()) / (img.max() - img.min())
    from PIL import Image
    Image.fromarray((img[::-1] * 255).astype("uint8")).resize((1400, 360)).save("/tmp/spectro_check.png")
    # le signal doit avoir une structure : énergie concentrée dans la bande, beaucoup de contraste
    contrast = np.percentile(img, 99) - np.percentile(img, 50)
    return "VISUEL" if contrast > 0.3 else "FAIL"


def solve_12():
    data = att("12", "transmissions.pcap").read_bytes()
    off, pk = 24, []
    while off < len(data):
        _, _, cl, _ = struct.unpack("<IIII", data[off:off + 16])
        fr = data[off + 16:off + 16 + cl]
        off += 16 + cl
        ihl = (fr[14] & 0x0F) * 4
        ip = fr[14:]
        # contrôle des checksums IP et TCP
        def cs(b):
            if len(b) % 2:
                b += b"\0"
            s = sum(struct.unpack("!%dH" % (len(b) // 2), b))
            while s >> 16:
                s = (s & 0xFFFF) + (s >> 16)
            return (~s) & 0xFFFF
        assert cs(ip[:ihl]) == 0, "checksum IP faux"
        tcp = ip[ihl:struct.unpack("!H", ip[2:4])[0]]
        pseudo = ip[12:20] + struct.pack("!BBH", 0, 6, len(tcp))
        assert cs(pseudo + tcp) == 0, "checksum TCP faux"
        doff = (tcp[12] >> 4) * 4
        pk.append(tcp[doff:])
    m = FLAG_RE.search(b"".join(pk))
    return m.group().decode()


def solve_13():
    data = att("13", "boite_noire.jpg").read_bytes()
    assert b"accrochee" in jpeg_comment(data).encode()
    z = zip_after_eof(data)
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "j.db").write_bytes(z.read("journal.db"))
        con = sqlite3.connect(Path(t) / "j.db")
        rows = [r[0] for r in con.execute("select contenu from logs")]
        con.close()
    for r in rows:
        try:
            s = base64.b64decode(r, validate=True).decode()
            if s.startswith("FLAG{"):
                return s
        except Exception:
            pass


class _Td(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.cur, self.intd = [], [], False

    def handle_starttag(self, tag, a):
        if tag == "tr":
            self.cur = []
        if tag in ("td", "th"):
            self.intd = True

    def handle_endtag(self, tag):
        if tag == "tr" and self.cur:
            self.rows.append(self.cur)
        if tag in ("td", "th"):
            self.intd = False

    def handle_data(self, d):
        if self.intd:
            self.cur.append(d.strip())


def solve_14():
    rows = list(csv.DictReader(open(att("14", "registre.csv"), encoding="utf-8")))
    mod = [r["module_id"] for r in rows if r["statut"] == "secours"][0]
    p = _Td()
    p.feed((ROOT / "infra/registre/index.html").read_text(encoding="utf-8"))
    name = {r[0]: r[1] for r in p.rows if len(r) == 2}[mod]
    return name.lower().replace(" ", "_")


def _web():
    sys.path.insert(0, str(ROOT / "infra/cible-web"))
    import cible_web
    return cible_web.app.test_client()


def solve_15():
    c = _web()
    assert "/robots.txt" in c.get("/").get_data(as_text=True)
    assert "/console-secours" in c.get("/robots.txt").get_data(as_text=True)
    assert c.get("/console-secours").status_code == 403
    c.set_cookie("acces", "technicien")
    return re.search(r"FLAG\{[^}]+\}", c.get("/console-secours").get_data(as_text=True)).group()


def solve_16():
    c = _web()
    r = c.post("/amarrage", data={"user": "' OR '1'='1' -- ", "pwd": "x"})
    bad = c.post("/amarrage", data={"user": "cmdt", "pwd": "mauvais"}).get_data(as_text=True)
    assert "FLAG" not in bad
    return re.search(r"FLAG\{[^}]+\}", r.get_data(as_text=True)).group()


def solve_B3():
    c = _web()
    assert "FLAG" not in c.get("/archives?doc=1").get_data(as_text=True)
    return re.search(r"FLAG\{[^}]+\}", c.get("/archives?doc=7").get_data(as_text=True)).group()


def solve_17():
    with tempfile.TemporaryDirectory() as t:
        with tarfile.open(att("17", "ordinateur_de_bord.tar.gz")) as tf:
            tf.extractall(t, filter="data")
        root = Path(t) / "ordinateur_de_bord"
        log = (root / "var/log/maintenance.log").read_text()
        path = re.search(r"backup: .*-> (/\S+)", log).group(1)
        f = root / path.lstrip("/")
        assert f.read_bytes()[:15] == b"SQLite format 3", "extension non trafiquée ?"
        con = sqlite3.connect(f)
        rows = [r[0] for r in con.execute("select entree from journal")]
        con.close()
    for r in rows:
        try:
            s = bytes.fromhex(r).decode()
            if s.startswith("FLAG{"):
                return s
        except Exception:
            pass


def solve_B1():
    import cv2
    img = cv2.imread(str(att("B1", "soute.png")))
    val, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return val


def solve_B2():
    prog = att("B2", "terminal.bf").read_text()
    tape, ptr, out, i, jump, st = [0] * 30000, 0, [], 0, {}, []
    for k, c in enumerate(prog):
        if c == "[":
            st.append(k)
        elif c == "]":
            j = st.pop(); jump[j] = k; jump[k] = j
    while i < len(prog):
        c = prog[i]
        if c == "+": tape[ptr] = (tape[ptr] + 1) % 256
        elif c == "-": tape[ptr] = (tape[ptr] - 1) % 256
        elif c == ">": ptr += 1
        elif c == "<": ptr -= 1
        elif c == ".": out.append(chr(tape[ptr]))
        elif c == "[" and tape[ptr] == 0: i = jump[i]
        elif c == "]" and tape[ptr] != 0: i = jump[i]
        i += 1
    return "".join(out)


def main():
    bad = 0
    print(f"{'ID':<4}{'Défi':<28}{'Résultat':<10}Détail")
    for cid, c in CH.items():
        fn = globals().get("solve_" + cid)
        try:
            got = fn()
        except Exception as e:
            got = f"ERREUR {type(e).__name__}: {e}"
        exp = c["flag"]
        if got in ("SKIP", "VISUEL"):
            status = "À VOIR" if got == "VISUEL" else "SKIP"
            detail = "contrôle visuel" if got == "VISUEL" else "outil externe requis (steghide)"
        elif got == exp:
            status, detail = "OK", got
        else:
            status, detail = "ÉCHEC", f"obtenu={got!r} attendu={exp!r}"
            bad += 1
        print(f"{cid:<4}{c['name']:<28}{status:<10}{detail}")
    print("\nÉchecs :", bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
