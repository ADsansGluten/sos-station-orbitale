import json, sys
from playwright.sync_api import sync_playwright

SOLVE = r"""
async () => {
  const C = window.__ctf, F = C.F, res = {}, det = {};
  const chk = (id, s) => C.checkFlag(C.D.challenges.find(c => c.id === id), s);
  const T = u8 => new TextDecoder('latin1').decode(u8);
  const rec = (id, fn) => { try { const v = fn(); res[id] = v === true ? true : !!v; } catch (e) { res[id] = false; det[id] = String(e); } };
  const FL = /FLAG\{[^}]+\}/;
  rec('01', () => chk('01', FL.exec(T(F['message_accueil.txt']))[0]));
  rec('02', () => chk('02', C.OPS['From Base64'].f(T(F['frequence.txt']).trim())));
  rec('03', () => chk('03', C.stringsOf(F['carnet.bin'], 4).map(x => x[1]).find(s => /flag/i.test(s)).match(FL)[0]));
  rec('04', () => chk('04', C.OPS['ROT13'].f(T(F['antenne.txt']).trim())));
  rec('05', () => { const o = C.runRecipe(T(F['transmission.txt']).trim(), [{op:'From Hex'},{op:'XOR Brute Force'}]).out; const line = o.split('\n').find(l => l.startsWith('Clé 2a')); const b = line.split(' : ')[1]; return chk('05', C.OPS['From Base64'].f(b)); });
  rec('06', () => chk('06', /Comment\s*: (.*)/.exec(C.exif(F['coque.jpg'], 'coque.jpg'))[1]));
  rec('07', () => C.detectType(F['schema.pdf']).startsWith('PNG image'));
  await (async () => { try { const ex = await C.extractZips(F['image_soute.jpg'], 'x'); const hits = C.binwalkScan(F['image_soute.jpg']); res['08'] = hits.some(h => h.zip) && chk('08', T(ex[0].bytes).trim()); } catch (e) { res['08'] = false; det['08'] = String(e); } })();
  await (async () => { try {
      const blob = new Blob([F['capteur.png']], {type:'image/png'}), url = URL.createObjectURL(blob), im = new Image(); im.src = url; await im.decode();
      const c = document.createElement('canvas'); c.width = im.naturalWidth; c.height = im.naturalHeight; const x = c.getContext('2d'); x.drawImage(im, 0, 0);
      const r = C.lsbScan(x.getImageData(0, 0, c.width, c.height).data, c.width, c.height); det['09'] = r.join(' | ');
      res['09'] = r.some(l => FL.test(l) && chk('09', FL.exec(l)[0]));
  } catch (e) { res['09'] = false; det['09'] = String(e); } })();
  rec('11', () => { const w = C.wavParse(F['echo.wav']); const s = C.spectro(w, 10000); det['11'] = s.cols + 'x' + s.bins; return s.cols > 400 && s.bins > 400; });
  rec('12', () => { const pk = C.pcapParse(F['transmissions.pcap']); const http = pk.filter(p => p.proto === 'HTTP'); const req = http.find(p => /GET \/message/.test(p.info)); const segs = C.followStream(pk, req.stream); det['12'] = pk.length + ' paquets, ' + http.length + ' http'; return chk('12', FL.exec(segs.map(s => s.t).join(''))[0]); });
  await (async () => { try {
      const b = F['boite_noire.jpg']; if (!/accrochee/.test(C.exif(b, 'x'))) throw new Error('indice absent');
      const ex = await C.extractZips(b, 'x'); const db = C.sqliteRead(ex[0].bytes); const rows = db.rows('logs').rows.map(r => r[1]);
      const hit = rows.map(r => { try { return C.OPS['From Base64'].f(r); } catch (e) { return ''; } }).find(s => FL.test(s)); res['13'] = chk('13', hit);
  } catch (e) { res['13'] = false; det['13'] = String(e); } })();
  rec('14', () => { const r = C.route('http://registre.station.local:8090', 'GET', null, {}); return r.status === 200 && /M-07<\/td><td>Balise Aurore/.test(r.body) && chk('14', 'Balise_Aurore'.toLowerCase()); });
  rec('15', () => { const ck = {}; const a = C.route('http://station.local:8080/', 'GET', null, ck); const b = C.route('http://station.local:8080/robots.txt', 'GET', null, ck); const c = C.route('http://station.local:8080/console-secours', 'GET', null, ck); ck['station.local:8080'] = {acces: 'technicien'}; const d = C.route('http://station.local:8080/console-secours', 'GET', null, ck); return /robots/.test(a.body) && /console-secours/.test(b.body) && c.status === 403 && chk('15', FL.exec(d.body)[0]); });
  rec('16', () => { const f = (u, p) => { const fd = new FormData(); fd.set('user', u); fd.set('pwd', p); return C.route('http://station.local:8080/amarrage', 'POST', fd, {}); }; const ok = f("' OR '1'='1' -- ", 'x'); const bad = f('cmdt', 'mauvais'); const bad2 = f("' OR '1'='1", 'x'); det['16'] = bad2.body; return chk('16', FL.exec(ok.body)[0]) && !/FLAG/.test(bad.body) && !/FLAG/.test(bad2.body); });
  await (async () => { try {
      const tar = await C.gunzip(F['ordinateur_de_bord.tar.gz']); const ents = []; let p = 0;
      while (p + 512 <= tar.length && tar[p] !== 0) { const nm = T(tar.subarray(p, p + 100)).replace(/\0.*$/, ''), sz = parseInt(T(tar.subarray(p + 124, p + 135)).trim() || '0', 8), ty = String.fromCharCode(tar[p + 156]); ents.push({nm, ty, b: tar.slice(p + 512, p + 512 + sz)}); p += 512 + Math.ceil(sz / 512) * 512; }
      const log = ents.find(e => e.nm.endsWith('maintenance.log')); const path = /-> (\/\S+)/.exec(T(log.b))[1];
      const f = ents.find(e => e.nm === 'ordinateur_de_bord' + path); if (C.detectType(f.b) !== 'SQLite 3.x database') throw new Error('type ' + C.detectType(f.b));
      const rows = C.sqliteRead(f.b).rows('journal').rows.map(r => r[2]); const hit = rows.map(r => { try { return C.OPS['From Hex'].f(r); } catch (e) { return ''; } }).find(s => FL.test(s));
      res['17'] = chk('17', hit); det['17'] = ents.length + ' entrées';
  } catch (e) { res['17'] = false; det['17'] = String(e); } })();
  rec('B2', () => chk('B2', C.bfRun(T(F['terminal.bf']).trim())));
  rec('B3', () => { const a = C.route('http://station.local:8080/archives?doc=1', 'GET', null, {}); const b = C.route('http://station.local:8080/archives?doc=7', 'GET', null, {}); return !/FLAG/.test(a.body) && chk('B3', FL.exec(b.body)[0]); });
  // injections SQL : comportements attendus
  const sq = (u, p) => { try { return C.sqlWhere(u, p); } catch (e) { return 'ERR:' + e.message; } };
  det.sql = [sq('cmdt', 'x7#rare!code'), sq('cmdt', 'faux'), sq("' OR 1=1 --", ''), sq("cmdt'--", ''), sq("' OR '1'='1", 'x'), sq("'", 'x'), sq("' OR ''='", 'x'), sq('a', 'b')];
  return {res, det};
}
"""

with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append('PAGEERROR ' + str(e)))
    pg.on('console', lambda m: errs.append('CONSOLE ' + m.text) if m.type == 'error' else None)
    pg.goto((__import__('pathlib').Path(__file__).resolve().parent / 'sos-station-orbitale.html').as_uri())
    pg.wait_for_selector('html[data-ready="1"]', timeout=30000)
    out = pg.evaluate(SOLVE)
    print(json.dumps(out['res'], ensure_ascii=False))
    for k, v in out['det'].items(): print(' ', k, '=>', v)
    print('erreurs console/page :', [e for e in errs if 'fonts.googleapis' not in e and 'ERR_' not in e] or 'aucune')
    b.close()
