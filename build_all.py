#!/usr/bin/env python3
"""
build_all.py - fabrique les pièces jointes du CTF « SOS Station Orbitale ».

Dépendances : Python 3 + Pillow + numpy + scipy + opencv-python (cv2).
Usage       : python3 build_all.py
Résultat    : dossier attachments/<NN-slug>/... (à téléverser dans CTFd) et
              dossier organisateur/ (cover pour le défi steghide).

Tout est fictif et local. Les flags sont ceux de challenges.json.
"""
import base64
import codecs
import io
import os
import shutil
import sqlite3
import struct
import tarfile
import tempfile
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "attachments"
ORGA = ROOT / "organisateur"

FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(size):
    try:
        return ImageFont.truetype(FONT_MONO_BOLD, size)
    except OSError:
        return ImageFont.load_default(size)


def d(slug):
    p = OUT / slug
    p.mkdir(parents=True, exist_ok=True)
    return p


# --------------------------------------------------------------------------
# Image de base : ciel étoilé + silhouette de station (dessinée ici, libre)
# --------------------------------------------------------------------------
def base_image(w=640, h=400, seed=1):
    r = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None]
    sky = np.zeros((h, w, 3))
    sky[..., 0] = 8 + 20 * y
    sky[..., 1] = 10 + 25 * y
    sky[..., 2] = 30 + 60 * y
    img = Image.fromarray(sky.astype("uint8"))
    dr = ImageDraw.Draw(img)
    for _ in range(140):
        x, yy = int(r.integers(0, w)), int(r.integers(0, h))
        c = int(r.integers(120, 255))
        dr.point((x, yy), fill=(c, c, c))
    # coque centrale + panneaux solaires + module
    dr.rectangle((w * 0.30, h * 0.46, w * 0.70, h * 0.58), fill=(160, 165, 180))
    dr.rectangle((w * 0.42, h * 0.34, w * 0.58, h * 0.46), fill=(130, 135, 150))
    dr.rectangle((w * 0.05, h * 0.48, w * 0.28, h * 0.56), fill=(40, 70, 140))
    dr.rectangle((w * 0.72, h * 0.48, w * 0.95, h * 0.56), fill=(40, 70, 140))
    for i in range(1, 6):
        x = w * 0.05 + i * (w * 0.23 / 6)
        dr.line((x, h * 0.48, x, h * 0.56), fill=(90, 120, 200))
        x2 = w * 0.72 + i * (w * 0.23 / 6)
        dr.line((x2, h * 0.48, x2, h * 0.56), fill=(90, 120, 200))
    dr.ellipse((w * 0.47, h * 0.38, w * 0.53, h * 0.44), fill=(255, 200, 80))
    return img


def jpeg_bytes(img, comment=None, exif=None, quality=90):
    buf = io.BytesIO()
    kw = {"quality": quality}
    if comment is not None:
        kw["comment"] = comment
    if exif is not None:
        kw["exif"] = exif
    img.save(buf, "JPEG", **kw)
    return buf.getvalue()


def exif_stub(desc, artist):
    ex = Image.Exif()
    ex[0x010E] = desc      # ImageDescription
    ex[0x013B] = artist    # Artist
    ex[0x0131] = "CamBord v2.1"  # Software
    return ex


def make_zip(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            zi = zipfile.ZipInfo(name, date_time=(2041, 3, 12, 2, 14, 7))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data)
    return buf.getvalue()


def sqlite_bytes(sql_script):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t) / "x.db"
        con = sqlite3.connect(p)
        con.executescript(sql_script)
        con.commit()
        con.close()
        return p.read_bytes()


# --------------------------------------------------------------------------
# 01 - 03 : sanity checks
# --------------------------------------------------------------------------
def build_01():
    p = d("01-balise-de-detresse")
    (p / "message_accueil.txt").write_text(
        "=== BALISE DE DETRESSE - STATION ORBITALE ===\n"
        "Transmission recue 5/5.\n"
        "Code de confirmation : FLAG{bienvenue_a_bord}\n"
        "Merci de recopier ce code tel quel dans le scoreboard.\n",
        encoding="utf-8")


def build_02():
    p = d("02-frequence-d-urgence")
    (p / "frequence.txt").write_text(
        base64.b64encode(b"FLAG{reception_5_sur_5}").decode() + "\n")


