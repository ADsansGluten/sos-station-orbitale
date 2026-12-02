import sys
from playwright.sync_api import sync_playwright
from pathlib import Path
URL=(Path(__file__).resolve().parent/'sos-station-orbitale.html').as_uri()
CH='/usr/bin/google-chrome'
CASES = [
 # (id, flag attendu, commandes)
 ('01','FLAG{bienvenue_a_bord}',["cd 01-balise-de-detresse","cat message_accueil.txt"]),
 ('02','FLAG{reception_5_sur_5}',["cd 02-*","base64 -d frequence.txt"]),
 ('03','FLAG{journal_intact}',["cd 03-carnet-de-bord","strings carnet.bin | grep -i flag"]),
 ('04','FLAG{antenne_realignee}',["cd 04-rotation-d-antenne","cat antenne.txt | tr 'A-Za-z' 'N-ZA-Mn-za-m'"]),
 ('05','FLAG{trois_couches_pelees}',["cd 05-transmission-multi-couches","cat transmission.txt | cyberchef 'From Hex' 'XOR Brute Force'","cat transmission.txt | cyberchef 'From Hex' 'XOR=2a' 'From Base64'"]),
 ('06','FLAG{exif_bavard}',["cd 06-metadonnees-du-cliche","exiftool coque.jpg | grep -i comment"]),
 ('07','',["cd 07-fichier-deguise","file schema.pdf"]),
 ('11','',["cd 11-echo-dans-le-vide","spectrogram echo.wav"]),
 ('08','FLAG{accroche_a_la_fin}',["cd 08-passager-clandestin","binwalk image_soute.jpg","unzip image_soute.jpg","cat secret.txt"]),
 ('09','FLAG{lsb_revele}',["cd 09-image-sous-l-image","zsteg -a capteur.png | grep -i flag"]),
 ('10','FLAG{mot_de_passe_devine}',["cd 10-coffre-verrouille","steghide extract -sf coffre.jpg -p orbite","cat contenu.txt"]),
 ('12','FLAG{paquets_captures}',["cd 12-transmissions-interceptees","strings transmissions.pcap | grep FLAG","tshark -r transmissions.pcap -q -z follow,tcp,ascii,0"]),
 ('13','FLAG{boite_noire_decodee}',["cd 13-boite-noire-du-module","binwalk -e boite_noire.jpg","cd _boite_noire.jpg.extracted","sqlite3 journal.db '.tables'","sqlite3 journal.db 'select contenu from logs;' | grep '=$' | base64 -d"]),
 ('14','balise_aurore',["cd 14-registre-orbital","grep secours registre.csv","curl -s http://registre.station.local:8090/ | grep M-07"]),
 ('15','FLAG{cookie_technicien}',["curl -s http://station.local:8080/ | head -3","curl -s http://station.local:8080/robots.txt","curl -si http://station.local:8080/console-secours | head -1","curl -s -b 'acces=technicien' http://station.local:8080/console-secours"]),
 ('16','FLAG{console_ouverte}',["curl -s -d \"user=' OR '1'='1' -- &pwd=x\" http://station.local:8080/amarrage"]),
 ('17','FLAG{dump_explore}',["cd 17-ordinateur-de-bord","tar xzf ordinateur_de_bord.tar.gz","grep -ri backup ordinateur_de_bord/var/log/","file ordinateur_de_bord/opt/station/archives/*","sqlite3 ordinateur_de_bord/opt/station/archives/sauvegarde_2041.pdf 'select * from journal;' | grep 464c | cut -d'|' -f3 | xxd -r -p"]),
 ('B1','FLAG{soute_scannee}',["cd B1-code-barres-de-la-soute","zbarimg -q soute.png"]),
 ('B2','FLAG{terminal_esoterique}',["cd B2-langage-machine","bf terminal.bf"]),
 ('B3','FLAG{archive_voisine}',["curl -s 'http://station.local:8080/archives?doc=7'"]),
]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CH,args=['--no-sandbox']); pg=b.new_page(viewport={'width':1280,'height':900}); errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector('html[data-ready="1"]')
    pg.fill('#tn','Terminal');  pg.click('#tf2 button'); pg.click('[data-tab="terminal"]')
    run = lambda l: pg.evaluate("async l => { await window.__ctf.TM._exec(l); }", l)
    def last(n=1): return pg.evaluate("() => document.querySelector('#term .tout').innerText")
    ok=0
    for cid,flag,cmds in CASES:
        pg.evaluate("() => { document.querySelector('#term .tout').innerHTML=''; window.__ctf.TM.resetFS(); }")
        for l in cmds: run(l)
        out = last()
        good = (flag in out) if flag else ('PNG image data' in out)
        if cid=='11': good = pg.evaluate("() => !!document.querySelector('#term canvas.termimg')") and 'axe vertical' in out
        if cid=='14': good = 'Balise Aurore' in out and 'M-07' in out
        print(('OK  ' if good else 'FAIL'), cid, flag)
        if not good: print('    --- sortie:', out[-500:].replace('\n','\n    '))
        ok+=good
    print(ok,'/',len(CASES),'| erreurs page :',errs or 'aucune'); b.close()
