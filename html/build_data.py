#!/usr/bin/env python3
"""Prépare les données embarquées dans la plateforme HTML (fichiers, hachés de flags, solutions)."""
import base64, hashlib, io, json, tarfile, zipfile
from pathlib import Path

PACK = Path(__file__).resolve().parent.parent
SALT = "sos-station-orbitale/"
WEB = "http://station.local:8080"
REG = "http://registre.station.local:8090"

ch = json.load(open(PACK / "challenges.json", encoding="utf-8"))["challenges"]
b64 = lambda b: base64.b64encode(b).decode()


def xo(t, k="sos-station"):
    """Masquage léger (XOR + base64) : évite que les flags apparaissent en clair dans la page."""
    return b64(bytes(ord(ch) ^ ord(k[i % len(k)]) for i, ch in enumerate(t)))


def norm(flag, ci):
    f = flag.strip()
    return f.lower() if ci else f


SOL = {
 "01": ["Ouvre `message_accueil.txt` et recopie le code de confirmation."],
 "02": ["C'est du Base64 : CyberChef `From Base64`, ou l'onglet Décodeur ici."],
 "03": ["`strings carnet.bin | grep -i flag`."],
 "04": ["ROT13 : CyberChef `ROT13` (ou Décodeur → ROT13)."],
 "05": ["Décodeur : `From Hex` → `XOR Brute Force` (la clé 2a donne du Base64 lisible) → `From Base64`."],
 "06": ["`exiftool coque.jpg` : le champ `Comment` contient le flag."],
 "07": ["`file schema.pdf` : c'est un PNG. Ouvre-le comme image : le flag est écrit dessus."],
 "08": ["`binwalk image_soute.jpg` repère une archive Zip après la fin de l'image.", "`binwalk -e image_soute.jpg` (ou `unzip image_soute.jpg`) extrait `secret.txt`."],
 "09": ["`zsteg -a capteur.png | grep -i flag` : le message est dans les bits de poids faible des pixels."],
 "10": ["`steghide extract -sf coffre.jpg -p orbite` : le mot de passe est un mot du thème (orbite). Extrait `contenu.txt`."],
 "11": ["Ouvre `echo.wav` dans Audacity (piste → Spectrogramme) : le texte est dessiné dans les fréquences."],
 "12": ["Wireshark : filtre `http`, puis clic droit → Follow → TCP Stream sur la requête `/message`."],
 "13": ["`exiftool` : l'indice dit que la suite est accrochée au fichier.", "`binwalk -e boite_noire.jpg` extrait `journal.db`.", "`sqlite3 journal.db \"select contenu from logs;\"` : une ligne est du Base64.", "CyberChef `From Base64` → flag."],
 "14": ["Dans `registre.csv`, le module au statut `secours` est M-07.", "Sur la page du registre, M-07 s'appelle « Balise Aurore ».", "Flag : `balise_aurore` (minuscules, `_`)."],
 "15": ["Afficher la source de `/` : un commentaire renvoie à `/robots.txt`.", "`/robots.txt` interdit `/console-secours`.", "Cette page exige un cookie `acces=technicien` : ajoute-le dans les DevTools (Application → Cookies), recharge."],
 "16": ["Injection SQL dans le champ identifiant : `' OR '1'='1' -- ` (mot de passe quelconque).", "Correction à montrer en débrief : requête paramétrée `WHERE user=? AND pwd=?`."],
 "17": ["Décompresse l'archive, parcours l'arborescence.", "`grep -ri backup var/log/` indique le fichier `/opt/station/archives/sauvegarde_2041.pdf`.", "`file` révèle une base SQLite (extension trafiquée). `select * from journal` : une entrée est de l'hexadécimal.", "`From Hex` → flag."],
 "B1": ["Un lecteur de QR code (`zbarimg soute.png` ou un téléphone) lit le flag malgré les dégâts : la correction d'erreurs compense."],
 "B2": ["C'est du Brainfuck : exécute `terminal.bf` dans un interpréteur."],
 "B3": ["Remplace `doc=1` par d'autres numéros dans l'URL : `doc=7` révèle le flag (IDOR)."],
}

challenges = []
names = set()
for c in ch:
    fl = [Path(p).name for p in c["files"]]
    names.update(fl)
    desc = c["description"].replace("{{WEB_URL}}", WEB).replace("{{REGISTRE_URL}}", REG)
    challenges.append({
        "id": c["id"], "name": c["name"], "category": c["category"], "difficulty": c["difficulty"],
        "value": c["value"], "description": desc, "hint": c["hint"], "files": fl,
        "ci": c["case_insensitive"],
        "hash": hashlib.sha256((SALT + norm(c["flag"], c["case_insensitive"])).encode()).hexdigest(),
        "fx": xo(c["flag"]), "solution": SOL[c["id"]],
    })

# fichiers « simples » (aucune archive embarquée : les archives sont reconstruites dans la page)
paths = {Path(p).name: PACK / p for c in ch for p in c["files"]}
composite = {"image_soute.jpg", "boite_noire.jpg", "ordinateur_de_bord.tar.gz", "coffre.jpg"}
files = {n: b64(p.read_bytes()) for n, p in paths.items() if n not in composite and p.exists()}
files["coffre.jpg"] = b64((PACK / "organisateur/coffre_cover.jpg").read_bytes())


def split_zip(p):
    d = p.read_bytes()
    off = d.find(b"PK\x03\x04")
    assert off > 1000
    z = zipfile.ZipFile(io.BytesIO(d[off:]))
    return d[:off], z


base8, z8 = split_zip(paths["image_soute.jpg"])
base13, z13 = split_zip(paths["boite_noire.jpg"])

tar_entries = []
with tarfile.open(paths["ordinateur_de_bord.tar.gz"]) as tf:
    for m in tf.getmembers():
        if m.isdir():
            tar_entries.append({"p": m.name + "/", "d": 1})
        else:
            data = tf.extractfile(m).read()
            if m.name.endswith("rapport_final.pdf"):
                tar_entries.append({"p": m.name, "gen": "pdf"})   # PDF reconstruit dans la page
            else:
                tar_entries.append({"p": m.name, "b": b64(data)})

data = {
    "challenges": challenges,
    "files": files,
    "parts": {
        "image_soute_base": b64(base8), "secret_txt": b64(z8.read("secret.txt")),
        "boite_noire_base": b64(base13), "journal_db": b64(z13.read("journal.db")),
    },
    "tar": tar_entries,
    "x": {"steg": xo("FLAG{mot_de_passe_devine}"), "panel": xo("FLAG{cookie_technicien}"), "sqli": xo("FLAG{console_ouverte}"), "idor": xo("FLAG{archive_voisine}")},
}
out = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
(Path(__file__).resolve().parent / "data.json").write_text(out, encoding="utf-8")
print(len(out) // 1024, "Ko de données ;", len(challenges), "défis ;", len(files), "fichiers directs ;", len(tar_entries), "entrées tar")