def build_03():
    p = d("03-carnet-de-bord")
    rng = np.random.default_rng(3)
    data = (rng.integers(0, 256, 2000, dtype=np.uint8).tobytes()
            + b"FLAG{journal_intact}"
            + rng.integers(0, 256, 1500, dtype=np.uint8).tobytes())
    (p / "carnet.bin").write_bytes(data)


# --------------------------------------------------------------------------
# 04 - 05 : crypto
# --------------------------------------------------------------------------
def build_04():
    p = d("04-rotation-d-antenne")
    (p / "antenne.txt").write_text(codecs.encode("FLAG{antenne_realignee}", "rot13") + "\n")


def build_05():
    p = d("05-transmission-multi-couches")
    b64 = base64.b64encode(b"FLAG{trois_couches_pelees}")
    xored = bytes(b ^ 0x2A for b in b64)
    (p / "transmission.txt").write_text(xored.hex() + "\n")


# --------------------------------------------------------------------------
# 06 - 08 : forensics fichier isolé
# --------------------------------------------------------------------------
def build_06():
    p = d("06-metadonnees-du-cliche")
    img = base_image(seed=6)
    data = jpeg_bytes(img, comment=b"FLAG{exif_bavard}",
                      exif=exif_stub("Cliche de la coque - module C", "Equipe maintenance"))
    (p / "coque.jpg").write_bytes(data)


def build_07():
    p = d("07-fichier-deguise")
    img = Image.new("RGB", (760, 170), (0, 0, 0))
    dr = ImageDraw.Draw(img)
    dr.text((20, 20), "SCHEMA - CIRCUIT DE SECOURS", font=font(22), fill=(120, 200, 255))
    dr.text((20, 85), "FLAG{mauvaise_etiquette}", font=font(38), fill=(255, 255, 255))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    (p / "schema.pdf").write_bytes(buf.getvalue())   # PNG avec extension .pdf


def build_08():
    p = d("08-passager-clandestin")
    img = base_image(seed=8)
    jpg = jpeg_bytes(img)
    z = make_zip({"secret.txt": b"FLAG{accroche_a_la_fin}\n"})
    (p / "image_soute.jpg").write_bytes(jpg + z)


# --------------------------------------------------------------------------
# 09 - 11 : stégano
# --------------------------------------------------------------------------
def lsb_embed(img, msg):
    bits = "".join(format(c, "08b") for c in msg.encode()) + "00000000"
    arr = np.array(img.convert("RGB"))
    flat = arr.reshape(-1)
    assert len(bits) <= flat.size
    for i, b in enumerate(bits):
        flat[i] = (flat[i] & 0xFE) | int(b)
    return Image.fromarray(flat.reshape(arr.shape))


def build_09():
    p = d("09-image-sous-l-image")
    img = lsb_embed(base_image(320, 240, seed=9), "FLAG{lsb_revele}")
    img.save(p / "capteur.png")


def build_10():
    """steghide n'est pas disponible ici : on prépare la cover + le script."""
    ORGA.mkdir(exist_ok=True)
    img = base_image(640, 400, seed=10)
    (ORGA / "coffre_cover.jpg").write_bytes(jpeg_bytes(img, quality=92))
    (ORGA / "contenu.txt").write_text("FLAG{mot_de_passe_devine}\n")
    (ORGA / "make_coffre_steghide.sh").write_text(
        "#!/bin/sh\n"
        "# Fabrique coffre.jpg (défi 10). Nécessite steghide : sudo apt install steghide\n"
        "set -e\n"
        "cd \"$(dirname \"$0\")\"\n"
        "steghide embed -cf coffre_cover.jpg -ef contenu.txt -p orbite -sf coffre.jpg -f\n"
        "mkdir -p ../attachments/10-coffre-verrouille\n"
        "cp coffre.jpg ../attachments/10-coffre-verrouille/coffre.jpg\n"
        "# Vérification :\n"
        "steghide extract -sf coffre.jpg -p orbite -xf /tmp/coffre_check.txt -f && cat /tmp/coffre_check.txt\n"
        "rm -f coffre.jpg\n")
    os.chmod(ORGA / "make_coffre_steghide.sh", 0o755)
    d("10-coffre-verrouille")  # dossier prêt à recevoir coffre.jpg


