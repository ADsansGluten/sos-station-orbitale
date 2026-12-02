# Windows (PowerShell) : construit puis ouvre un terminal dans le poste de travail.
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force -Path sortie | Out-Null
docker compose up -d --build
if ($LASTEXITCODE -ne 0) { Write-Host "Échec : Docker Desktop est-il installé et lancé ?"; exit 1 }
docker compose exec poste bash -l
