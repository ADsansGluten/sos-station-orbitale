#!/bin/sh
# Fabrique coffre.jpg (défi 10). Nécessite steghide : sudo apt install steghide
set -e
cd "$(dirname "$0")"
steghide embed -cf coffre_cover.jpg -ef contenu.txt -p orbite -sf coffre.jpg -f
mkdir -p ../attachments/10-coffre-verrouille
cp coffre.jpg ../attachments/10-coffre-verrouille/coffre.jpg
# Vérification :
steghide extract -sf coffre.jpg -p orbite -xf /tmp/coffre_check.txt -f && cat /tmp/coffre_check.txt
rm -f coffre.jpg
