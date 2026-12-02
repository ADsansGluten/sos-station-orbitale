#!/bin/sh
# Construit (la 1re fois : quelques minutes) puis ouvre un terminal dans le poste de travail.
cd "$(dirname "$0")" || exit 1
mkdir -p sortie && chmod 777 sortie
docker compose up -d --build || { echo "Échec : Docker est-il installé et lancé ?"; exit 1; }
docker compose exec poste bash -l
