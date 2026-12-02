# SOS Station Orbitale — pack CTF débutants (v1)

20 défis Very Easy / Easy (17 principaux + 3 bonus), thème fictif, tout local.
**⚠️ Dossier organisateur : il contient les flags (`challenges.json`, `verify.py`). Ne le distribue pas aux joueurs.**

## Contenu

| Élément | Rôle |
|---|---|
| `attachments/<défi>/` | Pièces jointes **joueurs**, déjà fabriquées (à téléverser dans CTFd) |
| `challenges.json` | Énoncés, indices, flags, points, fichiers de chaque défi |
| `import_ctfd.py` | Crée les défis dans CTFd via l'API (flags, indices, tags, fichiers) |
| `infra/` | Cible web Flask (défis 15, 16, B3) + registre OSINT (défi 14), en Docker |
| `poste-joueur/` | **Vrai Linux (Docker)** pour s'entraîner : outils + pièces jointes + cibles web, `./lancer.sh` |
| `organisateur/` | Cover + script pour fabriquer le défi 10 (steghide) |
| `build_all.py` | Régénère toutes les pièces jointes |
| `verify.py` | Rejoue la solution de chaque défi et compare au flag |
| `GUIDE_COMPLET.md` | Énoncés, recettes manuelles, solutions pas à pas, table des flags |

## Déploiement (réseau isolé de la salle)

```bash
# 1) CTFd (scoreboard, équipes, soumission)
git clone https://github.com/CTFd/CTFd.git && cd CTFd && docker compose up -d   # http://<ip>:8000
#    -> terminer l'assistant d'installation, choisir le mode « Teams », puis
#       Admin > Settings > Access Tokens > Generate

# 2) Cibles web + registre (remplace par l'IP LAN du serveur)
cd infra && BIND_IP=192.168.50.10 docker compose up -d --build
#    cible web : http://192.168.50.10:8080   registre : http://192.168.50.10:8090

# 3) Défi 10 (steghide) : à fabriquer sur une machine qui a steghide
sudo apt install steghide && ./organisateur/make_coffre_steghide.sh

# 4) Import des défis (d'abord à blanc)
python3 import_ctfd.py --dry-run
python3 import_ctfd.py --url http://192.168.50.10:8000 --token ctfd_xxxxx \
    --web-url http://192.168.50.10:8080 --registre-url http://192.168.50.10:8090 --hidden
```

`--hidden` crée les défis cachés : tu les révèles au lancement. Si tu relances l'import, les défis déjà présents (même nom) sont ignorés.
Si tu fais l'import **avant** de fabriquer `coffre.jpg`, le défi 10 est créé sans fichier : téléverse-le ensuite à la main dans CTFd.

## Vérifier

```bash
python3 verify.py        # 17 OK, 2 à contrôler à l'œil (7 et 11), 1 SKIP (10)
```

## Ce qui a été testé, et ce qui ne l'a pas été

- ✅ Chaque pièce jointe contient bien son flag (rejoué en Python par `verify.py`), cibles web testées via le client de test Flask, checksums IP/TCP du `.pcap` valides, QR abîmé relu par OpenCV.
- 👁 Défis 7 et 11 : texte lu à l'écran (image et spectrogramme).
- ⚠️ **Non testé avec les vrais outils** (absents de l'environnement de génération) : `exiftool`, `binwalk`, `zsteg`, `steghide`, `zbarimg`, Wireshark. Lance-les une fois sur les fichiers avant la séance.
- ⚠️ `import_ctfd.py` testé contre un faux serveur qui imite l'API, **pas contre un vrai CTFd** : fais d'abord un `--dry-run`, puis un import de 2-3 défis (`--only 01,02`) avant le lot complet.
- ⚠️ Défi 10 : pièce jointe non pré-fabriquée (voir ci-dessus).
