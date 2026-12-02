# SOS Station Orbitale — dossier complet pour Firas et son IA

> Document de passation. Il explique **ce qui a été construit**, **pourquoi**, **comment ça marche**, **comment l'utiliser**,
> et **ce qu'il faut (à une IA et à toi) pour le refaire, le modifier ou l'étendre**.
> ⚠️ Ce dossier contient les **flags et les solutions** : ne le donne pas aux participants.

---

## 1. En une phrase

Un **CTF d'entraînement pour grands débutants** (1res années Ynov), à thème fictif « station orbitale endommagée »,
**20 défis Very Easy / Easy**, avec :
1. toutes les **pièces jointes déjà fabriquées**,
2. un **import automatique dans CTFd**,
3. une **infra web isolée** (Docker) pour les défis web et OSINT,
4. une **plateforme HTML autonome** (un seul fichier) pour s'entraîner « comme si c'était le vrai », sans rien installer.

**Objectif** : préparer les 1res années au CTF inter-campus qui a lieu dans environ 2 semaines (à partir du 17 nov. 2026) : leur faire manipuler
les réflexes de base (lire un fichier, `strings`, métadonnées, encodages, stégano simple, pcap, source d'une page web, cookies, IDOR, SQLi basique)
et leur faire **enchaîner des outils** (binwalk → sqlite3 → CyberChef).

---

## 2. Le brief d'origine (ce qu'Adrien a demandé)

- Très Easy / Easy uniquement, **3 sanity checks d'abord**, ~15 défis (on en a 20 : 17 + 3 bonus).
- Catégories : Forensics (dump de système de fichiers et fichier isolé), réseau (pcap), crypto/encodage, stéganographie, OSINT, recoupement,
  web (view-source, robots.txt, cookies, IDOR, SQLi basique), divers (QR, brainfuck).
- Pour **chaque** défi : nom, catégorie, difficulté, énoncé thématique + 1 indice, **recette exacte de fabrication**, pièces jointes, flag, solution pas à pas.
- Infra : CTFd dans Docker, fichiers téléchargeables, VM web isolée, pages statiques.
- Formats de flag : `FLAG{texte_ici}` (statique, recopié tel quel) ou « à compléter » (minuscules, `_` entre les mots, ex. `module_de_secours`).
- Règles : **tout est fictif et local** ; on n'attaque que les cibles du CTF.

---

## 3. Les livrables (tous les fichiers)

| Fichier | Contenu | Pour qui |
|---|---|---|
| `BRIEF_FIRAS_ET_SON_IA.md` | Ce document | Firas + son IA |
| `sos-station-ctf.zip` | **Pack organisateur** : pièces jointes, `challenges.json`, import CTFd, infra Docker, guide, vérificateur | Organisateur (contient les flags) |
| `sos-station-orbitale.html` | **Plateforme d'entraînement autonome** (1 fichier, ~1,8 Mo, s'ouvre dans un navigateur) | Joueurs / entraînement |
| `sos-station-ctf-repo.zip` | **Dépôt git prêt à pousser** (pack + sources de la plateforme + tests + README), 1 commit initial | Organisateur / Firas |
| `dossier-complet-firas.zip` | Tout ce qui précède dans un seul zip | Firas |

Aussi en ligne : la plateforme est publiée comme *artifact* Claude (lien dans la conversation avec Adrien).

### Contenu du pack (`sos-station-ctf.zip`)

```
sos-station-ctf/
├─ LISEZMOI.md              déploiement en 4 étapes + ce qui a été testé ou non
├─ GUIDE_COMPLET.md         règles, infra, les 20 défis (énoncé, indice, recette, flag, solution), table des flags, annexe outils
├─ challenges.json          source de vérité : id, nom, catégorie, difficulté, points, énoncé, indice, flag, case_insensitive, fichiers
├─ build_all.py             (re)génère toutes les pièces jointes dans attachments/
├─ verify.py                rejoue la solution de chaque défi en Python et compare au flag
├─ import_ctfd.py           importe les défis dans CTFd via l'API REST (stdlib uniquement)
├─ attachments/<NN-slug>/   pièces jointes « joueurs » (sauf le défi 10, voir §10)
├─ infra/
│   ├─ docker-compose.yml   cible web (8080) + registre OSINT (8090), BIND_IP pour limiter à l'IP du LAN
│   ├─ cible-web/           cible_web.py (Flask volontairement vulnérable) + Dockerfile
│   └─ registre/index.html  page statique du défi OSINT
└─ organisateur/            coffre_cover.jpg, contenu.txt, make_coffre_steghide.sh (fabrique le vrai coffre.jpg du défi 10)
```

