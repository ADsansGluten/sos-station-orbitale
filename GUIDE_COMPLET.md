# SOS Station Orbitale — Lot CTF débutant (v1)

Pack d'entraînement **Very Easy / Easy** pour 1re année partant de zéro.
Objectif : installer les réflexes de base et la maîtrise de la trousse d'outils avant le CTF inter-campus.

> ⚠️ **Cadre** : tout est **fictif et local**. Les cibles « web » sont des bacs à sable *volontairement* vulnérables, à exécuter **uniquement sur le réseau isolé du CTF**. On n'attaque jamais de vrais sites ni de vraies personnes. L'OSINT porte sur un registre **inventé** hébergé par toi.

---

## 1. Comment utiliser ce pack

> **Pack automatisé** : les recettes ci-dessous sont les équivalents « à la main ». Le dossier `sos-station-ctf/` contient déjà tout fabriqué :
> `build_all.py` (régénère les pièces jointes), `verify.py` (rejoue chaque solution), `challenges.json` + `import_ctfd.py` (import CTFd par API),
> `infra/` (cible web + registre en Docker). Voir `LISEZMOI.md`.

- Chaque challenge est **autonome** : énoncé « habillé station », 1 indice, recette de fabrication (commandes exactes), pièces jointes, flag, solution pas à pas.
- Ordre pensé **du plus simple au plus dur** : 3 *sanity checks* d'abord, puis montée douce.
- Plusieurs défis **chaînent les outils** (ex. `binwalk` → `sqlite3` → CyberChef) pour que les étudiants apprennent à enchaîner.
- Tu fabriques les pièces jointes sur **ta** machine (Kali / Ubuntu conseillé), tu les téléverses dans CTFd.

**Outils à préinstaller sur les postes joueurs** : `file`, `strings`, `binwalk`, `exiftool`, `sqlite3`, `steghide`, `zsteg` (gem Ruby), Wireshark, un lecteur audio avec spectrogramme (Audacity ou Sonic Visualiser), un navigateur avec DevTools, et l'accès à **CyberChef** (en ligne ou la version *offline* `cyberchef.htm`).

---

## 2. Règles (à afficher dans CTFd)

1. On n'attaque **que** les cibles fournies par le CTF (adresses IP/URL de la salle). Jamais Internet, jamais un autre poste, jamais un vrai service.
2. Pas de déni de service / brute-force massif sur les cibles web : le but est de **comprendre**, pas de casser.
3. Entraide autorisée dans l'équipe ; pas de partage de flags entre équipes.
4. Chaque flag se soumet **tel quel** dans CTFd.

---

## 3. Format des flags

- **Statique** : `FLAG{texte_ici}` → recopié tel quel, **accolades comprises**.
- **« À compléter »** : l'information trouvée, en **minuscules**, mots séparés par `_` (ex. `module_de_secours`). Dans CTFd tu règles le flag attendu sur cette chaîne exacte.

Astuce CTFd : pour les flags « à compléter », active la **casse insensible** (case-insensitive) sur le challenge pour éviter les faux négatifs.

---

## 4. Infrastructure

### 4.1 Scoreboard — CTFd (Docker)

```bash
# Sur le serveur de la salle (réseau isolé)
git clone https://github.com/CTFd/CTFd.git
cd CTFd
docker compose up -d
# CTFd écoute sur http://<ip-serveur>:8000
```

Dans l'admin CTFd :
- **Mode équipes** : Config → Mode → `Teams`.
- Crée les challenges, règle le **flag** et joins les **pièces jointes** (Files).
- Donne des **points** croissants (ex. sanity 25, easy 50–100).

### 4.2 Fichiers à télécharger

Toutes les pièces jointes (images, `.db`, `.pcap`, `.csv`, `.wav`) se téléversent directement sur chaque challenge CTFd (section *Files*). Rien d'autre à héberger pour ces défis.

### 4.3 Cible web (bac à sable volontairement vulnérable)

Un petit service Flask qui porte **plusieurs** défis web de la station. À lancer en conteneur, **exposé seulement sur le LAN isolé**.

