# Poste de travail « SOS Station Orbitale » : un vrai Linux (Ubuntu 24.04) avec les vrais outils de CTF.
# Contexte de build = dossier parent (le pack) ; voir docker-compose.yml.

# --- étape 1 : fabrique le vrai coffre.jpg (défi 10) avec steghide ; le flag ne reste pas dans l'image finale ---
FROM ubuntu:24.04 AS coffre
RUN apt-get update && apt-get install -y --no-install-recommends steghide && rm -rf /var/lib/apt/lists/*
COPY organisateur/coffre_cover.jpg organisateur/contenu.txt /tmp/
RUN steghide embed -cf /tmp/coffre_cover.jpg -ef /tmp/contenu.txt -p orbite -sf /tmp/coffre.jpg -f \
 && steghide extract -sf /tmp/coffre.jpg -p orbite -xf /tmp/verif.txt -f && cmp /tmp/verif.txt /tmp/contenu.txt

# --- étape 2 : le poste du joueur ---
FROM ubuntu:24.04 AS poste
ENV DEBIAN_FRONTEND=noninteractive LANG=C.UTF-8
RUN echo "wireshark-common wireshark-common/install-setuid boolean false" | debconf-set-selections \
 && apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates sudo bash-completion less nano vim file binutils xxd bsdextrautils \
    libimage-exiftool-perl binwalk steghide sqlite3 tshark tcpdump curl wget netcat-openbsd \
    zbar-tools python3 python3-pip unzip zip p7zip-full poppler-utils sox libsox-fmt-all \
    imagemagick jq dnsutils iputils-ping git ruby \
 && gem install zsteg --no-document \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash cadet && echo "cadet ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/cadet \
 && mkdir -p /home/cadet/missions /home/cadet/sortie /opt/sos && chmod 777 /home/cadet/sortie
COPY attachments/ /home/cadet/missions/
COPY --from=coffre /tmp/coffre.jpg /home/cadet/missions/10-coffre-verrouille/coffre.jpg
COPY poste-joueur/enonces.json /opt/sos/enonces.json
COPY poste-joueur/mission poste-joueur/soumettre poste-joueur/bf /usr/local/bin/
COPY poste-joueur/bashrc_cadet /home/cadet/.bashrc_sos
RUN chmod +x /usr/local/bin/mission /usr/local/bin/soumettre /usr/local/bin/bf \
 && echo '. ~/.bashrc_sos' >> /home/cadet/.bashrc \
 && chown -R cadet:cadet /home/cadet && chmod -R a-w /opt/sos

USER cadet
WORKDIR /home/cadet/missions
CMD ["sleep", "infinity"]

# --- étape 3 (mode salle) : même poste, mais accessible en SSH avec un compte par équipe, sans sudo ---
FROM poste AS salle
USER root
RUN apt-get update && apt-get install -y --no-install-recommends openssh-server && rm -rf /var/lib/apt/lists/* \
 && rm -f /etc/sudoers.d/cadet && mkdir -p /run/sshd \
 && printf 'PermitRootLogin no\nPasswordAuthentication yes\nMaxAuthTries 4\nClientAliveInterval 60\nClientAliveCountMax 5\nPrintMotd no\n' > /etc/ssh/sshd_config.d/sos.conf
COPY poste-joueur/entree-salle.sh /usr/local/bin/entree-salle.sh
RUN chmod +x /usr/local/bin/entree-salle.sh
EXPOSE 22
ENTRYPOINT ["/usr/local/bin/entree-salle.sh"]
