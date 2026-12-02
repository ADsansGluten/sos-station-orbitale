#!/usr/bin/env python3
"""
import_ctfd.py - importe les défis de challenges.json dans CTFd via son API REST.

Pourquoi l'API et pas l'import « Backup » de CTFd : l'import de sauvegarde écrase toute
l'instance et exige un schéma exactement identique à la version de CTFd ; l'API, elle,
ajoute simplement les défis et reste stable d'une version à l'autre.

Prérequis : un token d'admin CTFd (Admin -> Settings -> Access Tokens -> Generate).
Aucune dépendance externe (bibliothèque standard uniquement).

Exemples
  # 1) répétition à blanc : affiche ce qui serait créé, ne touche à rien
  python3 import_ctfd.py --dry-run

  # 2) vrai import
  python3 import_ctfd.py --url http://192.168.50.10:8000 --token ctfd_xxxxx \
      --web-url http://192.168.50.10:8080 --registre-url http://192.168.50.10:8090

  # importer cachés (à révéler le jour J) / seulement certains défis
  python3 import_ctfd.py ... --hidden --only 01,02,03
"""
import argparse
import json
import sys
import uuid
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


class Api:
    def __init__(self, base, token):
        self.base = base.rstrip("/")
        self.token = token

    def _do(self, method, path, data=None, headers=None):
        h = {"Authorization": f"Token {self.token}"}
        h.update(headers or {})
        req = urllib.request.Request(self.base + path, data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            raise SystemExit(f"HTTP {e.code} sur {method} {path} : {e.read().decode('utf-8', 'replace')[:300]}")
        except urllib.error.URLError as e:
            raise SystemExit(f"Impossible de joindre {self.base} : {e.reason}")

    def json(self, method, path, payload=None):
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        return self._do(method, path, body, {"Content-Type": "application/json"})

    def upload(self, challenge_id, filepath):
        boundary = uuid.uuid4().hex
        parts = []
        for k, v in (("challenge_id", str(challenge_id)), ("type", "challenge")):
            parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
        head = (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; '
                f'filename="{filepath.name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
        parts += [head, filepath.read_bytes(), f"\r\n--{boundary}--\r\n".encode()]
        return self._do("POST", "/api/v1/files", b"".join(parts),
                        {"Content-Type": f"multipart/form-data; boundary={boundary}"})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", help="URL de CTFd, ex. http://192.168.50.10:8000")
    ap.add_argument("--token", help="token d'admin CTFd")
    ap.add_argument("--web-url", help="URL de la cible web (défis 15, 16, B3)")
    ap.add_argument("--registre-url", help="URL du registre OSINT (défi 14)")
    ap.add_argument("--only", help="liste d'identifiants séparés par des virgules (ex. 01,02,B1)")
    ap.add_argument("--hidden", action="store_true", help="créer les défis à l'état caché")
    ap.add_argument("--dry-run", action="store_true", help="n'écrit rien, affiche le plan")
    a = ap.parse_args()

    data = json.load(open(ROOT / "challenges.json", encoding="utf-8"))
    chs = data["challenges"]
    if a.only:
        wanted = {x.strip().upper() for x in a.only.split(",")}
        chs = [c for c in chs if c["id"].upper() in wanted]

    if not a.dry_run:
        for opt in ("url", "token", "web_url", "registre_url"):
            if not getattr(a, opt):
                sys.exit(f"--{opt.replace('_', '-')} est requis (ou utilise --dry-run)")

    subs = {"{{WEB_URL}}": (a.web_url or "http://<ip-serveur>:8080").rstrip("/"),
            "{{REGISTRE_URL}}": (a.registre_url or "http://<ip-serveur>:8090").rstrip("/")}
    state = "hidden" if a.hidden else "visible"
    api = None if a.dry_run else Api(a.url, a.token)

    existing = set()
    if api:
        r = api.json("GET", "/api/v1/challenges?view=admin")
        existing = {c["name"] for c in r.get("data", [])}

    missing, created = [], 0
    for c in chs:
        desc = c["description"]
        for k, v in subs.items():
            desc = desc.replace(k, v)
        files = [ROOT / f for f in c["files"]]
        for f in files:
            if not f.exists():
                missing.append((c["id"], str(f.relative_to(ROOT))))
        tag = f"[{c['id']}] {c['name']} ({c['category']}, {c['difficulty']}, {c['value']} pts)"
        if c["name"] in existing:
            print("déjà présent, ignoré :", tag)
            continue
        if a.dry_run:
            print("à créer :", tag, "| fichiers :", len(files), "| flag insensible à la casse" if c["case_insensitive"] else "")
            continue
        r = api.json("POST", "/api/v1/challenges", {
            "name": c["name"], "category": c["category"], "description": desc,
            "value": c["value"], "state": state, "type": "standard"})
        cid = r["data"]["id"]
        api.json("POST", "/api/v1/flags", {
            "challenge_id": cid, "content": c["flag"], "type": "static",
            "data": "case_insensitive" if c["case_insensitive"] else ""})
        api.json("POST", "/api/v1/hints", {"challenge_id": cid, "content": c["hint"], "cost": 0})
        api.json("POST", "/api/v1/tags", {"challenge_id": cid, "value": c["difficulty"]})
        for f in files:
            if f.exists():
                api.upload(cid, f)
        created += 1
        print("créé :", tag)

    print(f"\n{'Plan' if a.dry_run else 'Terminé'} : {len(chs)} défi(s) traité(s)" + ("" if a.dry_run else f", {created} créé(s)"))
    if missing:
        print("\n/!\\ Fichiers manquants (défis créés SANS ces pièces jointes) :")
        for cid, f in missing:
            print(f"   défi {cid} : {f}")
        print("   -> pour le défi 10 : lance organisateur/make_coffre_steghide.sh puis téléverse coffre.jpg à la main.")


if __name__ == "__main__":
    main()