`cible-web/cible_web.py` :

```python
# cible_web.py — CIBLE D'ENTRAINEMENT VOLONTAIREMENT VULNERABLE
# À exécuter UNIQUEMENT sur le réseau isolé du CTF. Ne jamais exposer sur Internet.
from flask import Flask, request, make_response
import sqlite3

app = Flask(__name__)

FLAG_PANEL = "FLAG{cookie_technicien}"
FLAG_SQLI  = "FLAG{console_ouverte}"
FLAG_IDOR  = "FLAG{archive_voisine}"

@app.route("/")
def home():
    # Indice caché dans le source de la page
    return """<!-- Maintenance : accès technicien réservé. Voir /robots.txt -->
    <h1>Panneau de maintenance — Station</h1><p>Systèmes nominaux.</p>"""

@app.route("/robots.txt")
def robots():
    return "User-agent: *\nDisallow: /console-secours\n", 200, {"Content-Type": "text/plain"}

@app.route("/console-secours")
def console():
    if request.cookies.get("acces") == "technicien":
        return f"<h1>Console de secours</h1><p>{FLAG_PANEL}</p>"
    return make_response("<h1>403</h1><p>Badge requis : cookie 'acces'.</p>", 403)

@app.route("/amarrage", methods=["GET", "POST"])
def amarrage():
    if request.method == "GET":
        return """<h1>Console d'amarrage</h1>
        <form method=post>
          <input name=user placeholder=identifiant>
          <input name=pwd placeholder=code type=password>
          <button>Connexion</button>
        </form>"""
    user = request.form.get("user", "")
    pwd  = request.form.get("pwd", "")
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE techniciens(user TEXT, pwd TEXT)")
    db.execute("INSERT INTO techniciens VALUES('cmdt', 'x7#rare!code')")
    # Requête VOLONTAIREMENT vulnérable (concaténation) — démonstration pédagogique.
    # Version sûre (à montrer en correction) :
    #   db.execute("SELECT user FROM techniciens WHERE user=? AND pwd=?", (user, pwd))
    q = "SELECT user FROM techniciens WHERE user='%s' AND pwd='%s'" % (user, pwd)
    try:
        row = db.execute(q).fetchone()
    except Exception as e:
        return f"Erreur SQL : {e}"
    if row:
        return f"<h1>Amarrage autorisé</h1><p>{FLAG_SQLI}</p>"
    return "<p>Identifiants invalides.</p>"

ARCHIVES = {1: "Rapport de routine", 2: "Rapport de routine", 7: FLAG_IDOR}

@app.route("/archives")
def archives():
    try:
        doc = int(request.args.get("doc", "1"))
    except ValueError:
        return "doc invalide"
    return f"<h1>Archive {doc}</h1><p>{ARCHIVES.get(doc, '(vide)')}</p>"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
```

`cible-web/Dockerfile` :

```dockerfile
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir flask
COPY cible_web.py .
CMD ["python", "cible_web.py"]
```

`docker-compose.yml` (serveur de salle) :

```yaml
services:
  cible-web:
    build: ./cible-web
    ports: ["8080:5000"]     # accessible sur http://<ip-serveur>:8080, LAN isolé uniquement
    networks: [ctfnet]
networks:
  ctfnet:
    driver: bridge
```

```bash
docker compose up -d --build
# Cible web : http://<ip-serveur>:8080
```

### 4.4 Registre fictif (OSINT) — page statique

Une page hébergée + un CSV, pour l'épreuve de recoupement. Sers-les avec un conteneur nginx ou un simple serveur Python sur le LAN.

```bash
mkdir registre && cd registre
# index.html : liste module_id ↔ nom de code (voir challenge « Registre orbital »)
# registre.csv : fourni en pièce jointe au challenge
python3 -m http.server 8090   # http://<ip-serveur>:8090
```

---

## 5. Les challenges

### 5.1 Sanity checks

---

**1. Balise de détresse** — Divers — Very Easy