def text_mask(text, height=48):
    f = font(height)
    tmp = Image.new("L", (3000, height * 3), 0)
    ImageDraw.Draw(tmp).text((10, 10), text, font=f, fill=255)
    tmp = tmp.crop(tmp.getbbox())
    return np.array(tmp, dtype=float) / 255.0


def build_11():
    p = d("11-echo-dans-le-vide")
    mask = text_mask("FLAG{echo_spatial}", 48)
    H, W = mask.shape
    sr = 44100
    col_dur = 0.025
    spc = int(sr * col_dur)
    f_low, f_high = 1500.0, 9500.0
    freqs = f_high - (np.arange(H) / (H - 1)) * (f_high - f_low)   # ligne 0 = haut = fréquence haute
    out = []
    for c in range(W):
        n = np.arange(c * spc, (c + 1) * spc)
        amp = mask[:, c]
        act = np.where(amp > 0.3)[0]
        sig = np.zeros(spc)
        if len(act):
            ph = 2 * np.pi * freqs[act][:, None] * (n[None, :] / sr)
            sig = (amp[act][:, None] * np.sin(ph)).sum(axis=0)
        out.append(sig)
    audio = np.concatenate([np.zeros(sr // 2)] + out + [np.zeros(sr // 2)])
    audio = 0.8 * audio / (np.max(np.abs(audio)) + 1e-9)
    wavfile.write(p / "echo.wav", sr, (audio * 32767).astype(np.int16))


# --------------------------------------------------------------------------
# 12 : pcap (écrit à la main, checksums corrects)
# --------------------------------------------------------------------------
def _csum(b):
    if len(b) % 2:
        b += b"\x00"
    s = sum(struct.unpack("!%dH" % (len(b) // 2), b))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def _ip4(a):
    return bytes(int(x) for x in a.split("."))


def _tcp(src, dst, sport, dport, seq, ack, flags, data=b"", win=64240):
    hdr = struct.pack("!HHIIBBHHH", sport, dport, seq, ack, 5 << 4, flags, win, 0, 0)
    pseudo = _ip4(src) + _ip4(dst) + struct.pack("!BBH", 0, 6, len(hdr) + len(data))
    c = _csum(pseudo + hdr + data)
    return hdr[:16] + struct.pack("!H", c) + hdr[18:] + data


def _ip(src, dst, payload, ident):
    hdr = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(payload), ident, 0x4000, 64, 6, 0,
                      _ip4(src), _ip4(dst))
    c = _csum(hdr)
    return hdr[:10] + struct.pack("!H", c) + hdr[12:] + payload


def _eth(smac, dmac, payload):
    return bytes.fromhex(dmac.replace(":", "")) + bytes.fromhex(smac.replace(":", "")) \
        + b"\x08\x00" + payload


def http_flow(cli, srv, cport, t, req, resp, ident, isn_c, isn_s):
    """Retourne une liste de (timestamp, trame)."""
    cm, sm = "02:00:00:00:00:05", "02:00:00:00:00:09"
    SYN, SA, A, PA, FA = 0x02, 0x12, 0x10, 0x18, 0x11
    pk = []

    def add(dt, direction, flags, seq, ack, data=b""):
        nonlocal ident
        if direction == "c2s":
            seg = _tcp(cli, srv, cport, 80, seq, ack, flags, data)
            fr = _eth(cm, sm, _ip(cli, srv, seg, ident))
        else:
            seg = _tcp(srv, cli, 80, cport, seq, ack, flags, data)
            fr = _eth(sm, cm, _ip(srv, cli, seg, ident))
        ident += 1
        pk.append((t + dt, fr))

    c, s = isn_c, isn_s
    add(0.000, "c2s", SYN, c, 0)
    add(0.001, "s2c", SA, s, c + 1)
    add(0.002, "c2s", A, c + 1, s + 1)
    add(0.010, "c2s", PA, c + 1, s + 1, req)
    add(0.011, "s2c", A, s + 1, c + 1 + len(req))
    add(0.030, "s2c", PA, s + 1, c + 1 + len(req), resp)
    add(0.031, "c2s", A, c + 1 + len(req), s + 1 + len(resp))
    add(0.040, "c2s", FA, c + 1 + len(req), s + 1 + len(resp))
    add(0.041, "s2c", FA, s + 1 + len(resp), c + 2 + len(req))
    add(0.042, "c2s", A, c + 2 + len(req), s + 2 + len(resp))
    return pk


def build_12():
    p = d("12-transmissions-interceptees")
    cli, srv = "10.0.0.5", "10.0.0.9"
    flows = []
    # flux 1 : télémétrie banale (leurre)
    req1 = b"GET /telemetrie HTTP/1.1\r\nHost: station.local\r\nUser-Agent: capteur/1.0\r\n\r\n"
    body1 = b"temp=21.4;o2=20.9;pression=101.3;radiation=0.12\r\n"
    resp1 = (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: "
             + str(len(body1)).encode() + b"\r\n\r\n" + body1)
    flows += http_flow(cli, srv, 49832, 1_900_000_000.0, req1, resp1, 100, 1000, 5000)
    # flux 2 : le message intercepté
    req2 = b"GET /message HTTP/1.1\r\nHost: station.local\r\nUser-Agent: capteur/1.0\r\n\r\n"
    body2 = b"Message de la station : FLAG{paquets_captures}\r\n"
    resp2 = (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: "
             + str(len(body2)).encode() + b"\r\n\r\n" + body2)
    flows += http_flow(cli, srv, 49837, 1_900_000_004.0, req2, resp2, 200, 7000, 9000)
    # flux 3 : un autre leurre
    req3 = b"GET /ping HTTP/1.1\r\nHost: station.local\r\n\r\n"
    body3 = b"pong\r\n"
    resp3 = (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: "
             + str(len(body3)).encode() + b"\r\n\r\n" + body3)
    flows += http_flow(cli, srv, 49841, 1_900_000_009.0, req3, resp3, 300, 12000, 15000)
    flows.sort(key=lambda x: x[0])
    out = struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)
    for ts, fr in flows:
        sec = int(ts)
        usec = int(round((ts - sec) * 1_000_000))
        out += struct.pack("<IIII", sec, usec, len(fr), len(fr)) + fr
    (p / "transmissions.pcap").write_bytes(out)


# --------------------------------------------------------------------------
# 13 : boîte noire (chaînage)
# --------------------------------------------------------------------------
def build_13():
    p = d("13-boite-noire-du-module")
    flag_b64 = base64.b64encode(b"FLAG{boite_noire_decodee}").decode()
    db = sqlite_bytes(
        "CREATE TABLE logs(id INTEGER, contenu TEXT);"
        "INSERT INTO logs VALUES(1,'boot sequence ok');"
        "INSERT INTO logs VALUES(2,'pression module B: nominale');"
        f"INSERT INTO logs VALUES(3,'{flag_b64}');"
        "INSERT INTO logs VALUES(4,'arret programme');")
    z = make_zip({"journal.db": db})
    img = base_image(seed=13)
    jpg = jpeg_bytes(img, comment=b"indice: la suite est accrochee au fichier",
                     exif=exif_stub("Boite noire - module de secours", "Systeme embarque"))
    (p / "boite_noire.jpg").write_bytes(jpg + z)


# --------------------------------------------------------------------------
# 14 : registre (csv + page hébergée dans infra/registre)
# --------------------------------------------------------------------------
def build_14():
    p = d("14-registre-orbital")
    (p / "registre.csv").write_text(
        "module_id,responsable,statut\n"
        "M-03,A. Okonkwo,actif\n"
        "M-05,L. Petrov,maintenance\n"
        "M-07,R. Haddad,secours\n"
        "M-11,S. Moreau,actif\n", encoding="utf-8")


# --------------------------------------------------------------------------
# 17 : dump de l'ordinateur de bord (tar.gz)
# --------------------------------------------------------------------------
def build_17():
    p = d("17-ordinateur-de-bord")
    flag_hex = b"FLAG{dump_explore}".hex()
    db = sqlite_bytes(
        "CREATE TABLE journal(id INTEGER, horodatage TEXT, entree TEXT);"
        "INSERT INTO journal VALUES(1,'2041-03-10 08:00','controle thermique ok');"
        "INSERT INTO journal VALUES(2,'2041-03-11 14:32','rotation panneaux nord');"
        f"INSERT INTO journal VALUES(3,'2041-03-12 02:10','{flag_hex}');"
        "INSERT INTO journal VALUES(4,'2041-03-12 02:11','fin de sauvegarde');")
    logs = []
    for i in range(30):
        logs.append(f"[2041-03-12 01:{i:02d}:12] sensor: lecture {i} OK")
    logs.insert(17, "[2041-03-12 02:14:07] backup: copie du journal de bord -> "
                    "/opt/station/archives/sauvegarde_2041.pdf")
    logs.append("[2041-03-12 02:30:00] cron: nettoyage /tmp termine")
    fake_pdf = io.BytesIO()
    Image.new("RGB", (400, 200), (255, 255, 255)).save(fake_pdf, "PDF")
    with tempfile.TemporaryDirectory() as t:
        root = Path(t) / "ordinateur_de_bord"
        files = {
            "home/cmdt/Documents/rapport_mission_042.txt":
                b"Mission 42 : inspection coque, RAS. Prochaine rotation dans 3 jours.\n",
            "home/cmdt/Documents/liste_courses_bord.txt":
                b"- rations x40\n- joints de rechange\n- cafe (urgent)\n",
            "home/cmdt/Images/panneau_solaire.jpg":
                jpeg_bytes(base_image(seed=17), comment=b"RAS",
                           exif=exif_stub("Panneau solaire nord", "cmdt")),
            "home/cmdt/.bash_history": b"ls\ncd /opt/station\ncat config/station.conf\nexit\n",
            "var/log/maintenance.log": ("\n".join(logs) + "\n").encode(),
            "var/log/syslog": b"Mar 12 02:00:01 bord CRON[311]: (root) CMD (run-parts /etc/cron.hourly)\n",
            "opt/station/config/station.conf": b"# config station\nmode=nominal\nrelais=A\n",
            "opt/station/archives/rapport_final.pdf": fake_pdf.getvalue(),
            "opt/station/archives/sauvegarde_2041.pdf": db,   # extension trafiquée : c'est une base SQLite
            "tmp/.vide": b"",
        }
        for rel, data in files.items():
            fp = root / rel
            fp.parent.mkdir(parents=True, exist_ok=True)
            fp.write_bytes(data)

        def norm(ti):
            ti.uid = ti.gid = 0
            ti.uname = ti.gname = "root"
            ti.mtime = 2_300_000_000 - 30 * 86400
            return ti

        with tarfile.open(p / "ordinateur_de_bord.tar.gz", "w:gz") as tf:
            tf.add(root, arcname="ordinateur_de_bord", filter=norm)


# --------------------------------------------------------------------------
# B1 : QR abîmé  /  B2 : brainfuck
# --------------------------------------------------------------------------
def build_b1():
    import cv2
    p = d("B1-code-barres-de-la-soute")
    params = cv2.QRCodeEncoder_Params()
    params.correction_level = cv2.QRCodeEncoder_CORRECT_LEVEL_H
    enc = cv2.QRCodeEncoder_create(params)
    qr = enc.encode("FLAG{soute_scannee}")
    qr = (qr > 127).astype(np.uint8) * 255
    scale = 12
    big = np.kron(qr, np.ones((scale, scale), dtype=np.uint8))
    big = np.pad(big, 5 * scale, constant_values=255)
    img = Image.fromarray(big).convert("RGB")
    dr = ImageDraw.Draw(img)
    W, H = img.size
    # dégâts : déchirure + tache dans une zone de données (loin des 3 repères)
    dr.rectangle((W * 0.55, H * 0.58, W * 0.70, H * 0.68), fill=(255, 255, 255))
    dr.line((W * 0.52, H * 0.82, W * 0.80, H * 0.76), fill=(120, 120, 120), width=9)
    img.save(p / "soute.png")


def build_b2():
    p = d("B2-langage-machine")
    s = "FLAG{terminal_esoterique}"
    prog, prev = [], 0
    for ch in s:
        delta = ord(ch) - prev
        prog.append(("+" if delta >= 0 else "-") * abs(delta) + ".")
        prev = ord(ch)
    (p / "terminal.bf").write_text("".join(prog) + "\n")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    for fn in (build_01, build_02, build_03, build_04, build_05, build_06, build_07,
               build_08, build_09, build_10, build_11, build_12, build_13, build_14,
               build_17, build_b1, build_b2):
        fn()
        print("ok", fn.__name__)
    print("\nPièces jointes dans", OUT)


if __name__ == "__main__":
    main()
