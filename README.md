# 🛰️ SOS Station Orbitale

**CTF d'entraînement pour s'exercer avant le CTF inter-campus d'Ynov Campus, à Ynov Sophia.**
Une station spatiale en panne, 20 défis (Very Easy / Easy) à résoudre pour la sauver. Tout est fictif et local.

**Catégories :** forensique, stéganographie, cryptographie, réseau (analyse de captures), web, SQL, audio (spectrogramme)…

## S'entraîner

| Option | Comment |
|---|---|
| **Dans le navigateur** | Ouvre `html/sos-station-orbitale.html` (un seul fichier, aucun serveur) : défis, scoreboard, indices, boîte à outils, navigateur simulé et terminal Linux simulé. Le bouton « ▶ Lancer le module dans le terminal » charge le défi directement. |
| **Vrai Linux (Docker)** | `cd poste-joueur && ./lancer.sh` (Windows : `.\lancer.ps1`) : Ubuntu avec les vrais outils (`exiftool`, `binwalk`, `steghide`, `tshark`…), les pièces jointes et les cibles web. |
| **Mode salle** | `./lancer-salle.sh` : un poste hébergé, une équipe par compte SSH (`equipe01`…). Voir `poste-joueur/LISEZMOI.md`. |
| **Vrai CTF (CTFd)** | `challenges.json` + `import_ctfd.py` (`--dry-run` d'abord), cibles web dans `infra/`. |

## Contenu du dépôt

- `html/` : la plateforme autonome, ses sources (`template.html`, `term.js`, `build_*.py`) et ses tests.
- `attachments/` : pièces jointes des défis (générées par `build_all.py`).
- `poste-joueur/` : poste Linux réel (Dockerfile, compose, commandes `mission` et `soumettre`).
- `infra/` : cible web Flask volontairement vulnérable et registre (`docker-compose.yml`).
- `challenges.json`, `import_ctfd.py`, `verify.py` : définition des défis, import CTFd, vérification des solutions.
- `GUIDE_COMPLET.md` : énoncés, indices, recettes et solutions de chaque défi.
- `organisateur/` : matériel pour fabriquer le vrai `coffre.jpg` (steghide, mot de passe `orbite`).
- `BRIEF_FIRAS_ET_SON_IA.md` : dossier de passation (objectif, logique, comment refaire).

## ⚠️ À savoir

- Le dépôt contient les flags et les solutions : si tu veux jouer sans spoiler, ne lis ni `GUIDE_COMPLET.md`, ni `challenges.json`, ni `organisateur/`.
- Les flags sont aussi lisibles dans le code de la page : c'est un outil d'entraînement, pas un classement fiable. Pour un vrai CTF, utilise CTFd.
- Le poste Docker et le mode salle n'ont pas été testés en conditions réelles ; l'import CTFd non plus.
- Tout est fictif : n'attaque que les cibles de ce CTF.

## Auteur

Créé par [ADsansGluten](https://github.com/ADsansGluten).