- **Énoncé** : La balise de détresse de la station émet encore. Confirme que tu reçois bien les transmissions en relevant le **code de confirmation** affiché en clair dans le message d'accueil.
- **Indice** : Un flag se recopie **tel quel**, accolades comprises.
- **Fabrication** :
  ```bash
  echo "Transmission recue 5/5. Code de confirmation : FLAG{bienvenue_a_bord}" > message_accueil.txt
  ```
- **Pièce jointe** : `message_accueil.txt` (ou colle le texte directement dans la description CTFd)
- **Flag** : `FLAG{bienvenue_a_bord}`
- **Solution** : ouvrir le fichier, recopier le flag dans CTFd. Sert à vérifier que la soumission marche.

---

**2. Fréquence d'urgence** — Crypto / encodage — Very Easy

- **Énoncé** : Un canal radio répète une chaîne illisible. Elle n'est pas chiffrée, juste **encodée en Base64**.
- **Indice** : CyberChef → `From Base64`.
- **Fabrication** :
  ```bash
  echo -n 'FLAG{reception_5_sur_5}' | base64 > frequence.txt
  ```
- **Pièce jointe** : `frequence.txt`
- **Flag** : `FLAG{reception_5_sur_5}`
- **Solution** : `base64 -d frequence.txt` **ou** CyberChef `From Base64`.

---

**3. Carnet de bord** — Forensics (fichier isolé) — Very Easy

- **Énoncé** : Le carnet de bord numérique est corrompu, mais du **texte lisible** subsiste dans le fichier binaire.
- **Indice** : `strings` + `grep`.
- **Fabrication** :
  ```bash
  head -c 2000 /dev/urandom  > carnet.bin
  printf 'FLAG{journal_intact}' >> carnet.bin
  head -c 1500 /dev/urandom >> carnet.bin
  ```
- **Pièce jointe** : `carnet.bin`
- **Flag** : `FLAG{journal_intact}`
- **Solution** : `strings carnet.bin | grep -i flag`.

---

### 5.2 Easy

---

**4. Rotation d'antenne** — Crypto / encodage — Easy

- **Énoncé** : L'antenne a subi une rotation de **13 crans**. Le message redevient lisible une fois remis d'aplomb.
- **Indice** : César / **ROT13**.
- **Fabrication** :
  ```bash
  echo 'FLAG{antenne_realignee}' | tr 'A-Za-z' 'N-ZA-Mn-za-m' > antenne.txt
  # Contenu obtenu : SYNT{nagraar_ernyvtarr}
  ```
- **Pièce jointe** : `antenne.txt`
- **Flag** : `FLAG{antenne_realignee}`
- **Solution** : CyberChef `ROT13` (ou le même `tr`, ROT13 est son propre inverse).

---

**5. Transmission multi-couches** — Crypto / encodage — Easy

- **Énoncé** : Un signal a été empilé en **plusieurs couches** d'encodage. Décode-les une par une.
- **Indice** : Dans CyberChef, `XOR Brute Force` teste toutes les clés d'un octet ; `Magic` aide à deviner la couche suivante.
- **Fabrication** (couches : Base64 → XOR mono-octet → Hex) :
  ```bash
  S1=$(echo -n 'FLAG{trois_couches_pelees}' | base64)
  # XOR octet 0x2a via python, puis sortie en hexadécimal
  python3 - "$S1" > transmission.txt <<'PY'
  import sys
  s = sys.argv[1].encode()
  x = bytes(b ^ 0x2a for b in s)
  print(x.hex())
  PY
  ```
- **Pièce jointe** : `transmission.txt`
- **Flag** : `FLAG{trois_couches_pelees}`
- **Solution** : CyberChef `From Hex` → `XOR Brute Force` (clé `2a` ressort, le texte redevient du Base64) → `From Base64`.

---

**6. Métadonnées du cliché** — Forensics — Easy

- **Énoncé** : Une photo de la coque embarque une note cachée dans ses **métadonnées**.
- **Indice** : `exiftool` ; regarde les champs `Comment` / `UserComment` / `Artist`.
- **Fabrication** :
  ```bash
  # Pars d'une image JPEG quelconque et libre de droits (coque.jpg)
  exiftool -Comment='FLAG{exif_bavard}' coque.jpg
  ```
