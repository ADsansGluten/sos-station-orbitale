#!/bin/bash
# Démarrage du poste « salle » : crée un compte par équipe (equipe01, equipe02, ...) puis lance sshd.
set -e
N="${SOS_EQUIPES:-30}"
PW="${SOS_MOTDEPASSE:?SOS_MOTDEPASSE manquant}"
ssh-keygen -A >/dev/null
for i in $(seq 1 "$N"); do
  u=$(printf 'equipe%02d' "$i")
  id "$u" >/dev/null 2>&1 && continue
  useradd -m -s /bin/bash "$u"
  echo "$u:$PW" | chpasswd
  cp -r /home/cadet/missions "/home/$u/missions"
  cp /home/cadet/.bashrc_sos "/home/$u/.bashrc_sos"
  echo '. ~/.bashrc_sos' >> "/home/$u/.bashrc"
  mkdir -p "/home/$u/sortie"
  chown -R "$u:$u" "/home/$u"
  chmod 700 "/home/$u"
done
echo "SOS : $N comptes prêts (equipe01 à $(printf 'equipe%02d' "$N")), sshd en écoute sur le port 22 du conteneur."
exec /usr/sbin/sshd -D -e