---

## 4. Les 20 défis

Points = 25 (Very Easy) / 50–75 / 100 selon la difficulté réelle. Total : 1 325 pts.

| # | Nom | Catégorie | Diff. | Pts | Technique | Flag |
|---|---|---|---|---|---|---|
| 01 | Balise de détresse | Divers | VE | 25 | sanity check : copier le flag du fichier texte | `FLAG{bienvenue_a_bord}` |
| 02 | Fréquence d'urgence | Crypto | VE | 25 | Base64 | `FLAG{reception_5_sur_5}` |
| 03 | Carnet de bord | Forensics | VE | 25 | `strings … \| grep -i flag` sur un binaire | `FLAG{journal_intact}` |
| 04 | Rotation d'antenne | Crypto | E | 50 | ROT13 | `FLAG{antenne_realignee}` |
| 05 | Transmission multi-couches | Crypto | E | 75 | hex → XOR (clé 0x2a, brute force) → Base64 | `FLAG{trois_couches_pelees}` |
| 06 | Métadonnées du cliché | Forensics | E | 50 | `exiftool` : champ Comment du JPEG | `FLAG{exif_bavard}` |
| 07 | Fichier déguisé | Forensics | E | 50 | `file` : le « .pdf » est un PNG | `FLAG{mauvaise_etiquette}` |
| 08 | Passager clandestin | Forensics | E | 75 | zip ajouté après la fin du JPEG → `binwalk -e` | `FLAG{accroche_a_la_fin}` |
| 09 | Image sous l'image | Stégano | E | 75 | LSB dans un PNG → `zsteg` | `FLAG{lsb_revele}` |
| 10 | Coffre verrouillé | Stégano | E | 75 | `steghide extract`, mot de passe `orbite` | `FLAG{mot_de_passe_devine}` |
| 11 | Écho dans le vide | Stégano | E | 100 | texte écrit dans le **spectrogramme** d'un WAV | `FLAG{echo_spatial}` |
| 12 | Transmissions interceptées | Réseau | E | 75 | pcap : *Follow TCP Stream* (HTTP) | `FLAG{paquets_captures}` |
| 13 | Boîte noire du module | Forensics | E | 100 | JPEG + zip → SQLite (`journal.db`) → Base64 | `FLAG{boite_noire_decodee}` |
| 14 | Registre orbital | OSINT | E | 100 | recoupement CSV ↔ page web (M-07 = « Balise Aurore ») | `balise_aurore` (insensible à la casse) |
| 15 | Panneau de maintenance | Web | E | 75 | source → `/robots.txt` → `/console-secours` (403) → cookie `acces=technicien` | `FLAG{cookie_technicien}` |
| 16 | Console d'amarrage | Web | E | 100 | injection SQL : `' OR '1'='1' -- ` | `FLAG{console_ouverte}` |
| 17 | Ordinateur de bord | Forensics | E | 100 | dump `.tar.gz` : `grep` dans `var/log` → SQLite déguisée en `.pdf` → hex | `FLAG{dump_explore}` |
| B1 | Code-barres de la soute | Divers | E | 50 | QR code abîmé (correction d'erreurs niveau H) | `FLAG{soute_scannee}` |
| B2 | Langage machine | Divers | E | 50 | Brainfuck | `FLAG{terminal_esoterique}` |
| B3 | Archive voisine | Web | E | 50 | IDOR : `/archives?doc=7` | `FLAG{archive_voisine}` |

(VE = Very Easy, E = Easy.) Les énoncés, indices et solutions pas à pas sont dans `GUIDE_COMPLET.md`.

### Logique de conception (à respecter si tu ajoutes des défis)

- **Progression** : 3 sanity checks (01–03) pour vérifier que la soumission marche, puis des défis à **une seule idée** chacun, puis des défis qui **enchaînent 2–3 outils**.
- **Un défi = une technique reconnaissable** + un outil de la « trousse de départ » (`strings`, `file`, `exiftool`, `binwalk`, `zsteg`, `steghide`, `sqlite3`, Wireshark, CyberChef, DevTools).
- **Pas de devinette gratuite** : chaque étape se déduit d'un indice visible (nom du fichier, métadonnée, ligne de log, source de page…).
- **Thème fictif cohérent** (station, modules, balises, journal de bord) ; aucune donnée réelle, aucune cible réelle.
- **Deux formats de flag** : `FLAG{…}` (recopié tel quel) et « à compléter » (minuscules + `_`), ce dernier est validé **sans tenir compte de la casse**.

---

## 5. Architecture technique

### 5.1 Pièces jointes (`build_all.py`)
Python + **Pillow, numpy, scipy, opencv-python** (cv2 pour l'image de base et le QR). Les outils de forensics classiques n'étaient pas installés dans l'environnement de génération,
donc tout est fabriqué **à la main en Python** :

- JPEG avec **commentaire/EXIF** écrit à la main (défi 06), **zip ajouté après le marqueur de fin JPEG (EOI)** (08, 13), **PNG renommé `.pdf`** (07),
  **SQLite renommée `.pdf`** dans un **tar** (17), **LSB** écrit dans les pixels (09), **texte dessiné dans un spectrogramme** puis resynthétisé en WAV (11),
  **pcap construit paquet par paquet** avec **checksums IP/TCP valides** pour qu'il s'ouvre proprement dans Wireshark (12), **QR code niveau H** légèrement abîmé (B1), Brainfuck (B2),
  chaînes Base64/hex/ROT13/XOR (02, 04, 05).
- Le défi 10 (steghide) **ne peut pas** être fabriqué sans l'outil `steghide` : un script + une image de couverture sont fournis (§10).

### 5.2 Infra web (`infra/`)
- `cible_web.py` (Flask) : page d'accueil avec commentaire HTML, `/robots.txt`, `/console-secours` (cookie), `/amarrage` (**SQL par concaténation de chaînes**, volontairement injectable),
  `/archives?doc=N` (IDOR). SQLite en mémoire.
- `registre/index.html` : page statique servie par nginx pour le défi OSINT (14).
- `docker-compose.yml` : `BIND_IP` limite l'écoute à l'IP du LAN de la salle. **Réseau isolé obligatoire** (cible volontairement vulnérable).

### 5.3 CTFd (`import_ctfd.py`)
Script **stdlib uniquement** qui appelle l'API REST de CTFd (`/api/v1/challenges`, `/flags`, `/hints`, `/tags`, `/files`) avec `Authorization: Token …`.
Options : `--url --token --web-url --registre-url --only 01,02 --hidden --dry-run`. Les `{{WEB_URL}}` / `{{REGISTRE_URL}}` des énoncés sont remplacés par les vraies adresses.
Choisi plutôt que l'import « Backup » de CTFd (fragile selon les versions). **Testé uniquement contre un faux serveur** → voir §10.

### 5.4 Vérification (`verify.py`)
Rejoue la solution de chaque défi en Python sur les pièces jointes et les cibles (client de test Flask) et compare au flag.
Résultat attendu : 17 OK, 2 « à voir » (7 et 11 : lecture à l'œil), 1 SKIP (10 : pas de fichier steghide).

---

## 6. La plateforme HTML autonome (`sos-station-orbitale.html`)

**Idée** : permettre de s'entraîner « comme si c'était le vrai » **sans rien installer**, ouvert dans un navigateur ou dans le viewer d'artifacts Claude.
Tout est dans **un seul fichier** : l'application, les 20 défis, les pièces jointes (encodées), un navigateur simulé et une boîte à outils.

### 6.1 Ce que voit l'utilisateur (affichage)
Design « aurora » : fond sombre avec halos violet/cyan, panneaux en verre dépoli, coins arrondis, police Inter + JetBrains Mono, dégradé violet → cyan.

- **Barre du haut** (collante, floutée) : logo, onglets en pilule (`Défis · Scoreboard · Terminal · Navigateur · Boîte à outils · Règles`), nom d'équipe + score.
- **Au premier lancement** : fenêtre « Rejoindre la mission » → nom d'équipe → bouton **Embarquer**.
- **Onglet Défis** : bandeau d'accueil (titre dégradé, 3 compteurs *Points / Défis / Reste*, **anneau de progression**), filtres (*Tous / Non résolus / Résolus*),
  puis les défis **groupés par catégorie**, chaque catégorie ayant sa couleur (cartes avec liseré coloré, difficulté, points ; carte verte une fois résolue).
- **Fenêtre d'un défi** : énoncé, **pièces jointes** (boutons *Ouvrir dans la boîte à outils* / *Télécharger* / *Tout télécharger (.zip)*), **indice** (à révéler), champ **Flag** + *Soumettre*, retour « Correct ! +N points » ou « Incorrect ».
  Un **mode organisateur** (case à cocher en bas de l'onglet *Règles*) affiche la solution pas à pas ; les indices sont gratuits dans cet entraînement.
- **Scoreboard** : classement avec des **équipes fictives** (pour l'ambiance, seule ta ligne bouge), liste de tes résolutions avec l'heure, bouton de réinitialisation (double clic de confirmation).
- **Terminal** : un **terminal Linux simulé**, directement posé sur le module (voir §6.4). On démarre dans `~/missions`, avec les pièces jointes rangées comme dans le pack. Aucune VM, aucun WSL.
- **Navigateur** : faux navigateur (barre d'adresse, ←, ⟳, *Afficher la source*, **DevTools** avec *Application → Cookies* éditables et *Network*) qui « visite »
  `http://station.local:8080` et `http://registre.station.local:8090`. **Rien ne sort de la page** : les serveurs sont simulés en JavaScript.