- **Pièce jointe** : `coque.jpg`
- **Flag** : `FLAG{exif_bavard}`
- **Solution** : `exiftool coque.jpg` → lire le champ `Comment`.

---

**7. Fichier déguisé** — Forensics — Easy

- **Énoncé** : Un fichier `schema.pdf` refuse de s'ouvrir. Son **extension ment**.
- **Indice** : `file` révèle le vrai type d'un fichier.
- **Fabrication** :
  ```bash
  convert -size 620x160 xc:black -fill white -pointsize 36 \
    -annotate +20+95 'FLAG{mauvaise_etiquette}' schema.png
  mv schema.png schema.pdf
  ```
- **Pièce jointe** : `schema.pdf` (en réalité un PNG)
- **Flag** : `FLAG{mauvaise_etiquette}`
- **Solution** : `file schema.pdf` → *PNG image data*. Renommer en `.png` (ou ouvrir avec un visualiseur d'images) → lire le flag affiché.

---

**8. Passager clandestin** — Forensics — Easy

- **Énoncé** : Ce cliché pèse bien plus lourd qu'une simple image. Quelque chose est **accroché après la fin** du fichier.
- **Indice** : Un passager clandestin se cache parfois **après l'EOF** d'une image.
- **Fabrication** :
  ```bash
  printf 'FLAG{accroche_a_la_fin}' > secret.txt
  zip cargo.zip secret.txt
  cat cargo.zip >> image_soute.jpg   # part d'un JPEG valide image_soute.jpg
  rm secret.txt cargo.zip
  ```
- **Pièce jointe** : `image_soute.jpg`
- **Flag** : `FLAG{accroche_a_la_fin}`
- **Solution** : `binwalk image_soute.jpg` (repère une archive Zip) → `binwalk -e image_soute.jpg` → lire `secret.txt`. Alternative : `unzip image_soute.jpg`.

---

**9. Image sous l'image** — Stéganographie — Easy

- **Énoncé** : Les capteurs ont superposé deux images. Un message dort dans les **bits de poids faible** (LSB).
- **Indice** : `zsteg`, stégano LSB sur PNG.
- **Fabrication** :
  ```bash
  convert -size 240x240 xc:gray base.png
  python3 - <<'PY'
  from PIL import Image
  msg = "FLAG{lsb_revele}"
  bits = ''.join(format(ord(c), '08b') for c in msg)
  img = Image.open("base.png").convert("RGB"); px = img.load()
  w, h = img.size; idx = 0
  for y in range(h):
      for x in range(w):
          r, g, b = px[x, y]; chans = [r, g, b]
          for ci in range(3):
              if idx < len(bits):
                  chans[ci] = (chans[ci] & ~1) | int(bits[idx]); idx += 1
          px[x, y] = tuple(chans)
  img.save("capteur.png")
  PY
  ```
- **Pièce jointe** : `capteur.png`
- **Flag** : `FLAG{lsb_revele}`
- **Solution** : `zsteg -a capteur.png | grep -i flag` (zsteg teste lui-même les combinaisons de canaux et d'ordre des bits).

---

**10. Coffre verrouillé** — Stéganographie — Easy

- **Énoncé** : Un coffre de données est scellé dans une image par un **mot de passe simple**, en lien avec la station.
- **Indice** : `steghide extract`. Le mot de passe est un mot évident du thème — essaie : `orbite`, `station`, `secours`…
- **Fabrication** :
  ```bash
  printf 'FLAG{mot_de_passe_devine}' > contenu.txt
  steghide embed -cf coffre.jpg -ef contenu.txt -p orbite
  rm contenu.txt
  ```
- **Pièce jointe** : `coffre.jpg`
- **Flag** : `FLAG{mot_de_passe_devine}`
- **Solution** : `steghide extract -sf coffre.jpg -p orbite` → lire `contenu.txt`.
- ⚠️ **Pièce jointe non pré-fabriquée** : `steghide` n'était pas installé là où le pack a été généré. Lance `organisateur/make_coffre_steghide.sh` sur ta machine (cover et contenu fournis), puis téléverse `coffre.jpg` dans CTFd.

---

**11. Écho dans le vide** — Stéganographie — Easy

- **Énoncé** : Un enregistrement capté dans le vide spatial contient un message **visible seulement dans son spectrogramme**.
- **Indice** : Ouvre le **spectrogramme** (Audacity : piste → *Spectrogram* ; ou Sonic Visualiser).
- **Fabrication** (dépendances : `numpy`, `scipy`, `pillow`) :
  ```bash
  python3 - <<'PY'
  import numpy as np
  from PIL import Image, ImageDraw
  from scipy.io import wavfile
  text = "FLAG{echo_spatial}"
  W, H = 900, 200
  img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
  d.text((15, 80), text, fill=255)
  arr = np.array(img)[::-1].astype(float) / 255.0   # grave en bas
  sr = 44100; spc = 441                              # échantillons par colonne
  freqs = np.linspace(1000, 8000, H)
  out = []
  for col in range(W):
      n = np.arange(col*spc, col*spc+spc)
      sig = np.zeros(spc)
      active = np.where(arr[:, col] > 0.3)[0]
      for row in active:
          sig += arr[row, col] * np.sin(2*np.pi*freqs[row]*n/sr)
      out.append(sig)
  audio = np.concatenate(out); audio /= np.max(np.abs(audio)) + 1e-9
  wavfile.write("echo.wav", sr, (audio*32767).astype(np.int16))
  PY
  ```
- **Pièce jointe** : `echo.wav`
- **Flag** : `FLAG{echo_spatial}` (lu à l'écran, recopié)
- **Solution** : ouvrir le spectrogramme, lire le texte, le soumettre.

---

**12. Transmissions interceptées** — Réseau — Easy

- **Énoncé** : Une capture des communications de la station a été interceptée. Le flag transite **en clair** dans le trafic.
- **Indice** : Wireshark → clic droit sur un paquet → *Follow* → *TCP Stream* ; ou filtre `http`.
- **Fabrication** (dépendance : `scapy`) :
  ```bash
  python3 - <<'PY'
  from scapy.all import Ether, IP, TCP, Raw, wrpcap
  flag = "FLAG{paquets_captures}"
  req  = "GET /message HTTP/1.1\r\nHost: station.local\r\n\r\n"
  resp = "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n\r\n" + flag + "\r\n"
  pkts = [
    Ether()/IP(src="10.0.0.5", dst="10.0.0.9")/TCP(sport=49832, dport=80, flags="PA", seq=1)/Raw(load=req),
    Ether()/IP(src="10.0.0.9", dst="10.0.0.5")/TCP(sport=80, dport=49832, flags="PA", seq=1)/Raw(load=resp),
  ]
  wrpcap("transmissions.pcap", pkts)
  PY
  ```
- **Pièce jointe** : `transmissions.pcap`
- **Flag** : `FLAG{paquets_captures}`
- **Solution** : Wireshark → *Follow TCP Stream* ; raccourci : `strings transmissions.pcap | grep FLAG`.

---

**13. Boîte noire du module** — Forensics (chaînage) — Easy

- **Énoncé** : La boîte noire du module de secours **empile plusieurs couches** de données. Déterre-les l'une après l'autre.
- **Indice** : commence par les métadonnées, puis vois ce qui est **accroché** au fichier.
- **Fabrication** :
  ```bash
  cp coque.jpg boite_noire.jpg
  exiftool -Comment='indice: la suite est accrochee au fichier' boite_noire.jpg
  FLAGB64=$(echo -n 'FLAG{boite_noire_decodee}' | base64)
  sqlite3 journal.db "CREATE TABLE logs(id INTEGER, contenu TEXT); INSERT INTO logs VALUES(1,'$FLAGB64');"
  zip cache.zip journal.db
  cat cache.zip >> boite_noire.jpg
  rm cache.zip journal.db
  ```
- **Pièce jointe** : `boite_noire.jpg`
- **Flag** : `FLAG{boite_noire_decodee}`
- **Solution** :
  1. `exiftool boite_noire.jpg` → l'indice oriente vers la fin du fichier.
  2. `binwalk -e boite_noire.jpg` → extrait `journal.db`.
  3. `sqlite3 journal.db "select contenu from logs;"` → une chaîne Base64.
  4. CyberChef `From Base64` → flag.

---

**14. Registre orbital** — OSINT / Recoupement — Easy

- **Énoncé** : Le registre public (fictif) de la station recense les modules et leur **nom de code**. Un journal d'affectation indique leur **statut**. En recoupant les deux, retrouve le **nom de code du module de secours**. Réponse en minuscules, mots séparés par `_`.
- **Indice** : repère dans `registre.csv` le module dont le statut est `secours`, puis lis son nom de code sur la **page du registre** hébergée.
- **Fabrication** :
  - Page `index.html` hébergée (correspondance module ↔ nom de code) :
    ```html
    <h1>Registre orbital — Station (archive publique)</h1>
    <table border=1>
      <tr><th>Module</th><th>Nom de code</th></tr>
      <tr><td>M-03</td><td>Helios Prime</td></tr>
      <tr><td>M-05</td><td>Vega Nord</td></tr>
      <tr><td>M-07</td><td>Balise Aurore</td></tr>
      <tr><td>M-11</td><td>Kepler Sud</td></tr>
    </table>
    ```
  - `registre.csv` (journal d'affectation — pièce jointe) :
    ```csv
    module_id,responsable,statut
    M-03,A. Okonkwo,actif
    M-05,L. Petrov,maintenance
    M-07,R. Haddad,secours
    M-11,S. Moreau,actif
    ```
- **Pièces jointes** : `registre.csv` + l'URL de la page hébergée (§4.4)
- **Flag** (à compléter) : `balise_aurore`
- **Solution** : dans le CSV, `M-07` a le statut `secours` → sur la page, `M-07` = « Balise Aurore » → soumettre `balise_aurore`.

---

### 5.3 Web (cible §4.3)

---

**15. Panneau de maintenance** — Web — Easy

- **Énoncé** : Le panneau de maintenance de la station semble vide… mais le technicien de bord y avait une **console de secours**. Retrouve-la et prouve que tu as le badge.
- **Indice** : regarde le **code source** de la page (clic droit → *Afficher la source*, ou DevTools F12), puis `/robots.txt`, puis l'onglet **Application → Cookies**.
- **Chemin** (un concept après l'autre, enchaînés) :
  1. Source de `/` → commentaire HTML qui renvoie à `/robots.txt`.
  2. `/robots.txt` → `Disallow: /console-secours`.
  3. `/console-secours` exige un cookie `acces=technicien` → le poser dans DevTools et recharger.
- **Pièce jointe** : aucune — URL de la cible `http://<ip-serveur>:8080/`
- **Flag** : `FLAG{cookie_technicien}`
- **Solution** : afficher la source → aller sur `/robots.txt` → ouvrir `/console-secours` (403) → DevTools *Application → Cookies* : ajouter `acces` = `technicien` → recharger → flag.

---

**16. Console d'amarrage** — Web — Easy

- **Énoncé** : La console d'amarrage demande un identifiant technicien. Le formulaire a été codé **à la va-vite**… il ne vérifie pas correctement ce qu'on lui envoie.
- **Indice** : injection SQL **basique** sur le champ identifiant ; la saisie `' OR '1'='1' -- ` referme la condition.
- **Pièce jointe** : aucune — URL `http://<ip-serveur>:8080/amarrage`
- **Flag** : `FLAG{console_ouverte}`
- **Solution** : dans le champ `user`, saisir `' OR '1'='1' -- ` (mot de passe quelconque) → la requête concaténée devient toujours vraie → amarrage autorisé → flag.
- **Correction à montrer en débrief** : requête **paramétrée** `... WHERE user=? AND pwd=?` → l'injection ne fonctionne plus. (C'est le point pédagogique : *pourquoi* c'était vulnérable et *comment* on corrige.)

> **Bonus IDOR** : voir le défi **B3** plus bas (même cible, sans injection).

---

**17. Ordinateur de bord** — Forensics (dump) — Easy

- **Énoncé** : Voici un **dump** du système de fichiers de l'ordinateur de bord. Quelque part, le journal de bord a été sauvegardé. À toi de fouiller l'arborescence.
- **Indice** : Les logs racontent ce que le système a fait : cherche ce qui a été copié, puis vérifie le vrai type du fichier obtenu.
- **Fabrication** : `python3 build_all.py` (fonction `build_17`) construit l'arborescence `ordinateur_de_bord/` (home, var/log, opt/station…) et l'archive en `.tar.gz`. Le fichier `opt/station/archives/sauvegarde_2041.pdf` est en réalité une base SQLite ; son journal contient le flag **encodé en hexadécimal**.
- **Pièce jointe** : `ordinateur_de_bord.tar.gz`
- **Flag** : `FLAG{dump_explore}`
- **Solution** :
  1. `tar xzf ordinateur_de_bord.tar.gz` puis parcourir l'arborescence (`ls -R`, `find`).
  2. `grep -ri backup var/log/` → la ligne `backup: copie du journal de bord -> /opt/station/archives/sauvegarde_2041.pdf`.
  3. `file opt/station/archives/*` → `sauvegarde_2041.pdf` est une **SQLite 3 database** (extension trafiquée).
  4. `sqlite3 opt/station/archives/sauvegarde_2041.pdf "select * from journal;"` → une entrée est une longue chaîne hexadécimale.
  5. CyberChef `From Hex` → flag.
- *Limite assumée* : un dump en archive (arborescence) plutôt qu'une image disque brute : pas de fichier « supprimé à récupérer ». Une image `.img` avec fichier effacé demande `mke2fs`/`debugfs` et des outils de récupération (photorec…) hors de la trousse de départ.

---

### 5.4 Bonus — Divers

---

**B1. Code-barres de la soute** — Divers — Easy

- **Énoncé** : Un QR code collé sur une caisse de la soute est **abîmé** mais encore lisible.
- **Indice** : un lecteur QR tolère souvent les dégâts ; essaie `zbarimg`, ou reconstitue les coins (*finder patterns*).
- **Fabrication** (dépendance : `qrencode`) :
  ```bash
  qrencode -o soute.png -s 8 'FLAG{soute_scannee}'
  # Abîme légèrement un coin NON essentiel (évite les 3 grands carrés de repère)
  convert soute.png -fill white -draw "rectangle 180,20 210,50" soute.png
  ```
- **Pièce jointe** : `soute.png`
- **Flag** : `FLAG{soute_scannee}`
- **Solution** : `zbarimg soute.png` (ou un lecteur QR sur téléphone) → flag.

---

**B2. Langage machine** — Divers — Easy

- **Énoncé** : Un terminal de la station ne répond plus qu'en **langage machine ésotérique**. Exécute-le pour lire le message.
- **Indice** : ce sont des `+ - < > . [ ]` → **Brainfuck** ; utilise un interpréteur en ligne (ou CyberChef).
- **Fabrication** (génère le programme Brainfuck qui imprime le flag) :
  ```bash
  python3 - <<'PY'
  s = "FLAG{terminal_esoterique}"
  out, prev = [], 0
  for ch in s:
      c = ord(ch); d = c - prev
      out.append(('+' if d >= 0 else '-') * abs(d) + '.')
      prev = c
  open("terminal.bf", "w").write(''.join(out))
  PY
  ```
- **Pièce jointe** : `terminal.bf`
- **Flag** : `FLAG{terminal_esoterique}`
- **Solution** : coller le contenu dans un interpréteur Brainfuck (CyberChef `Brainfuck` / interpréteur en ligne) → flag.

---

**B3. Archive voisine** — Web (IDOR) — Easy

- **Énoncé** : Les archives de la station sont consultables sur `/archives?doc=1`. Tu n'as accès qu'à l'archive n°1… mais est-ce vraiment la seule ?
- **Indice** : Le numéro de document est dans l'URL. Que se passe-t-il si tu le modifies ?
- **Pièce jointe** : aucune — cible `http://<ip-serveur>:8080/archives?doc=1`
- **Flag** : `FLAG{archive_voisine}`
- **Solution** : remplacer `doc=1` par d'autres valeurs : `doc=7` révèle le flag. Point pédagogique : un paramètre non contrôlé côté serveur expose les données « voisines » (IDOR).

---

## 6. Table récapitulative des flags

| # | Nom | Catégorie | Difficulté | Flag |
|---|-----|-----------|-----------|------|
| 1 | Balise de détresse | Divers | Very Easy | `FLAG{bienvenue_a_bord}` |
| 2 | Fréquence d'urgence | Crypto | Very Easy | `FLAG{reception_5_sur_5}` |
| 3 | Carnet de bord | Forensics | Very Easy | `FLAG{journal_intact}` |
| 4 | Rotation d'antenne | Crypto | Easy | `FLAG{antenne_realignee}` |
| 5 | Transmission multi-couches | Crypto | Easy | `FLAG{trois_couches_pelees}` |
| 6 | Métadonnées du cliché | Forensics | Easy | `FLAG{exif_bavard}` |
| 7 | Fichier déguisé | Forensics | Easy | `FLAG{mauvaise_etiquette}` |
| 8 | Passager clandestin | Forensics | Easy | `FLAG{accroche_a_la_fin}` |
| 9 | Image sous l'image | Stégano | Easy | `FLAG{lsb_revele}` |
| 10 | Coffre verrouillé | Stégano | Easy | `FLAG{mot_de_passe_devine}` |
| 11 | Écho dans le vide | Stégano | Easy | `FLAG{echo_spatial}` |
| 12 | Transmissions interceptées | Réseau | Easy | `FLAG{paquets_captures}` |
| 13 | Boîte noire du module | Forensics | Easy | `FLAG{boite_noire_decodee}` |
| 14 | Registre orbital | OSINT | Easy | `balise_aurore` |
| 15 | Panneau de maintenance | Web | Easy | `FLAG{cookie_technicien}` |
| 16 | Console d'amarrage | Web | Easy | `FLAG{console_ouverte}` |
| 17 | Ordinateur de bord | Forensics | Easy | `FLAG{dump_explore}` |
| B1 | Code-barres de la soute | Divers | Easy | `FLAG{soute_scannee}` |
| B2 | Langage machine | Divers | Easy | `FLAG{terminal_esoterique}` |
| B3 | Archive voisine | Web | Easy | `FLAG{archive_voisine}` |

---

## 7. Annexe — Rappel des outils

| Outil | À quoi ça sert | Exemple |
|-------|----------------|---------|
| `file` | Identifier le vrai type d'un fichier | `file suspect.bin` |
| `strings` | Extraire le texte lisible d'un binaire | `strings f.bin \| grep -i flag` |
| `binwalk` | Détecter / extraire des données enfouies | `binwalk -e image.jpg` |
| `exiftool` | Lire / écrire les métadonnées (EXIF) | `exiftool photo.jpg` |
| `sqlite3` | Ouvrir et requêter une base SQLite | `sqlite3 data.db "select * from logs;"` |
| CyberChef | Décoder base64/hex/ROT/XOR (multi-couches) | interface web / offline |
| `steghide` | Cacher / extraire des données dans une image | `steghide extract -sf img.jpg` |
| `zsteg` | Détecter la stégano LSB (PNG/BMP) | `zsteg -a image.png` |
| Wireshark | Analyser une capture `.pcap` | *Follow TCP Stream* / filtre `http` |
| `zbarimg` | Lire un QR / code-barres | `zbarimg soute.png` |
| DevTools (F12) | Inspecter une page (source, cookies) | onglets *Network* / *Application* |

> Toutes les cibles, personnages et données de ce pack sont **fictifs et locaux**.
```
