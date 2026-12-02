#!/usr/bin/env python3
"""Génère enonces.json (SANS flags : seulement leur empreinte salée) pour les commandes mission / soumettre."""
import hashlib, json, os
ici = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(ici, "..", "challenges.json"), encoding="utf-8"))
out = []
for c in d["challenges"]:
    f = c["flag"]; ci = bool(c.get("case_insensitive"))
    norm = f.strip().lower() if ci else f.strip()
    files = [os.path.basename(x) for x in c["files"]]
    dirs = {os.path.basename(os.path.dirname(x)) for x in c["files"]}
    out.append({"id": c["id"], "name": c["name"], "category": c["category"], "difficulty": c["difficulty"],
                "value": c["value"], "description": c["description"], "hint": c["hint"], "files": files,
                "dir": dirs.pop() if dirs else None, "ci": ci,
                "hash": hashlib.sha256(("sos-station-orbitale/" + norm).encode()).hexdigest()})
json.dump(out, open(os.path.join(ici, "enonces.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(out), "défis écrits")
