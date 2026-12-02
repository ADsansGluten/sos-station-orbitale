#!/bin/sh
# Héberge le poste Linux pour toute la salle (SSH). À lancer sur le serveur de la salle, réseau isolé.
cd "$(dirname "$0")" || exit 1
export SOS_MOTDEPASSE="${SOS_MOTDEPASSE:-$(head -c 12 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 10)}"
export SSH_PORT="${SSH_PORT:-2222}"
docker compose -f docker-compose.salle.yml up -d --build || { echo "Échec du démarrage."; exit 1; }
IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo
echo "=== À donner aux élèves ==="
echo "Commande : ssh equipe01@${IP:-<ip-du-serveur>} -p $SSH_PORT   (equipe01, equipe02, ... une par équipe)"
echo "Mot de passe : $SOS_MOTDEPASSE"
echo "(Le mot de passe n'est affiché qu'ici : note-le. Pour arrêter : docker compose -f docker-compose.salle.yml down)"
