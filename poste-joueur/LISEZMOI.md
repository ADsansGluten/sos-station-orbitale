# Poste de travail SOS Station Orbitale (vrai Linux)

Un vrai Ubuntu 24.04 avec les vrais outils de CTF, les pièces jointes des défis dans `~/missions`, et les cibles web (défis 15, 16, B3) et le registre (défi 14) déjà branchés. Tout reste sur ta machine.

**Outils installés :** `file`, `strings`, `xxd`, `hexdump`, `exiftool`, `binwalk`, `steghide`, `zsteg`, `sqlite3`, `tshark`/`tcpdump`, `curl`, `nc`, `zbarimg`, `sox`, `pdftotext`, `unzip`/`7z`, `python3`, `nano`/`vim`, et `bf` (interpréteur Brainfuck).
Commandes maison : `mission` (liste/énoncés/indices) et `soumettre FLAG{...}` (vérifie un flag sans le révéler).

## Lancer
Il faut **Docker** (Docker Desktop sur Windows/Mac, `docker` + `docker compose` sur Linux).

- Linux / Mac / WSL : `./lancer.sh`
- Windows (PowerShell) : `.\lancer.ps1`

La première fois, la construction prend quelques minutes (téléchargement d'Ubuntu et des outils). Ensuite tu arrives directement dans un terminal sur `~/missions`.
Arrêter : `exit`, puis `./arreter.sh`.

## Utilisation
```
mission              # liste des défis
mission 01           # énoncé
mission 01 --indice  # indice
cd 01-balise-de-detresse && ls
soumettre 'FLAG{...}'
```
- Pour récupérer un fichier (ex. un spectrogramme PNG fait avec `sox echo.wav -n spectrogram -o ~/sortie/spec.png`), mets-le dans `~/sortie` : il apparaît dans le dossier `sortie/` à côté de ce fichier, sur ton PC.
- Navigateur : `http://localhost:8080` (cible web) et `http://localhost:8090` (registre). Depuis le terminal : `curl http://station.local:8080/`.
- Réinitialiser les fichiers : `./arreter.sh` puis `docker compose build --no-cache` (ou supprime le conteneur).

## Mode salle : un poste hébergé, les élèves s'y connectent en SSH
Pour que **tous les élèves aient un vrai Linux sans rien installer** : héberge le poste sur le serveur de la salle (réseau isolé).

```
./lancer-salle.sh        # construit, démarre, affiche : commande ssh + mot de passe
```
- Un compte par équipe : `equipe01`, `equipe02`… (30 par défaut, `SOS_EQUIPES=50 ./lancer-salle.sh` pour changer), même mot de passe, sans droits root. Chaque équipe a ses propres fichiers dans `~/missions`.
- Les élèves se connectent avec `ssh equipe07@<ip-du-serveur> -p 2222` (la page web, onglet Terminal, génère la commande). Sous Windows : PowerShell ou WSL.
- Les cibles web (défis 15, 16, B3) et le registre (défi 14) tournent dans leurs propres conteneurs : les élèves n'ont pas accès à leur code ni à Docker, donc ne peuvent pas lire leurs flags.
- Arrêter : `docker compose -f docker-compose.salle.yml down`.
- ⚠️ Non testé ici (pas de réseau/Docker démarré). Ne l'expose pas sur Internet : réseau de la salle uniquement, et change le mot de passe à chaque séance.

## Ce qui est testé / pas testé
- Le fichier `docker-compose.yml` a été validé (syntaxe), les commandes `mission`, `soumettre` et `bf` ont été testées en dehors de Docker.
- ⚠️ **L'image n'a pas été construite ici** (pas de réseau dans l'environnement de génération). Si un paquet pose problème au build, copie le message d'erreur : le plus probable est un nom de paquet à ajuster dans le `Dockerfile`.
- Le vrai `coffre.jpg` (défi 10) est fabriqué pendant le build avec steghide (mot de passe `orbite`) ; le contenu secret n'est pas gardé dans l'image finale.
- Les cibles web contiennent leurs flags dans leur propre conteneur (`cible-web`) : un joueur curieux pourrait les lire avec `docker exec`. Pour l'entraînement c'est sans importance ; pour un vrai CTF, héberge-les sur un serveur à part (`infra/`).