- **Boîte à outils** : on choisit (ou importe) un fichier, puis on utilise les sous-onglets
  *Fichier* (type réel détecté, façon `file`, + métadonnées façon `exiftool`), *Strings*, *Hexdump*,
  *Décodeur* (mini-CyberChef : From/To Base64, From/To Hex, ROT13, Caesar, XOR, **XOR Brute Force**, From Binary, From Base32, Reverse, Magic, avec enchaînement de recettes),
  *SQLite* (lecteur de tables), *Archive* (façon `binwalk` / `binwalk -e` : repère et extrait les zip embarqués),
  *Image · LSB · QR* (aperçu, **scan LSB** façon `zsteg`, **lecteur QR**), *Audio* (**spectrogramme**), *Réseau* (pcap : liste des paquets, filtre, *Follow TCP Stream*),
  *Brainfuck* et *Steghide* (simulation : mot de passe `orbite`).
  Ce sont des **simulations simplifiées** : l'entraînement se fait ensuite avec les vrais outils.

### 6.2 Logique interne
- **Données** : `build_data.py` lit le pack et produit `data.json` : défis, **hachés SHA-256 salés** des flags (sel `sos-station-orbitale/`), solutions (`SOL`), fichiers en base64.
  La validation compare des **hachés** (pour les flags « à compléter », on normalise en minuscules avant de hacher). Les flags **ne sont pas en clair** dans le code de la page : ceux dont la page a besoin (mode organisateur, cibles web simulées, extraction steghide) sont **masqués** (XOR + base64, fonction `unx`). ⚠️ Ce masquage n'est **pas de la sécurité** : il évite qu'on trouve les flags en cherchant `FLAG{` dans le source, mais une personne motivée peut les retrouver (les pièces jointes sont dans la page, et on peut les décoder). La page est un outil d'entraînement, pas un coffre-fort : pour un vrai CTF noté, les flags se valident côté serveur (CTFd).
  `build_html.py` remplace le marqueur `__DATA__` du `template.html` par ce JSON → `sos-station-orbitale.html`.
- **Fichiers reconstruits à l'exécution** : le serveur d'artifacts **refuse** les contenus qui embarquent une archive/PDF, donc les zip/tar/gz sont **reconstruits en JavaScript** au chargement
  (zip « stored » avec CRC32, tar `ustar` avec somme de contrôle, gzip via `CompressionStream`, `inflate` via `DecompressionStream('deflate-raw')`). Les JPEG « avec zip à la fin » sont recollés de la même façon.
- **Outils en JS pur** : SHA-256 maison, FFT/spectrogramme, lecteur SQLite (pages b-tree), parseur pcap + suivi de flux TCP, scanner LSB, parseurs tar/zip, mini-évaluateur SQL
  (tokenizer, `OR/AND/NOT`, comparaisons, commentaires `--`) qui **reproduit le vrai comportement** de l'injection (`' OR '1'='1` sans commentaire échoue à cause de la précédence du `AND` ; `' OR '1'='1' -- ` réussit),
  **décodeur QR** complet (détection de version, masque, **correction d'erreurs Reed-Solomon**), navigateur simulé avec jar de cookies.
- **Persistance** : `localStorage` (équipe, résolutions, indices) dans un `try/catch` ; si indisponible, la page fonctionne en mémoire.
- **Spécificités du viewer d'artifacts** (sandbox) :
  - les **formulaires sont bloqués** → les boutons/Entrée déclenchent l'événement `submit` à la main (shim au début du script) ;
  - les **téléchargements** passent par la capacité `downloads` (`claude.use("downloads")`) ; extensions non autorisées (`.bin .pcap .wav .db .bf .tar.gz`) → livrées dans un `.zip` ; repli `<a download>` en fichier local ;
  - les scripts externes sont limités par la CSP (polices Google seulement) ; hors ligne la page retombe sur les polices du système.
- **Crochets de test** : `window.__ctf` expose `D, F, checkFlag, OPS, runRecipe, exif, binwalkScan, extractZips, stringsOf, lsbScan, wavParse, spectro, qrDecode, downloadAll…` pour les tests automatisés.

### 6.5 Poste Linux réel (Docker)
Dossier `poste-joueur/` : Dockerfile Ubuntu 24.04 avec les vrais outils (exiftool, binwalk, steghide, zsteg, tshark, sqlite3, zbarimg, sox…), pièces jointes dans `~/missions`, vrai `coffre.jpg` fabriqué au build (étape multi-stage), commandes `mission` et `soumettre`, et cibles web/registre joignables sous `station.local:8080` / `registre.station.local:8090`. Lancement : `./lancer.sh` ou `.\lancer.ps1`. **Image non construite dans l'environnement de génération (pas de réseau)** : à tester, noms de paquets possiblement à ajuster.

Mode salle (`docker-compose.salle.yml`, `lancer-salle.sh`) : le même poste hébergé avec sshd et un compte par équipe (equipe01…), sans sudo ; l'onglet Terminal de la page contient un encart « Besoin d'un vrai Linux ? » qui génère la commande `ssh`. **Non testé** (pas de Docker actif ici).

### 6.4 bis Boutons de module
Dans la fenêtre d'un défi, le bouton **« ▶ Lancer le module dans le terminal »** ouvre l'onglet Terminal, place l'utilisateur dans le dossier du module et affiche l'énoncé (`mission ID`) puis `ls`. La barre du terminal affiche le module actif avec **Énoncé**, **Quitter le module** (retour à `~/missions` + rappel de l'indice) et **Réinitialiser**. `soumettre` valide le module. Test : `html/test_module.py` (15 contrôles).

### 6.4 Le terminal intégré (`term.js`)
**But** : s'entraîner avec de vraies commandes Linux sans installer de VM ni WSL. C'est un **faux bash** écrit en JavaScript (fichier `html/term.js`, inclus dans la page par `build_html.py`).

- **Système de fichiers virtuel** : `~` = `/home/cadet`, et `~/missions/<ID>-<slug>/` contient les pièces jointes (mêmes noms de dossiers que `attachments/` du pack). Les défis sans pièce jointe ont un `LISEZMOI.txt` avec l'adresse de la cible. Les modifications (touch, `>`, `tar x`, `unzip`, `binwalk -e`…) vivent en mémoire ; le bouton *Réinitialiser* (ou `reset`) remet tout à neuf.
- **Le shell** : prompt `cadet@station:~/missions$`, historique (↑/↓), complétion (Tab) des commandes et des chemins, Ctrl+L / Ctrl+C, guillemets, variables (`$HOME`), `~`, jokers (`*`, `?`), **pipes** (`|`), **redirections** (`>`, `>>`, `<`), `;`, `&&`, `||`, couleurs (`ls`, `grep`), messages d'erreur façon bash (`No such file or directory`, `command not found`).
- **Commandes** : `ls cd pwd cat head tail echo mkdir touch rm cp mv find wc sort uniq cut tr rev` ; analyse : `file strings xxd (-r -p) hexdump grep (-i -r -n -a -v -c -E -o…) base64 exiftool binwalk (-e)` ; archives : `unzip tar gunzip` ; données : `sqlite3 (.tables, .schema, select … where … limit) steghide extract zsteg zbarimg tshark (-r, -Y, -z follow,tcp,ascii,N)` ; réseau : `curl` (-i -I -b -H -d -X -o) vers `station.local:8080` et `registre.station.local:8090` ; station : `missions`, `mission ID`, `soumettre FLAG{…}`, `display` (affiche une image), `spectrogram` (affiche le spectrogramme), `bf` (Brainfuck), `reset`, `help`. `cyberchef` (en ligne de commande : `cyberchef [-f fichier] 'From Hex' 'XOR=2a' 'From Base64'`, `--list` pour les opérations ; sans argument il ouvre l'onglet Décodeur), `wireshark FICHIER` et `firefox` ouvrent l'onglet correspondant de la page.
- **Lien avec le jeu** : `soumettre FLAG{…}` valide un flag comme le formulaire des défis (score et cartes mis à jour). `mission 05` affiche l'énoncé, `mission 05 --indice` l'indice.
- **Réalisme** : mêmes options principales et mêmes formats de sortie que les vrais outils (ex. `binwalk` : colonnes DECIMAL/HEXADECIMAL/DESCRIPTION ; `unzip image_soute.jpg` affiche l'avertissement « extra bytes at beginning »). Réutilise les mêmes briques JS que la Boîte à outils (`detectType`, `exif`, `binwalkScan`, `sqliteRead`, `pcapParse`, `lsbScan`, `qrDecode`, `route`…).
- **Limites** : simulation. Pas de `python`, pas d'éditeur (`nano`/`vim`), pas de `sudo`, pas de création d'archives (`tar c`, `zip`), `sqlite3` sans mode interactif et avec un SQL limité (un `SELECT … FROM … [WHERE col op valeur] [LIMIT n]`), pas de sous-shell `$(…)`. **Les 20 défis se résolvent entièrement depuis le terminal** (05 avec `cyberchef 'From Hex' 'XOR=2a' 'From Base64'`, 11 avec `spectrogram`, 07 avec `file` puis `display`, B3 avec `curl`). L'entraînement avec les vrais outils reste nécessaire avant le jour J.

### 6.3 Tests automatisés (dossier `html/` du dépôt)
Python + **Playwright** pilotant Chrome en *headless* :
- `test_page.py` : résout les 20 défis **avec les outils de la page** (tout doit passer),
- `test_ui.py` : parcourt l'interface (équipe, bon/mauvais flag, navigateur, cookies, SQLi, binwalk, SQLite, audio, steghide, persistance après rechargement),
- `test_qr.py` : 36 QR (niveaux L/M/Q/H, tailles, UTF-8, image du défi, dégâts croissants),
- `test_term.py` : **résout les 20 défis avec des commandes du terminal** (pipes, tar, binwalk, sqlite3, curl, zbarimg, cyberchef, spectrogram…),
- `test_term_ui.py` : 28 vérifications de l'interface du terminal (complétion, historique, soumission de flag, images, redirections, erreurs…),
- `test_dl.py` : téléchargements avec un faux `claude.use("downloads")`,
- `test_sandbox.py` : la page dans une iframe **sans `allow-forms`**, comme le viewer.

---

## 7. Comment interagir avec tout ça

### Côté joueur (entraînement)
1. Ouvrir `sos-station-orbitale.html` dans un navigateur (ou le lien de l'artifact).
2. Saisir un nom d'équipe → **Embarquer**.
3. Ouvrir un défi, lire l'énoncé, **ouvrir la pièce jointe dans la boîte à outils** (ou la télécharger et utiliser les vrais outils), trouver le flag, le **soumettre**.
4. Les défis web se jouent dans l'onglet **Navigateur**. Suivre le score dans **Scoreboard**.

### Côté organisateur (le vrai CTF)
Voir §9 (déploiement pas à pas). Les joueurs utilisent CTFd + les cibles Docker ; la plateforme HTML sert de **bac d'entraînement** et de **démo**.

### Côté IA (demande type)
- « Ajoute un défi *Forensics Easy* : un PNG avec un chunk `tEXt` contenant le flag » → modifier `build_all.py` (fonction `build_NN`), `challenges.json`, `verify.py`, `build_data.py` (SOL, fichier), éventuellement un outil dans `template.html`, puis relancer les tests.
- « Change les flags » → `challenges.json` + `build_all.py` + `verify.py` + `build_data.py`, puis régénérer.
- « Change le thème / les couleurs » → bloc `<style>` de `template.html` (variables `:root`), puis `python3 build_html.py`.

---

## 8. Ce qu'il faut à une IA pour construire tout ça

**Capacités indispensables**
- **Exécuter du code** (Python 3.12+) dans un bac à sable avec accès fichiers, pour fabriquer de vrais fichiers binaires et les **vérifier**.
- Paquets Python : `Pillow`, `numpy`, `scipy`, `opencv-python`, `flask` (pour tester la cible), `playwright` + un Chrome/Chromium (pour tester la page).
- Lire/écrire de gros fichiers (le `.html` fait ~1,8 Mo) : passer par des **scripts** (`build_data.py` → `build_html.py`) et ne **jamais** recopier le contenu à la main.
- (Optionnel) publier la page comme *artifact* Claude, avec la capacité `downloads` déclarée **avant** de publier le code qui l'utilise.

**Savoir-faire à donner dans le prompt**
- Les formats de fichiers à manipuler à la main : marqueurs JPEG (SOI `FFD8`, COM `FFFE`, APP1 EXIF, EOI `FFD9`), PNG, ZIP (en-têtes locaux + répertoire central + CRC32), TAR ustar,
  SQLite (en-tête 100 octets, pages b-tree), pcap (en-tête global + paquets Ethernet/IP/TCP avec checksums), WAV, QR (niveaux de correction).
- Le principe « **la solution est rejouée par un script** » : chaque défi a un solveur qui retrouve le flag ; si le solveur échoue, le défi est faux.
- Le principe « **ne rien affirmer sans l'avoir testé** » : annoncer clairement ce qui n'a pas pu être testé (vrais outils, vrai CTFd).

**Prompt de départ prêt à copier**
```
Tu es concepteur de challenges CTF pour grands débutants. Thème fictif : « SOS Station Orbitale ».
Crée ~15–20 défis Very Easy / Easy (3 sanity checks d'abord) : forensics (dump + fichier isolé), réseau (pcap), crypto/encodage,
stéganographie, OSINT/recoupement, web (view-source, robots.txt, cookies, IDOR, SQLi basique), divers (QR, brainfuck).
Pour chaque défi : nom, catégorie, difficulté, énoncé thématique + 1 indice, recette exacte de fabrication, pièces jointes, flag, solution pas à pas.
Flags : FLAG{texte_ici} ou « à compléter » (minuscules, _ entre les mots).
Fabrique réellement les fichiers (Python), vérifie chaque solution par un script, produis : challenges.json, un import CTFd par l'API REST,
une cible Flask en Docker (réseau isolé), un guide complet, puis une plateforme HTML autonome (un seul fichier) avec navigateur simulé et boîte à outils.
Tout est fictif et local. Dis explicitement ce que tu n'as pas pu tester.
```

---

## 9. Ce qu'il faut pour que Firas puisse le faire aussi

### Prérequis
- Une machine **Linux/macOS/WSL** avec **Docker + Docker Compose**, **Python 3.10+**, **git**.
- Un **réseau isolé** pour la salle (le serveur a une IP LAN, ex. `192.168.50.10`).
- Pour les vérifications : `exiftool`, `binwalk`, `zsteg` (Ruby), `steghide`, `sqlite3`, `zbar-tools`, **Wireshark**, un navigateur, **CyberChef** (en ligne ou hors ligne).
- Pour régénérer/tester : `pip install pillow numpy scipy opencv-python flask playwright && playwright install chromium`.

### Déploiement pas à pas (réseau isolé de la salle)
```bash
unzip sos-station-ctf.zip && cd sos-station-ctf

# 1) CTFd (scoreboard, équipes, soumission)
git clone https://github.com/CTFd/CTFd.git && cd CTFd && docker compose up -d        # http://<ip>:8000
#    terminer l'assistant d'installation, mode « Teams », puis Admin > Settings > Access Tokens > Generate
cd ..

# 2) Cibles web + registre
cd infra && BIND_IP=192.168.50.10 docker compose up -d --build
#    cible web : http://192.168.50.10:8080     registre : http://192.168.50.10:8090
cd ..

# 3) Défi 10 (steghide) — sur une machine qui a steghide
sudo apt install steghide && ./organisateur/make_coffre_steghide.sh

# 4) Vérifier, puis importer (d'abord à blanc)
python3 verify.py
python3 import_ctfd.py --dry-run
python3 import_ctfd.py --url http://192.168.50.10:8000 --token ctfd_xxxxx \
    --web-url http://192.168.50.10:8080 --registre-url http://192.168.50.10:8090 --only 01,02 --hidden
python3 import_ctfd.py --url … --token … --web-url … --registre-url … --hidden     # le lot complet
```
`--hidden` crée les défis cachés : tu les révèles au lancement. Relancer l'import ignore les défis déjà présents (même nom).

### Régénérer la plateforme HTML
```bash
cd html
python3 build_data.py     # lit ../ (le pack) → data.json
python3 build_html.py     # template.html + term.js + data.json → sos-station-orbitale.html
python3 test_page.py && python3 test_ui.py && python3 test_qr.py && python3 test_dl.py && python3 test_sandbox.py && python3 test_term.py && python3 test_term_ui.py
```
Dans le dépôt, les chemins sont relatifs (la régénération redonne un `.html` **identique** à celui fourni). Les tests lancent Chrome via `executable_path='/usr/bin/google-chrome'` : adapte ce chemin (ou retire l'argument pour utiliser le Chromium de Playwright). `build_html.py` doit être lancé depuis le dossier `html/`.

### Modifier ou ajouter un défi — checklist
1. `challenges.json` : id, nom, catégorie, difficulté, points, énoncé, indice, flag, fichiers.
2. `build_all.py` : fonction qui fabrique la pièce jointe dans `attachments/<id>-<slug>/`.
3. `verify.py` : solveur Python qui retrouve le flag.
4. `GUIDE_COMPLET.md` : énoncé, recette, solution pas à pas.
5. `html/build_data.py` : solution (`SOL`), fichier, éventuelles `parts`/`tar` ; `html/template.html` si un nouvel outil est nécessaire.
6. Relancer `verify.py`, `build_data.py`, `build_html.py` et les tests.

---

## 10. Limites connues — à faire avant le jour J

| Limite | Pourquoi | Quoi faire |
|---|---|---|
| **Défi 10 sans vrai fichier steghide** | `steghide` absent de l'environnement de génération | Lancer `organisateur/make_coffre_steghide.sh` (mot de passe `orbite`) et téléverser `coffre.jpg` |
| **Vrais outils non testés** (`exiftool`, `binwalk`, `zsteg`, `zbarimg`, Wireshark) | absents de l'environnement | Les passer une fois sur chaque pièce jointe avant la séance |
| **Import CTFd non testé sur un vrai CTFd** | testé contre un faux serveur qui imite l'API | `--dry-run`, puis `--only 01,02`, puis le lot complet |
| **Pièces jointes de la page ≠ octet pour octet celles du zip** | reconstruites en JS (zip/tar) | Équivalentes (mêmes flags/solutions) ; pour le vrai CTF, distribuer les fichiers du **zip** |
| **Outils de la page et terminal simplifiés** | ce sont des simulations | S'entraîner ensuite avec les vrais outils |
| **Flags non cachés de façon sûre dans la page** | simple masquage, pas de chiffrement | Ne pas utiliser la page pour un CTF noté ; pour le vrai CTF, CTFd valide côté serveur |
| **Lecteur QR intégré limité** | QR nets/droits, versions 1–10 ; échoue vers ≥ 10 % de surface effacée d'un coup | Téléphone ou `zbarimg` pour les photos de QR |
| **Défi 17 = archive, pas image disque** | une image `.img` avec fichier effacé demande `mke2fs`/`debugfs`/photorec | Choix assumé pour des débutants |
| **Polices Google** | chargées en ligne | Hors ligne : polices système (rendu un peu moins soigné) |
| **Cible web volontairement vulnérable** | SQLi/IDOR pour l'entraînement | **Ne jamais l'exposer** hors du réseau isolé (`BIND_IP`) |

## 11. Recette finale (avant de lancer le CTF)
- [ ] `python3 verify.py` : 17 OK, 2 à voir, 1 SKIP (10)
- [ ] `coffre.jpg` fabriqué et vérifié avec `steghide extract -p orbite`
- [ ] Chaque pièce jointe ouverte avec le vrai outil prévu
- [ ] `docker compose up` : `:8080` et `:8090` répondent depuis un poste joueur
- [ ] Import CTFd en `--dry-run`, puis 2 défis, puis tout
- [ ] Un compte de test résout 01 → 03 sur CTFd (la soumission marche)
- [ ] Défis cachés révélés au lancement ; règles affichées (tout est fictif, on n'attaque que les cibles du CTF)
- [ ] Le dossier organisateur (flags, solutions) n'est **pas** accessible aux joueurs
