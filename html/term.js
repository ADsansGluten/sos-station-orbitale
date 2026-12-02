/* ================= TERMINAL LINUX SIMULÉ ================= */
/* Faux shell bash : système de fichiers virtuel (dossier ~/missions), pipes, redirections, globbing,
   et les outils de la trousse de départ (strings, file, exiftool, binwalk, grep, sqlite3, tar, curl, tshark…). */
const TM = (() => {
  const enc = s => new TextEncoder().encode(s);
  const dec = u => new TextDecoder('utf-8').decode(u);
  const lat = u => bstr(u);
  const unlat = s => Uint8Array.from(s, c => c.charCodeAt(0) & 255);
  const HOME = '/home/cadet', MIS = HOME + '/missions';
  let mod = null, fs = new Map(), cwd = MIS, OLDPWD = MIS, hist = [], hpos = 0, term = null;
  const FDATE = 'Mar 14 08:30';

  /* ---------- système de fichiers virtuel ---------- */
  const slug = n => n.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
  const norm = (p, base = cwd) => {
    if (p === '~' || p.startsWith('~/')) p = HOME + p.slice(1);
    const parts = (p.startsWith('/') ? p : base + '/' + p).split('/'), out = [];
    for (const x of parts) { if (!x || x === '.') continue; if (x === '..') out.pop(); else out.push(x); }
    return '/' + out.join('/');
  };
  const dirname = p => p.slice(0, p.lastIndexOf('/')) || '/';
  const basename = p => p.slice(p.lastIndexOf('/') + 1);
  const isDir = p => p === '/' || (fs.get(p) || {}).t === 'd';
  const isFile = p => (fs.get(p) || {}).t === 'f';
  const mkdirp = p => { const parts = p.split('/').filter(Boolean); let c = ''; fs.set('/', { t: 'd' }); for (const x of parts) { c += '/' + x; if (!fs.has(c)) fs.set(c, { t: 'd' }); } };
  const put = (p, b, mode) => { mkdirp(dirname(p)); fs.set(p, { t: 'f', b: typeof b === 'string' ? enc(b) : b, m: mode || 'rw-r--r--' }); };
  const children = p => { const pre = p === '/' ? '/' : p + '/', o = []; for (const k of fs.keys()) if (k !== p && k.startsWith(pre) && !k.slice(pre.length).includes('/')) o.push(k); return o.sort((a, b) => basename(a).toLowerCase().localeCompare(basename(b).toLowerCase())); };
  const walk = p => { const o = [p]; if (isDir(p)) for (const c of children(p)) o.push(...walk(c)); return o; };

  function resetFS() {
    fs = new Map(); mkdirp(MIS); cwd = MIS; OLDPWD = MIS;
    put(HOME + '/LISEZMOI.txt', "Terminal de bord de la station (simulé).\nTes missions sont dans ~/missions. Tape 'help' pour la liste des commandes.\n");
    for (const c of D.challenges) {
      const dir = MIS + '/' + c.id + '-' + slug(c.name);
      mkdirp(dir);
      for (const n of c.files) put(dir + '/' + n, F[n]);
      if (!c.files.length) put(dir + '/LISEZMOI.txt', 'Pas de pièce jointe : ce défi se joue sur la cible de la station.\nCible web : http://station.local:8080\nRegistre public : http://registre.station.local:8090\nOutils : curl, ou l\'onglet Navigateur.\n');
    }
    if (mod) { const ch = D.challenges.find(x => x.id === mod.id); cwd = MIS + '/' + ch.id + '-' + slug(ch.name); }
  }
  const mdStrip = s => s.replace(/\*\*(.+?)\*\*/g, '$1').replace(/`([^`]+)`/g, '$1').replace(/\*(.+?)\*/g, '$1');

  /* ---------- analyse de la ligne de commande ---------- */
  function globToRe(g) { return new RegExp('^' + g.replace(/[.+^${}()|\\]/g, '\\$&').replace(/\*/g, '[^/]*').replace(/\?/g, '[^/]') + '$'); }
  function globExpand(word) {
    if (!/[*?]/.test(word)) return [word];
    const abs = word.startsWith('/'); const segs = word.split('/').filter(x => x !== ''); let cur = [abs ? '/' : (word.startsWith('~') ? HOME : cwd)];
    if (word.startsWith('~')) segs.shift();
    let res = cur.map(c => ({ real: c, shown: abs ? '/' : (word.startsWith('~') ? '~' : '') }));
    for (const s of segs) {
      const nx = [];
      for (const r of res) {
        if (/[*?]/.test(s)) { if (!isDir(r.real)) continue; const re = globToRe(s); for (const ch of children(r.real)) { const b = basename(ch); if (b.startsWith('.') && !s.startsWith('.')) continue; if (re.test(b)) nx.push({ real: ch, shown: r.shown + (r.shown && !r.shown.endsWith('/') ? '/' : '') + b }); } }
        else { const real = norm(s, r.real); if (fs.has(real) || real === '/') nx.push({ real, shown: r.shown + (r.shown && !r.shown.endsWith('/') ? '/' : '') + s }); }
      }
      res = nx;
    }
    return res.length ? res.map(r => r.shown).sort() : [word];
  }
  const ENV = () => ({ HOME, USER: 'cadet', PWD: cwd, OLDPWD, SHELL: '/bin/bash', HOSTNAME: 'station', LANG: 'fr_FR.UTF-8', PATH: '/usr/local/bin:/usr/bin:/bin' });
  function tokenize(line) {
    const toks = []; let i = 0; const env = ENV();
    while (i < line.length) {
      const ch = line[i];
      if (/\s/.test(ch)) { i++; continue; }
      if (ch === '#') break;
      if (line.startsWith('2>&1', i)) { i += 4; continue; }
      if (line.startsWith('2>', i) || line.startsWith('&>', i)) { i += 2; while (line[i] === ' ') i++; let t = ''; while (i < line.length && !/[\s|;&]/.test(line[i])) t += line[i++]; continue; }
      if (line.startsWith('&&', i)) { toks.push({ t: 'op', v: '&&' }); i += 2; continue; }
      if (line.startsWith('||', i)) { toks.push({ t: 'op', v: '||' }); i += 2; continue; }
      if (line.startsWith('>>', i)) { toks.push({ t: 'op', v: '>>' }); i += 2; continue; }
      if ('|;><'.includes(ch)) { toks.push({ t: 'op', v: ch }); i++; continue; }
      let w = '', quoted = false, glob = false;
      while (i < line.length && !/[\s|;&<>]/.test(line[i])) {
        const c = line[i];
        if (c === "'") { quoted = true; i++; while (i < line.length && line[i] !== "'") w += line[i++]; if (i >= line.length) throw new Error("unexpected EOF while looking for matching `''"); i++; }
        else if (c === '"') { quoted = true; i++; while (i < line.length && line[i] !== '"') { if (line[i] === '\\' && '"\\$`'.includes(line[i + 1])) { w += line[i + 1]; i += 2; } else if (line[i] === '$') { const m = /^\$([A-Za-z_]\w*|\?)/.exec(line.slice(i)); if (m) { w += m[1] === '?' ? String(lastCode) : (env[m[1]] ?? ''); i += m[0].length; } else w += line[i++]; } else w += line[i++]; } if (i >= line.length) throw new Error('unexpected EOF while looking for matching `"\''); i++; }
        else if (c === '\\') { w += line[i + 1] ?? ''; i += 2; quoted = true; }
        else if (c === '$') { const m = /^\$([A-Za-z_]\w*|\?)/.exec(line.slice(i)); if (m) { w += m[1] === '?' ? String(lastCode) : (env[m[1]] ?? ''); i += m[0].length; } else { w += c; i++; } }
        else { if (c === '~' && !w && (i + 1 >= line.length || /[\s/|;]/.test(line[i + 1]))) { w += '~'; } else { if (c === '*' || c === '?') glob = true; w += c; } i++; }
      }
      if (!quoted && (w === '~' || w.startsWith('~/'))) w = HOME + w.slice(1);
      toks.push({ t: 'w', v: w, quoted, glob });
    }
    return toks;
  }
  let lastCode = 0;

  /* ---------- aides pour les commandes ---------- */
  function parse(a, withVal = '') {
    const f = {}, rest = [];
    for (let i = 0; i < a.length; i++) {
      const x = a[i];
      if (x === '--') { rest.push(...a.slice(i + 1)); break; }
      if (x.length > 1 && x[0] === '-' && /^-\d+$/.test(x)) { f.n = x.slice(1); continue; }
      if (x.startsWith('--') && x.length > 2) { const m = /^--([^=]+)(?:=(.*))?$/.exec(x); f[m[1]] = m[2] ?? true; continue; }
      if (x.length > 1 && x[0] === '-') {
        for (let j = 1; j < x.length; j++) { const ch = x[j]; if (withVal.includes(ch)) { const v = x.slice(j + 1); f[ch] = v || a[++i] || ''; break; } f[ch] = true; }
        continue;
      }
      rest.push(x);
    }
    return { f, rest };
  }
  const readPath = (p) => { const r = norm(p); const n = fs.get(r); if (!n) throw new Error('No such file or directory'); if (n.t === 'd') throw new Error('Is a directory'); return n.b; };
  const hasNul = b => { const n = Math.min(b.length, 8192); for (let i = 0; i < n; i++) if (b[i] === 0) return true; return false; };
  const linesOf = s => { const l = s.split('\n'); if (l.length && l[l.length - 1] === '') l.pop(); return l; };
  const joinLines = l => l.length ? l.join('\n') + '\n' : '';
  const perms = (n, p) => (n.t === 'd' ? 'd' : '-') + (n.m || (n.t === 'd' ? 'rwxr-xr-x' : 'rw-r--r--'));
  const ESC = '\x1b[';
  const col = (c, s, on) => on ? ESC + c + 'm' + s + ESC + '0m' : s;
  const STATUS = { 200: 'OK', 403: 'FORBIDDEN', 404: 'NOT FOUND', 500: 'INTERNAL SERVER ERROR' };
  async function imageData(b) {
    const bmp = await createImageBitmap(new Blob([b])); const c = document.createElement('canvas'); c.width = bmp.width; c.height = bmp.height;
    const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(bmp, 0, 0); return { d: x.getImageData(0, 0, c.width, c.height).data, w: c.width, h: c.height };
  }
  function parseTar(u) {
    const out = []; let o = 0;
    while (o + 512 <= u.length) {
      const h = u.subarray(o, o + 512); if (h.every(x => x === 0)) break;
      const z = (s, e) => { let t = bstr(h.subarray(s, e)); const k = t.indexOf('\0'); return k >= 0 ? t.slice(0, k) : t; };
      let name = z(0, 100); const pre = z(345, 500); if (pre) name = pre + '/' + name;
      const size = parseInt(z(124, 136).trim() || '0', 8), type = String.fromCharCode(h[156] || 48);
      out.push({ name, size, dir: type === '5', data: u.slice(o + 512, o + 512 + size) });
      o += 512 + Math.ceil(size / 512) * 512;
    }
    return out;
  }
  const isGz = b => b[0] === 0x1F && b[1] === 0x8B;

  /* ---------- commandes ---------- */
  const C = {};
  const hlp = {
    ls: 'ls [-alRh1] [chemin…]  liste un dossier', cd: 'cd [dossier]', pwd: 'pwd', cat: 'cat [-n] fichier…', head: 'head [-n N] [fichier]', tail: 'tail [-n N] [fichier]', echo: 'echo [-ne] texte',
    grep: 'grep [-inrvcalEoaH] motif [fichier…]  (-a : traiter un binaire comme du texte)', find: 'find [dossier] [-name motif] [-type f|d]', file: 'file fichier…  (type réel du contenu)',
    strings: 'strings [-n N] [-t x] fichier  (chaînes lisibles)', xxd: 'xxd [-l N] [-s N] [-p] fichier  (vue hexadécimale) ; xxd -r -p : hexadécimal → octets', hexdump: 'hexdump -C fichier', base64: 'base64 [-d] [fichier]', tr: "tr [-d] 'ensemble1' ['ensemble2']  (ex. tr 'A-Za-z' 'N-ZA-Mn-za-m')",
    exiftool: 'exiftool fichier…  (métadonnées)', binwalk: 'binwalk [-e] fichier  (signatures embarquées ; -e extrait)', unzip: 'unzip [-l] [-d dossier] archive.zip', tar: 'tar [x|t][z]f archive [-C dossier]', gunzip: 'gunzip [-c] [-k] fichier.gz',
    sqlite3: 'sqlite3 base.db "requête;"  ou  .tables / .schema', steghide: 'steghide extract -sf image.jpg [-p mot_de_passe] [-xf sortie]', zsteg: 'zsteg [-a] image.png  (bits de poids faible)', zbarimg: 'zbarimg image.png  (lit un QR code)',
    tshark: 'tshark -r capture.pcap [-Y filtre] [-q -z follow,tcp,ascii,N]', curl: "curl [-i] [-I] [-b 'a=b'] [-H 'Cookie: …'] [-d 'k=v&…'] [-X POST] [-o fichier] url", bf: 'bf fichier.bf  (interpréteur Brainfuck de la station)',
    display: 'display image  (affiche l\'image dans le terminal)', spectrogram: 'spectrogram fichier.wav  (affiche le spectrogramme)', missions: 'missions  (liste des défis)', mission: 'mission ID  (énoncé + indice)', soumettre: 'soumettre FLAG{…}  (valide un flag)',
    cyberchef: "cyberchef [-f fichier] 'Opération[=param]'…  (ex. cat x | cyberchef 'From Hex' 'XOR Brute Force')",
    wc: 'wc [-lwc] [fichier]', sort: 'sort [-rnu] [fichier]', uniq: 'uniq [-c]', cut: "cut -d'x' -f N", rev: 'rev', mkdir: 'mkdir [-p] dossier', touch: 'touch fichier', rm: 'rm [-rf] fichier', cp: 'cp [-r] src dst', mv: 'mv src dst'
  };
  C.help = async (a, c) => {
    if (a[0] && hlp[a[0]]) { c.w(hlp[a[0]] + '\n'); return 0; }
    c.w(`Terminal de bord — commandes disponibles :

  Fichiers     ls cd pwd cat head tail mkdir touch rm cp mv find wc sort uniq cut tr rev echo
  Analyse      file strings xxd hexdump grep base64 exiftool binwalk
  Archives     unzip tar gunzip
  Données      sqlite3 steghide zsteg zbarimg tshark
  Réseau       curl      (cibles : station.local:8080 et registre.station.local:8090)
  Station      missions  mission ID  soumettre FLAG{…}  display  spectrogram  bf  reset  clear
  Décodage     cyberchef 'From Hex' 'XOR=2a' 'From Base64'  (--list pour les opérations ; sans argument : ouvre l'onglet)
  Ouvrir       wireshark FICHIER · firefox  (ouvrent l'onglet correspondant)

  « help COMMANDE » ou « COMMANDE --help » donne l'usage. Flèches ↑↓ : historique. Tab : complétion.
`); return 0;
  };
  C.clear = async (a, c) => { c.clear(); return 0; };
  C.pwd = async (a, c) => { c.w(cwd + '\n'); return 0; };
  C.whoami = async (a, c) => { c.w('cadet\n'); return 0; };
  C.id = async (a, c) => { c.w('uid=1000(cadet) gid=1000(cadet) groupes=1000(cadet),27(sudo)\n'); return 0; };
  C.hostname = async (a, c) => { c.w('station\n'); return 0; };
  C.uname = async (a, c) => { c.w(a.includes('-a') ? 'Linux station 6.1.0-orbital #1 SMP PREEMPT x86_64 GNU/Linux\n' : 'Linux\n'); return 0; };
  C.date = async (a, c) => { c.w('Fri Mar 14 08:30:00 UTC 2041\n'); return 0; };
  C.sleep = async () => 0; C.true = async () => 0; C.false = async () => 1; C.chmod = async () => 0; C.exit = async (a, c) => { c.w('logout\nOn ne quitte pas la station : ferme l\'onglet quand tu as fini.\n'); return 0; };
  C.printenv = C.env = async (a, c) => { c.w(Object.entries(ENV()).map(([k, v]) => k + '=' + v).join('\n') + '\n'); return 0; };
  C.history = async (a, c) => { c.w(hist.map((h, i) => String(i + 1).padStart(5) + '  ' + h).join('\n') + '\n'); return 0; };
  C.which = async (a, c) => { let r = 0; for (const x of a) { if (C[x]) c.w('/usr/bin/' + x + '\n'); else r = 1; } return r; };
  C.man = async (a, c) => { c.w("Pas de manuel dans ce terminal simulé. Essaie : help " + (a[0] || 'COMMANDE') + '\n'); return 1; };
  C.python3 = C.python = async (a, c) => { c.e('bash: ' + 'python3: command not found (non inclus dans ce terminal simulé ; utilise cyberchef ou la Boîte à outils)\n'); return 127; };
  C.cd = async (a, c) => {
    const t = a[0] === '-' ? OLDPWD : (a[0] || HOME), p = norm(t);
    if (!fs.has(p) && p !== '/') { c.e(`bash: cd: ${a[0]}: No such file or directory\n`); return 1; }
    if (!isDir(p)) { c.e(`bash: cd: ${a[0]}: Not a directory\n`); return 1; }
    OLDPWD = cwd; cwd = p; return 0;
  };
  C.ls = async (a, c) => {
    const { f, rest } = parse(a); const targets = rest.length ? rest : ['.']; let rc = 0;
    const entry = (p, n, name) => {
      if (f.l) { const sz = n.t === 'd' ? 4096 : n.b.length; return `${perms(n)} 1 cadet cadet ${String(f.h ? fmtSize(sz).replace(' ', '') : sz).padStart(7)} ${FDATE} ${col(n.t === 'd' ? '1;34' : '0', name, c.tty && n.t === 'd')}`; }
      return col(n.t === 'd' ? '1;34' : '0', name, c.tty && n.t === 'd');
    };
    const listDir = (p, label) => {
      let ents = children(p).filter(x => f.a || !basename(x).startsWith('.'));
      const lines = [];
      if (f.a) { lines.push(entry(p, { t: 'd' }, '.'), entry(p, { t: 'd' }, '..')); }
      for (const x of ents) lines.push(entry(x, fs.get(x), basename(x)));
      const out = (label ? label + ':\n' : '') + (f.l ? (lines.length ? 'total ' + Math.ceil(ents.length * 4) + '\n' : 'total 0\n') + lines.join('\n') : (c.tty && !f['1'] ? lines.join('  ') : lines.join('\n'))) + (lines.length || f.l ? '\n' : '');
      c.w(out);
      if (f.R) for (const x of ents) if (isDir(x)) { c.w('\n'); listDir(x, './' + x.slice(cwd.length + 1)); }
    };
    const files = [], dirs = [];
    for (const t of targets) { const p = norm(t); if (!fs.has(p) && p !== '/') { c.e(`ls: cannot access '${t}': No such file or directory\n`); rc = 2; } else if (isDir(p) && !f.d) dirs.push([t, p]); else files.push([t, p]); }
    if (files.length) { c.w(files.map(([t, p]) => entry(p, fs.get(p), t)).join(f.l || !c.tty ? '\n' : '  ') + '\n'); }
    dirs.forEach(([t, p], i) => { if (files.length || i) c.w('\n'); listDir(p, targets.length > 1 || f.R ? t : ''); });
    return rc;
  };
  const gather = async (c, paths, cmd) => {
    const out = []; let rc = 0;
    if (!paths.length || (paths.length === 1 && paths[0] === '-')) { out.push({ name: '-', b: c.in || new Uint8Array(0) }); return { out, rc }; }
    for (const p of paths) {
      const r = norm(p), n = fs.get(r);
      if (p === '-') out.push({ name: '-', b: c.in || new Uint8Array(0) });
      else if (!n) { c.e(`${cmd}: ${p}: No such file or directory\n`); rc = 1; }
      else if (n.t === 'd') { c.e(`${cmd}: ${p}: Is a directory\n`); rc = 1; }
      else out.push({ name: p, b: n.b });
    }
    return { out, rc };
  };
  C.cat = async (a, c) => {
    const { f, rest } = parse(a); const { out, rc } = await gather(c, rest, 'cat'); let n = 0;
    for (const x of out) { if (f.n) { const L = dec(x.b).split('\n'); if (L[L.length - 1] === '') L.pop(); c.w(L.map(l => String(++n).padStart(6) + '\t' + l).join('\n') + '\n'); } else c.w(x.b); }
    return rc;
  };
  C.tac = async (a, c) => { const { out, rc } = await gather(c, a, 'tac'); for (const x of out) c.w(joinLines(linesOf(dec(x.b)).reverse())); return rc; };
  C.head = C.tail = null;
  for (const nm of ['head', 'tail']) C[nm] = async (a, c) => {
    const { f, rest } = parse(a, 'nc'); const { out, rc } = await gather(c, rest, nm); const n = f.n !== undefined ? parseInt(f.n, 10) : 10;
    out.forEach((x, i) => {
      if (out.length > 1) c.w((i ? '\n' : '') + `==> ${x.name} <==\n`);
      if (f.c) { const k = parseInt(f.c, 10); c.w(nm === 'head' ? x.b.slice(0, k) : x.b.slice(Math.max(0, x.b.length - k))); return; }
      const L = linesOf(dec(x.b)); c.w(joinLines(nm === 'head' ? L.slice(0, n) : L.slice(Math.max(0, L.length - n))));
    });
    return rc;
  };
  C.echo = async (a, c) => {
    let nl = true, esc = false; while (a[0] && /^-[neE]+$/.test(a[0])) { if (a[0].includes('n')) nl = false; if (a[0].includes('e')) esc = true; a = a.slice(1); }
    let t = a.join(' '); if (esc) t = t.replace(/\\n/g, '\n').replace(/\\t/g, '\t').replace(/\\x([0-9a-fA-F]{2})/g, (m, h) => String.fromCharCode(parseInt(h, 16))).replace(/\\\\/g, '\\');
    c.w(t + (nl ? '\n' : '')); return 0;
  };
  C.mkdir = async (a, c) => { const { f, rest } = parse(a); let rc = 0; for (const p of rest) { const r = norm(p); if (fs.has(r)) { if (!f.p) { c.e(`mkdir: cannot create directory '${p}': File exists\n`); rc = 1; } } else if (!f.p && !isDir(dirname(r))) { c.e(`mkdir: cannot create directory '${p}': No such file or directory\n`); rc = 1; } else mkdirp(r); } return rc; };
  C.touch = async (a, c) => { for (const p of a) { const r = norm(p); if (!fs.has(r)) put(r, new Uint8Array(0)); } return 0; };
  C.rm = async (a, c) => {
    const { f, rest } = parse(a); let rc = 0;
    for (const p of rest) { const r = norm(p), n = fs.get(r); if (!n) { if (!f.f) { c.e(`rm: cannot remove '${p}': No such file or directory\n`); rc = 1; } continue; } if (n.t === 'd' && !f.r && !f.R) { c.e(`rm: cannot remove '${p}': Is a directory\n`); rc = 1; continue; } for (const k of [...fs.keys()]) if (k === r || k.startsWith(r + '/')) fs.delete(k); }
    return rc;
  };
  C.rmdir = async (a, c) => { for (const p of a) { const r = norm(p); if (isDir(r) && !children(r).length) fs.delete(r); else c.e(`rmdir: failed to remove '${p}'\n`); } return 0; };
  const copyTree = (s, d) => { for (const k of [...fs.keys()]) if (k === s || k.startsWith(s + '/')) { const nk = d + k.slice(s.length), n = fs.get(k); fs.set(nk, n.t === 'f' ? { ...n, b: n.b.slice() } : { t: 'd' }); } };
  for (const nm of ['cp', 'mv']) C[nm] = async (a, c) => {
    const { f, rest } = parse(a); if (rest.length < 2) { c.e(`${nm}: missing destination file operand\n`); return 1; }
    const dst = norm(rest[rest.length - 1]); let rc = 0;
    for (const s of rest.slice(0, -1)) {
      const sp = norm(s), n = fs.get(sp); if (!n) { c.e(`${nm}: cannot stat '${s}': No such file or directory\n`); rc = 1; continue; }
      if (n.t === 'd' && nm === 'cp' && !f.r && !f.R) { c.e(`cp: -r not specified; omitting directory '${s}'\n`); rc = 1; continue; }
      const target = isDir(dst) ? dst + '/' + basename(sp) : dst; copyTree(sp, target);
      if (nm === 'mv') for (const k of [...fs.keys()]) if (k === sp || k.startsWith(sp + '/')) fs.delete(k);
    }
    return rc;
  };
  C.wc = async (a, c) => {
    const { f, rest } = parse(a); const { out, rc } = await gather(c, rest, 'wc'); const any = f.l || f.w || f.c; let T = [0, 0, 0];
    for (const x of out) { const t = lat(x.b), v = [(t.match(/\n/g) || []).length, (t.trim() ? t.trim().split(/\s+/).length : 0), x.b.length]; T = T.map((y, i) => y + v[i]); const sel = v.filter((_, i) => !any || [f.l, f.w, f.c][i]); c.w(sel.join(' ') + (x.name === '-' ? '' : ' ' + x.name) + '\n'); }
    return rc;
  };
  C.sort = async (a, c) => {
    const { f, rest } = parse(a); const { out, rc } = await gather(c, rest, 'sort'); let L = out.flatMap(x => linesOf(dec(x.b)));
    L.sort(f.n ? (p, q) => parseFloat(p) - parseFloat(q) : (p, q) => p.localeCompare(q)); if (f.r) L.reverse(); if (f.u) L = L.filter((x, i) => !i || x !== L[i - 1]); c.w(joinLines(L)); return rc;
  };
  C.uniq = async (a, c) => {
    const { f, rest } = parse(a); const { out, rc } = await gather(c, rest, 'uniq'); const L = out.flatMap(x => linesOf(dec(x.b))), R = [];
    for (const l of L) { if (R.length && R[R.length - 1][0] === l) R[R.length - 1][1]++; else R.push([l, 1]); }
    c.w(joinLines(R.map(([l, n]) => f.c ? String(n).padStart(7) + ' ' + l : l))); return rc;
  };
  C.cut = async (a, c) => {
    const { f, rest } = parse(a, 'dfc'); const { out, rc } = await gather(c, rest, 'cut'); const d = f.d ?? '\t';
    const sel = s => { const idx = new Set(); for (const p of String(s).split(',')) { const m = /^(\d*)-(\d*)$/.exec(p); if (m) { const lo = +m[1] || 1, hi = +m[2] || 9999; for (let i = lo; i <= hi; i++) idx.add(i); } else idx.add(+p); } return idx; };
    for (const x of out) c.w(joinLines(linesOf(dec(x.b)).map(l => { if (f.c) { const S = sel(f.c); return [...l].filter((_, i) => S.has(i + 1)).join(''); } const S = sel(f.f || '1'); return l.split(d).filter((_, i) => S.has(i + 1)).join(d); })));
    return rc;
  };
  C.rev = async (a, c) => { const { out, rc } = await gather(c, a, 'rev'); for (const x of out) c.w(joinLines(linesOf(dec(x.b)).map(l => [...l].reverse().join('')))); return rc; };
  const expandSet = s => s.replace(/\[:upper:\]/g, 'A-Z').replace(/\[:lower:\]/g, 'a-z').replace(/\[:digit:\]/g, '0-9').replace(/\[:alpha:\]/g, 'A-Za-z').replace(/(.)-(.)/g, (m, x, y) => { let o = ''; for (let i = x.charCodeAt(0); i <= y.charCodeAt(0); i++) o += String.fromCharCode(i); return o; }).replace(/\\n/g, '\n').replace(/\\t/g, '\t');
  C.tr = async (a, c) => {
    const { f, rest } = parse(a); const A = expandSet(rest[0] || ''), B = expandSet(rest[1] || ''); let s = dec(c.in || new Uint8Array(0)), o = '';
    for (const ch of s) { const i = A.indexOf(ch); if (f.d) { if (i < 0) o += ch; } else if (i < 0) o += ch; else o += B.length ? B[Math.min(i, B.length - 1)] : ch; }
    c.w(o); return 0;
  };
  C.base64 = async (a, c) => {
    const { f, rest } = parse(a, 'w'); const { out, rc } = await gather(c, rest, 'base64');
    for (const x of out) {
      if (f.d || f.decode) { try { c.w(unlat(atob(lat(x.b).replace(/\s+/g, '')))); } catch (e) { c.e('base64: invalid input\n'); return 1; } }
      else { const s = btoa(lat(x.b)); c.w(f.w === '0' ? s : s.replace(/(.{76})/g, '$1\n') + '\n'); }
    }
    return rc;
  };
  const xxd = (b, base, len, cols = 16) => { const L = []; for (let o = 0; o < b.length; o += cols) { const row = b.subarray(o, o + cols); let h = ''; for (let i = 0; i < cols; i += 2) h += (i < row.length ? hex2(row[i]) : '  ') + (i + 1 < row.length ? hex2(row[i + 1]) : '  ') + ' '; L.push((base + o).toString(16).padStart(8, '0') + ': ' + h + ' ' + [...row].map(x => x >= 32 && x < 127 ? String.fromCharCode(x) : '.').join('')); } return L.join('\n') + (L.length ? '\n' : ''); };
  C.xxd = async (a, c) => {
    const { f, rest } = parse(a, 'lsc'); const { out, rc } = await gather(c, rest, 'xxd');
    if (f.r) { for (const x of out) { let h = dec(x.b); if (!f.p) h = linesOf(h).map(l => { const m = /^[0-9a-fA-F]+:\s+((?:[0-9a-fA-F]{2,4} ?)+)/.exec(l); return m ? m[1] : ''; }).join(''); h = h.replace(/[^0-9a-fA-F]/g, ''); const u = new Uint8Array(Math.floor(h.length / 2)); for (let i = 0; i < u.length; i++) u[i] = parseInt(h.substr(i * 2, 2), 16); c.w(u); } return rc; }
    for (const x of out) { let b = x.b; const s = parseInt(f.s || '0', 10); if (f.l) b = b.slice(s, s + parseInt(f.l, 10)); else b = b.slice(s); c.w(f.p ? (b.reduce((t, v) => t + hex2(v), '').replace(/(.{60})/g, '$1\n') + '\n') : xxd(b, s)); }
    return rc;
  };
  C.hexdump = async (a, c) => { const { f, rest } = parse(a); const { out, rc } = await gather(c, rest, 'hexdump'); for (const x of out) c.w(f.C ? hexdump(x.b, 0, x.b.length) + '\n' : xxd(x.b, 0)); return rc; };
  C.strings = async (a, c) => {
    const { f, rest } = parse(a, 'nt'); const { out, rc } = await gather(c, rest, 'strings'); const n = parseInt(f.n || '4', 10);
    for (const x of out) c.w(joinLines(stringsOf(x.b, n).map(([o, s]) => f.t === 'x' ? o.toString(16).padStart(7) + ' ' + s : f.t === 'd' ? String(o).padStart(7) + ' ' + s : s)));
    return rc;
  };
  C.file = async (a, c) => {
    const { f, rest } = parse(a); let rc = 0; if (!rest.length) { c.e('Usage: file fichier…\n'); return 1; }
    for (const p of rest) {
      const r = norm(p), n = fs.get(r); if (!n && r !== '/') { c.w(`${p}: cannot open \`${p}' (No such file or directory)\n`); rc = 1; continue; }
      if (!n || n.t === 'd') { c.w(`${p}: directory\n`); continue; }
      let t = n.b.length ? detectType(n.b) : 'empty';
      if (t === 'ASCII text') { if (/[\u0080-\u{10FFFF}]/u.test(dec(n.b))) t = 'Unicode text, UTF-8 text'; else if (/\.csv$/.test(p)) t = 'CSV text'; }
      if (t === 'RIFF (little-endian) data, WAVE audio, Microsoft PCM, 16 bit, mono 44100 Hz') t = 'RIFF (little-endian) data, WAVE audio, Microsoft PCM, 16 bit, mono 44100 Hz';
      c.w(`${p}: ${t}\n`);
    }
    return rc;
  };
  C.exiftool = async (a, c) => {
    const { out, rc } = await gather({ ...c, in: null }, a, 'exiftool'); if (!a.length) { c.e('Usage: exiftool fichier…\n'); return 1; }
    out.forEach((x, i) => {
      if (i) c.w('========\n');
      const base = x.name; const lines = exif(x.b, basename(base)).split('\n').map(l => [l.slice(0, 20).trim(), l.slice(22)]);
      const rows = [['ExifTool Version Number', '12.57'], ['File Name', basename(base)], ['Directory', dirname(norm(base)) === cwd ? '.' : dirname(base)], ...lines.slice(1).map(([k, v]) => [k, k === 'File Size' ? v.replace(' Ko', ' kB').replace(/ o$/, ' bytes') : v])];
      c.w(rows.map(([k, v]) => k.padEnd(32) + ': ' + v).join('\n') + '\n');
    });
    return rc;
  };
  C.binwalk = async (a, c) => {
    const { f, rest } = parse(a, 'C'); if (!rest.length) { c.e('Usage: binwalk [-e] fichier\n'); return 1; }
    let rc = 0;
    for (const p of rest) {
      const r = norm(p), n = fs.get(r); if (!n || n.t === 'd') { c.e(`\nError: Unable to open file '${p}'\n`); rc = 1; continue; }
      const hits = binwalkScan(n.b);
      c.w(`\nDECIMAL       HEXADECIMAL     DESCRIPTION\n${'-'.repeat(80)}\n` + hits.map(h => String(h.o).padEnd(14) + ('0x' + h.o.toString(16).toUpperCase()).padEnd(16) + h.d).join('\n') + '\n\n');
      if (f.e || f.extract) {
        const ed = dirname(r) + '/_' + basename(r) + '.extracted';
        for (const h of hits.filter(h => h.zip)) put(ed + '/' + h.o.toString(16).toUpperCase() + '.zip', n.b.slice(h.o));
        for (const ex of await extractZips(n.b, basename(r))) put(ed + '/' + ex.name, ex.bytes);
      }
    }
    return rc;
  };
  C.unzip = async (a, c) => {
    const { f, rest } = parse(a, 'd'); const p = rest[0]; if (!p) { c.e('UnZip 6.00 — usage: unzip [-l] [-d dossier] archive.zip\n'); return 1; }
    const r = norm(p.endsWith('.zip') || fs.has(norm(p)) ? p : p + '.zip'), n = fs.get(r);
    if (!n || n.t === 'd') { c.e(`unzip:  cannot find or open ${p}, ${p}.zip or ${p}.ZIP.\n`); return 9; }
    const hits = binwalkScan(n.b).filter(h => h.zip);
    c.w(`Archive:  ${p}\n`);
    if (!hits.length) { c.e('  End-of-central-directory signature not found.  Either this file is not\n  a zipfile, or it constitutes one disk of a multi-part archive.  In the\n  latter case the central directory and zipfile comment will be found on\n  the last disk(s) of this archive.\nunzip:  cannot find zipfile directory in one of ' + p + ' or\n        ' + p + '.zip, and cannot find ' + p + '.ZIP, period.\n'); return 9; }
    if (hits[0].o > 0) c.w(`warning [${p}]:  ${hits[0].o} extra bytes at beginning or within zipfile\n  (attempting to process anyway)\n`);
    const ex = await extractZips(n.b, p);
    if (f.l) { c.w('  Length      Date    Time    Name\n---------  ---------- -----   ----\n' + ex.map(e => String(e.bytes.length).padStart(9) + '  2041-03-14 08:30   ' + e.name).join('\n') + '\n---------                     -------\n' + String(ex.reduce((s, e) => s + e.bytes.length, 0)).padStart(9) + '                     ' + ex.length + ' file' + (ex.length > 1 ? 's' : '') + '\n'); return 0; }
    const dir = f.d ? norm(f.d) : cwd;
    for (const e of ex) { if (f.p) { c.w(e.bytes); continue; } put(dir + '/' + e.name, e.bytes); c.w(`  inflating: ${(f.d ? f.d + '/' : '') + e.name}\n`); }
    return 0;
  };
  const doGunzip = async (a, c, nm) => {
    const { f, rest } = parse(a); let rc = 0;
    for (const p of rest) {
      const r = norm(p), n = fs.get(r); if (!n || n.t === 'd') { c.e(`${nm}: ${p}: No such file or directory\n`); rc = 1; continue; }
      if (!isGz(n.b)) { c.e(`gzip: ${p}: not in gzip format\n`); rc = 1; continue; }
      const out = await gunzip(n.b); if (f.c) { c.w(out); continue; }
      const nn = /\.tgz$/.test(r) ? r.replace(/\.tgz$/, '.tar') : r.replace(/\.gz$/, '');
      if (nn === r) { c.e(`gzip: ${p}: unknown suffix -- ignored\n`); rc = 1; continue; }
      put(nn, out); if (!f.k) fs.delete(r);
    }
    return rc;
  };
  C.gunzip = (a, c) => doGunzip(a, c, 'gunzip'); C.gzip = (a, c) => parse(a).f.d ? doGunzip(a, c, 'gzip') : (c.e('gzip: la compression n\'est pas gérée ici (utilise -d)\n'), 1);
  C.tar = async (a, c) => {
    if (a[0] && !a[0].startsWith('-')) a = ['-' + a[0], ...a.slice(1)];
    const { f, rest } = parse(a, 'fC'); const file = f.f; if (!file) { c.e('tar: You must specify one of the options\n'); return 2; }
    if (f.c) { c.e('tar: la création d\'archives n\'est pas gérée dans ce terminal\n'); return 2; }
    const r = norm(file), n = fs.get(r); if (!n || n.t === 'd') { c.e(`tar: ${file}: Cannot open: No such file or directory\ntar: Error is not recoverable: exiting now\n`); return 2; }
    let b = n.b; if (isGz(b)) b = await gunzip(b); else if (f.z) { c.e('tar: This does not look like a tar archive\ntar: Exiting with failure status due to previous errors\n'); return 2; }
    const ents = parseTar(b); if (!ents.length) { c.e('tar: This does not look like a tar archive\ntar: Exiting with failure status due to previous errors\n'); return 2; }
    const dir = f.C ? norm(f.C) : cwd;
    for (const e of ents) {
      const nm = e.name.replace(/^\/+/, '');
      if (f.t) { c.w(f.v ? `${e.dir ? 'drwxr-xr-x' : '-rw-r--r--'} cadet/cadet ${String(e.size).padStart(7)} 2041-03-14 08:30 ${nm}\n` : nm + '\n'); }
      else if (f.x) { if (e.dir) mkdirp(dir + '/' + nm.replace(/\/$/, '')); else put(dir + '/' + nm, e.data); if (f.v) c.w(nm + '\n'); }
    }
    return 0;
  };
  C.find = async (a, c) => {
    const { f, rest } = parse(a, 'name type'); const args = []; let start = [], i = 0;
    while (i < a.length && !a[i].startsWith('-')) start.push(a[i++]); if (!start.length) start = ['.'];
    let name = null, type = null; for (; i < a.length; i++) { if (a[i] === '-name' || a[i] === '-iname') { name = a[i + 1]; i++; if (a[i - 1] === '-iname') name = '(?i)' + name; } else if (a[i] === '-type') { type = a[++i]; } }
    const ci = name && name.startsWith('(?i)'); if (ci) name = name.slice(4); const re = name ? new RegExp(globToRe(name).source, ci ? 'i' : '') : null; let rc = 0;
    for (const s of start) {
      const r = norm(s); if (!fs.has(r) && r !== '/') { c.e(`find: '${s}': No such file or directory\n`); rc = 1; continue; }
      for (const p of walk(r)) { const n = fs.get(p) || { t: 'd' }; if (type === 'f' && n.t !== 'f') continue; if (type === 'd' && n.t !== 'd') continue; if (re && !re.test(basename(p))) continue; c.w((p === r ? s : (s === '.' ? '.' : s.replace(/\/$/, '')) + p.slice(r.length)) + '\n'); }
    }
    return rc;
  };
  function breToJs(p) { let o = ''; for (let i = 0; i < p.length; i++) { const ch = p[i]; if (ch === '\\' && i + 1 < p.length) { const n = p[++i]; if ('|(){}+?'.includes(n)) o += n; else o += '\\' + n; } else if ('|(){}+?'.includes(ch)) o += '\\' + ch; else o += ch; } return o; }
  C.grep = async (a, c) => {
    const { f, rest } = parse(a, 'emA B'.replace(/ /g, '')); let pat = f.e; if (pat === undefined) pat = rest.shift();
    if (pat === undefined) { c.e('Usage: grep [OPTION]... PATTERNS [FILE]...\n'); return 2; }
    let src = f.F ? pat.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') : (f.E || f.P ? pat : breToJs(pat)); if (f.w) src = '\\b(?:' + src + ')\\b';
    let re; try { re = new RegExp(src, (f.i ? 'i' : '') + 'g'); } catch (e) { c.e('grep: Invalid regular expression\n'); return 2; }
    let files = rest.slice(); const recursive = f.r || f.R;
    if (!files.length && recursive) files = ['.']; const expand = [];
    for (const p of files) { const r = norm(p); if (isDir(r) && recursive) { for (const q of walk(r)) if (isFile(q)) expand.push([ (p === '.' ? '' : p.replace(/\/$/, '') + '/') + q.slice(r.length + 1), fs.get(q).b ]); } else expand.push([p, null]); }
    const inputs = []; let rc = 1;
    if (!files.length) inputs.push({ name: '(standard input)', b: c.in || new Uint8Array(0) });
    else for (const [p, b] of expand) { if (b) inputs.push({ name: p, b }); else { const r = norm(p), n = fs.get(r); if (!n) { if (!f.s) c.e(`grep: ${p}: No such file or directory\n`); rc = 2; } else if (n.t === 'd') c.e(`grep: ${p}: Is a directory\n`); else inputs.push({ name: p, b: n.b }); } }
    const multi = (files.length > 1 || recursive) && !f.h || f.H; let anyMatch = false;
    for (const x of inputs) {
      const bin = hasNul(x.b) && !f.a; const text = bin ? lat(x.b) : (f.a && hasNul(x.b) ? lat(x.b) : dec(x.b)), latinMode = bin || (f.a && hasNul(x.b)); let count = 0; const outL = [];
      const L = text.split('\n'); if (L[L.length - 1] === '') L.pop();
      L.forEach((l, ln) => {
        re.lastIndex = 0; const m = re.test(l); re.lastIndex = 0; const hit = f.v ? !m : m; if (!hit) return; count++; anyMatch = true;
        if (f.l || f.c || f.q || bin) return;
        let body = l;
        if (f.o && !f.v) { const ms = l.match(re) || []; for (const s of ms) outL.push((multi ? col('35', x.name, c.tty) + ':' : '') + (f.n ? (ln + 1) + ':' : '') + s); return; }
        if (c.tty && !f.v) body = l.replace(re, s => ESC + '01;31m' + s + ESC + '0m');
        outL.push((multi ? col('35', x.name, c.tty) + col('36', ':', c.tty) : '') + (f.n ? col('32', String(ln + 1), c.tty) + ':' : '') + body);
      });
      if (f.q) { if (count) return 0; continue; }
      if (f.l) { if (count) c.w(x.name + '\n'); }
      else if (f.c) c.w((multi ? x.name + ':' : '') + count + '\n');
      else if (bin && count) c.w(`grep: ${x.name}: binary file matches\n`);
      else if (outL.length) c.w(latinMode ? unlat(outL.join('\n') + '\n') : outL.join('\n') + '\n');
    }
    return anyMatch ? 0 : (rc === 2 ? 2 : 1);
  };
  C.egrep = (a, c) => C.grep(['-E', ...a], c); C.fgrep = (a, c) => C.grep(['-F', ...a], c);

  /* --- sqlite3 --- */
  C.sqlite3 = async (a, c) => {
    const { f, rest } = parse(a); const p = rest[0]; if (!p) { c.e('Usage: sqlite3 base.db "requête;"\n'); return 1; }
    const r = norm(p), n = fs.get(r); if (!n || n.t === 'd') { c.e(`Error: unable to open database "${p}": unable to open database file\n`); return 1; }
    let db; try { db = sqliteRead(n.b); } catch (e) { c.e('Error: file is not a database\n'); return 1; }
    let sql = rest.slice(1).join(' '); if (!sql && c.in) sql = dec(c.in);
    if (!sql.trim()) { c.w('SQLite version 3.40.1\nEnter ".help" for usage hints.\n(mode interactif indisponible ici : passe la requête en argument, ex. sqlite3 ' + p + ' ".tables")\n'); return 0; }
    let rc = 0;
    const stmts = sql.split(/;\s*(?:\n|$)|\n(?=\.)/).map(x => x.trim()).filter(Boolean);
    for (let s of stmts) {
      s = s.replace(/;$/, '').trim();
      if (s === '.tables') { const t = db.master.filter(m => m.type === 'table').map(m => m.name); c.w(t.join('  ') + '\n'); continue; }
      if (s === '.schema') { c.w(db.master.map(m => m.sql + ';').join('\n') + '\n'); continue; }
      if (s.startsWith('.')) { c.e(`Error: commande inconnue ou non gérée : ${s.split(' ')[0]}\n`); rc = 1; continue; }
      const m = /^select\s+(.+?)\s+from\s+(\w+)(?:\s+where\s+(.+?))?(?:\s+limit\s+(\d+))?$/is.exec(s);
      if (!m) { c.e('Parse error : cette version gère SELECT colonnes FROM table [WHERE col = \'x\' | col LIKE \'%x%\'] [LIMIT n];\n'); rc = 1; continue; }
      try {
        const t = db.rows(m[2]); let rows = t.rows;
        if (m[3]) { const w = /^(\w+)\s*(=|!=|<>|<=|>=|<|>|like)\s*(?:'(.*)'|"(.*)"|(-?\d+(?:\.\d+)?))$/i.exec(m[3].trim()); if (!w) throw new Error('WHERE non géré : ' + m[3]); const ci = t.cols.findIndex(x => x.toLowerCase() === w[1].toLowerCase()); if (ci < 0) throw new Error('no such column: ' + w[1]); const val = w[3] ?? w[4] ?? w[5], op = w[2].toLowerCase();
          rows = rows.filter(r => { const v = r[ci]; if (op === 'like') return new RegExp('^' + String(val).replace(/[.+^${}()|\\[\]]/g, '\\$&').replace(/%/g, '.*').replace(/_/g, '.') + '$', 'i').test(String(v)); const L = w[5] !== undefined ? +v : String(v), R = w[5] !== undefined ? +val : val; return op === '=' ? L == R : op === '!=' || op === '<>' ? L != R : op === '<' ? L < R : op === '>' ? L > R : op === '<=' ? L <= R : L >= R; }); }
        if (m[4]) rows = rows.slice(0, +m[4]);
        if (/^count\(\*\)$/i.test(m[1].trim())) { c.w(rows.length + '\n'); continue; }
        const want = m[1].trim() === '*' ? t.cols : m[1].split(',').map(x => x.trim()), idx = want.map(cn => { const i = t.cols.findIndex(x => x.toLowerCase() === cn.toLowerCase()); if (i < 0) throw new Error('no such column: ' + cn); return i; });
        c.w(rows.map(r => idx.map(i => r[i] === null ? '' : r[i]).join('|')).join('\n') + (rows.length ? '\n' : ''));
      } catch (e) { c.e('Error: ' + e.message + '\n'); rc = 1; }
    }
    return rc;
  };
  C.steghide = async (a, c) => {
    const sub = a[0], f = {}, rest = [];
    for (let i = 1; i < a.length; i++) { const x = a[i]; if (['-sf', '-xf', '-cf', '-ef', '-p', '-e', '-z'].includes(x) || ['--stegofile', '--extractfile', '--passphrase'].includes(x)) { const k = x.replace(/^-+/, ''); f[{ stegofile: 'sf', extractfile: 'xf', passphrase: 'p' }[k] || k] = a[++i]; } else if (x.startsWith('-')) f[x.replace(/^-+/, '')] = true; else rest.push(x); }
    if (sub === 'embed') { c.e('steghide: l\'insertion n\'est pas disponible ici (le fichier du défi est déjà fabriqué).\n'); return 1; }
    const p = f.sf || f.cf || rest[0];
    if (sub === 'info') { if (!p) { c.e('steghide: le fichier est manquant\n'); return 1; } c.w(`"${p}":\n  format: JPEG\n  capacity: 2.1 KB\nTry to get information about embedded data ? (y/n) `); c.w('\nEnter passphrase: \n  steghide: impossible de lire sans mot de passe dans ce terminal (utilise extract -p)\n'); return 1; }
    if (sub !== 'extract') { c.e('steghide: usage : steghide extract -sf image.jpg [-p mot_de_passe] [-xf sortie]\n'); return 1; }
    if (!p) { c.e('steghide: l\'argument -sf est manquant\n'); return 1; }
    const n = fs.get(norm(p)); if (!n || n.t === 'd') { c.e(`steghide: impossible d'ouvrir le fichier "${p}".\n`); return 1; }
    const pw = f.p; if (pw === undefined) c.w('Enter passphrase: \n');
    const ref = F['coffre.jpg'], same = n.b.length === ref.length && n.b[100] === ref[100] && n.b[n.b.length - 3] === ref[ref.length - 3];
    if (same && pw === 'orbite') { const out = f.xf || 'contenu.txt'; put(norm(out), unx(D.x.steg) + '\n'); c.w(`wrote extracted data to "${out}".\n`); return 0; }
    c.e('steghide: could not extract any data with that passphrase!\n'); return 1;
  };
  C.zsteg = async (a, c) => {
    const { f, rest } = parse(a, 'bcB'); const p = rest[0]; if (!p) { c.e('Usage: zsteg [options] image.png\n'); return 1; }
    const n = fs.get(norm(p)); if (!n || n.t === 'd') { c.e(`[!] No such file or directory @ rb_sysopen - ${p}\n`); return 1; }
    if (!(n.b[0] === 0x89 && n.b[1] === 0x50)) { c.e('[!] ZSteg::Error: seuls les PNG/BMP sont pris en charge\n'); return 1; }
    try { const im = await imageData(n.b); const res = lsbScan(im.d, im.w, im.h); c.w(res.length ? res.join('\n') + '\n' : 'imagedata           .. nothing found\n'); } catch (e) { c.e('[!] ' + e.message + '\n'); return 1; } return 0;
  };
  C.zbarimg = async (a, c) => {
    const { f, rest } = parse(a); const p = rest[0]; if (!p) { c.e('Usage: zbarimg [options] <image>…\n'); return 1; }
    const n = fs.get(norm(p)); if (!n || n.t === 'd') { c.e(`zbarimg: impossible d'ouvrir ${p}\n`); return 1; }
    try { const im = await imageData(n.b), r = qrDecode(im.d, im.w, im.h); c.w('QR-Code:' + r.text + '\n'); if (!f.q) c.e('scanned 1 barcode symbols from 1 images in 0.05 seconds\n\n'); return 0; }
    catch (e) { if (!f.q) c.e('scanned 0 barcode symbols from 1 images in 0.05 seconds\n\n'); return 4; }
  };
  C.tshark = async (a, c) => {
    const { f, rest } = parse(a, 'rYz'); if (!f.r) { c.e('tshark: capture en direct impossible ici. Utilise : tshark -r capture.pcap\n'); return 1; }
    const n = fs.get(norm(f.r)); if (!n || n.t === 'd') { c.e(`tshark: The file "${f.r}" doesn't exist.\n`); return 2; }
    let pk; try { pk = pcapParse(n.b); } catch (e) { c.e(`tshark: The file "${f.r}" isn't a capture file in a format TShark understands.\n`); return 2; }
    if (f.z && /^follow,tcp,(ascii|raw),\d+$/.test(f.z)) {
      const id = +f.z.split(',')[3], segs = followStream(pk, id); if (!segs.length) { c.e('tshark: flux TCP inconnu\n'); return 1; }
      const first = pk.find(p => p.stream === id && p.payload.length);
      c.w(`\n===================================================================\nFollow: tcp,ascii\nFilter: tcp.stream eq ${id}\nNode 0: ${first.src}\nNode 1: ${first.dst}\n` + segs.map(s => String(s.t.length).padStart(1) + '\n' + (s.dir === 'c' ? '' : '\t') + s.t.replace(/\r/g, '').replace(/\n/g, s.dir === 'c' ? '\n' : '\n\t')).join('') + '\n===================================================================\n'); return 0;
    }
    const sel = pk.filter(p => !f.Y || pcapFilter(p, f.Y));
    c.w(sel.map(p => `${String(p.no).padStart(5)} ${p.t.toFixed(6).padStart(10)} ${p.src} → ${p.dst} ${p.proto} ${p.len} ${p.info}`).join('\n') + (sel.length ? '\n' : ''));
    return 0;
  };
  C.curl = async (a, c) => {
    const { f, rest } = parse(a, 'XdbHAoe'); let url = rest[0]; if (!url) { c.e('curl: try \'curl --help\' for more information\n'); return 2; }
    if (!/^[a-z]+:\/\//i.test(url)) url = 'http://' + url;
    const cookies = {}; let host = ''; try { host = new URL(url).host; } catch (e) {}
    const ck = {}; const addCk = s => String(s).split(';').forEach(p => { const i = p.indexOf('='); if (i > 0) ck[p.slice(0, i).trim()] = p.slice(i + 1).trim(); });
    if (f.b) addCk(f.b); (Array.isArray(f.H) ? f.H : (f.H ? [f.H] : [])).forEach(h => { const m = /^cookie:\s*(.*)$/i.exec(h); if (m) addCk(m[1]); });
    cookies[host] = ck;
    // curl ne regroupe pas plusieurs -H dans notre parse : on relit les arguments à la main
    for (let i = 0; i < a.length; i++) if (a[i] === '-H') { const m = /^cookie:\s*(.*)$/i.exec(a[i + 1] || ''); if (m) addCk(m[1]); }
    if (f.data !== undefined && f.d === undefined) f.d = f.data;
    let method = f.I ? 'HEAD' : (f.X || (f.d !== undefined ? 'POST' : 'GET')), form = null;
    if (f.d !== undefined) { form = new FormData(); new URLSearchParams(f.d === true ? '' : f.d).forEach((v, k) => form.append(k, v)); }
    const r = route(url, method === 'HEAD' ? 'GET' : method, form, cookies);
    if (r.status === 0) { if (/Adresse invalide/.test(r.body)) c.e(`curl: (3) URL rejected: Bad hostname\n`); else if (/Protocole/.test(r.body)) c.e(`curl: (1) Protocol not supported or disabled in libcurl\n`); else c.e(`curl: (6) Could not resolve host: ${r.host.split(':')[0]}\n`); return 6; }
    let body = r.body; const hdr = `HTTP/1.1 ${r.status} ${STATUS[r.status] || ''}\r\nServer: Werkzeug/3.0 Python/3.12\r\nContent-Type: ${r.type === 'text' ? 'text/plain' : 'text/html'}; charset=utf-8\r\nContent-Length: ${enc(body).length}\r\nConnection: close\r\n\r\n`;
    let out = (f.i || f.I || f.v ? hdr : '') + (f.I ? '' : body); if (!/\n$/.test(out) && c.tty && !f.o) out += '\n';
    if (f.o) put(norm(f.o), out); else c.w(out);
    return 0;
  };
  C.bf = async (a, c) => {
    const { out, rc } = await gather(c, a, 'bf'); for (const x of out) { try { c.w(bfRun(dec(x.b)) + '\n'); } catch (e) { c.e('bf: ' + e.message + '\n'); return 1; } } return rc;
  };
  C.display = C.eog = C.feh = C.voir = async (a, c) => {
    const p = a[0]; if (!p) { c.e('Usage: display image\n'); return 1; } const n = fs.get(norm(p)); if (!n || n.t === 'd') { c.e(`display: unable to open image '${p}': No such file or directory\n`); return 1; }
    const kind = n.b[0] === 0x89 ? 'image/png' : n.b[0] === 0xFF ? 'image/jpeg' : null; if (!kind) { c.e(`display: no decode delegate for this image format '${p}'.  (essaie « file ${p} »)\n`); return 1; }
    const img = document.createElement('img'); img.src = URL.createObjectURL(new Blob([n.b], { type: kind })); img.className = 'termimg'; img.alt = p; c.node(img); return 0;
  };
  C.spectrogram = C.audacity = async (a, c) => {
    const p = a[0]; if (!p) { c.e('Usage: spectrogram fichier.wav\n'); return 1; } const n = fs.get(norm(p)); if (!n || n.t === 'd') { c.e(`${p}: No such file or directory\n`); return 1; }
    try {
      const w = wavParse(n.b), maxHz = +(parseInt(a[1], 10) || 10000), s = spectro(w, maxHz), db = 70, cv = document.createElement('canvas'); cv.width = s.cols; cv.height = s.bins; cv.className = 'termimg';
      const x = cv.getContext('2d'), im = x.createImageData(s.cols, s.bins);
      for (let k = 0; k < s.cols; k++) for (let j = 0; j < s.bins; j++) { const v = Math.max(0, Math.min(1, (s.mag[k * s.bins + j] - (s.mx - db)) / db)), y = s.bins - 1 - j, o = (y * s.cols + k) * 4, g = Math.pow(v, 0.8) * 255; im.data[o] = g; im.data[o + 1] = g; im.data[o + 2] = g; im.data[o + 3] = 255; }
      x.putImageData(im, 0, 0); cv.style.width = '100%'; cv.style.height = 'auto'; cv.style.aspectRatio = (s.cols / (s.bins * 0.4)).toFixed(3);
      c.w(`${(w.data.length / w.sr).toFixed(1)} s · ${w.sr} Hz · axe vertical 0 → ${(maxHz / 1000).toFixed(0)} kHz (bas → haut)\n`); c.node(cv); return 0;
    } catch (e) { c.e('spectrogram: ' + e.message + '\n'); return 1; }
  };
  C.wireshark = async (a, c) => { if (a[0]) { const n = fs.get(norm(a[0])); if (n && n.t === 'f') { addVFS(basename(a[0]), n.b, 'terminal'); } } showTab('outils'); c.w('Wireshark (interface graphique) : ouverture de l\'onglet Boîte à outils › Réseau.\n'); setTimeout(() => { const b = document.querySelector('#toolTabs [data-t="reseau"]'); if (b) b.click(); }, 50); return 0; };
  C.cyberchef = async (a, c) => {
    const { f, rest } = parse(a, 'f'); const key = o => Object.keys(OPS).find(k => k.toLowerCase().replace(/[\s_-]+/g, '') === o.toLowerCase().replace(/[\s_-]+/g, ''));
    if (f.list) { c.w(Object.keys(OPS).map(k => k + (OPS[k].p ? '=<' + OPS[k].p + '>' : '')).join('\n') + '\n'); return 0; }
    if (!rest.length) { showTab('outils'); c.w('CyberChef : ouverture de l\'onglet Boîte à outils › Décodeur.\n(En ligne de commande : cyberchef [-f fichier] \'From Hex\' \'XOR=2a\' \'From Base64\'  — « cyberchef --list » pour les opérations)\n'); setTimeout(() => { const b = document.querySelector('#toolTabs [data-t="decod"]'); if (b) b.click(); }, 50); return 0; }
    let input; if (f.f) { try { input = readPath(f.f); } catch (e) { c.e(`cyberchef: ${f.f}: ${e.message}\n`); return 1; } } else if (c.in) input = c.in; else { c.e('cyberchef: pas d\'entrée (utilise -f fichier ou un pipe : cat fichier | cyberchef …)\n'); return 1; }
    const recipe = []; for (const r of rest) { const [nm, ...ar] = r.split('='); const k = key(nm); if (!k) { c.e(`cyberchef: opération inconnue : ${nm} (cyberchef --list)\n`); return 1; } recipe.push({ op: k, arg: ar.join('=') || OPS[k].d }); }
    const res = runRecipe(lat(input).replace(/\s+$/, ''), recipe); if (res.err) { c.e('cyberchef: ' + res.err + '\n'); return 1; } c.w(unlat(res.out + '\n')); return 0;
  };
  C.firefox = C.chromium = C.browser = async (a, c) => { showTab('navigateur'); if (a[0]) B.go(a[0]); c.w('Navigateur : ouverture de l\'onglet Navigateur.\n'); return 0; };
  C.reset = async (a, c) => { resetFS(); c.w('Terminal réinitialisé : les fichiers de ~/missions sont remis à neuf.\n'); return 0; };
  C.missions = async (a, c) => {
    const rows = D.challenges.map(ch => `${S.solved[ch.id] ? col('32', '✔', c.tty) : ' '} ${ch.id.padEnd(3)} ${ch.name.padEnd(28)} ${ch.category.padEnd(10)} ${ch.difficulty.padEnd(10)} ${String(ch.value).padStart(3)} pts   ${MIS.replace(HOME, '~')}/${ch.id}-${slug(ch.name)}`);
    c.w(`  ID  Nom                          Catégorie  Difficulté  Pts   Dossier\n${rows.join('\n')}\n\nScore : ${myScore()} pts · « mission ID » pour l'énoncé · « soumettre FLAG{…} » pour valider.\n`); return 0;
  };
  C.mission = async (a, c) => {
    const id = (a[0] || '').toUpperCase(); const ch = D.challenges.find(x => x.id.toUpperCase() === id); if (!ch) { c.e('mission: ID inconnu. Tape « missions ».\n'); return 1; }
    c.w(`${col('1', ch.id + ' — ' + ch.name, c.tty)}\n${ch.category} · ${ch.difficulty} · ${ch.value} pts${S.solved[ch.id] ? ' · ✔ résolu' : ''}\nDossier : ~/missions/${ch.id}-${slug(ch.name)}\n\n${mdStrip(ch.description)}\n\n` + (S.hints[ch.id] ? 'Indice : ' + mdStrip(ch.hint) + '\n' : "Indice : « mission " + ch.id + " --indice » pour l'afficher.\n"));
    if (a.includes('--indice') || a.includes('-h')) { S.hints[ch.id] = 1; save(); c.w('Indice : ' + mdStrip(ch.hint) + '\n'); }
    return 0;
  };
  C.soumettre = C.submit = C.flag = async (a, c) => {
    const v = a.join(' ').trim(); if (!v) { c.e('Usage : soumettre FLAG{…}\n'); return 1; }
    const hit = D.challenges.find(ch => checkFlag(ch, v));
    if (!hit) { c.w(col('31', 'Incorrect.', c.tty) + ' Vérifie le format et réessaie.\n'); return 1; }
    if (S.solved[hit.id]) { c.w(`Déjà validé : ${hit.id} — ${hit.name}.\n`); return 0; }
    S.solved[hit.id] = Date.now(); save(); try { renderChallenges(); renderHeader(); } catch (e) {}
    c.w(col('1;32', 'Correct !', c.tty) + ` +${hit.value} points — ${hit.id} · ${hit.name}. Score : ${myScore()} pts\n`);
    if (mod && mod.id === hit.id) { mod.done = true; c.w(col('1;32', '✔ Module terminé.', c.tty) + ' Clique sur « Quitter le module » pour revenir, ou lance-en un autre depuis l\'onglet Défis.\n'); setBar(); }
    return 0;
  };

  /* ---------- exécution d'une ligne ---------- */
  async function runPipeline(stages, c0) {
    let stdin = null, rc = 0;
    for (let i = 0; i < stages.length; i++) {
      const st = stages[i], last = i === stages.length - 1; let argv = st.argv; if (!argv.length) continue;
      const name = argv[0], chunks = []; let redirect = st.redir;
      const ctx = { in: stdin, tty: last && !redirect, w: x => chunks.push(typeof x === 'string' ? enc(x) : x), e: s => term.print(s), clear: () => term.clear(), node: el => { if (last && !redirect) term.node(el); } };
      if (st.stdinFile) { try { ctx.in = readPath(st.stdinFile); } catch (e) { term.print(`bash: ${st.stdinFile}: ${e.message}\n`); rc = 1; stdin = new Uint8Array(0); continue; } }
      const fn = C[name];
      if (!fn) { term.print(`bash: ${name}: command not found\n`); rc = 127; stdin = new Uint8Array(0); continue; }
      if (argv.includes('--help') && hlp[name]) { chunks.push(enc('Usage : ' + hlp[name] + '\n')); rc = 0; }
      else { try { rc = (await fn(argv.slice(1), ctx)) || 0; } catch (e) { term.print(`${name}: erreur interne : ${e.message}\n`); rc = 1; } }
      const out = concatAll(chunks);
      if (redirect) { const p = norm(redirect.file); if (isDir(p)) { term.print(`bash: ${redirect.file}: Is a directory\n`); rc = 1; } else { const prev = redirect.append && isFile(p) ? fs.get(p).b : new Uint8Array(0); put(p, concat(prev, out)); } stdin = new Uint8Array(0); }
      else if (last) term.printBytes(out); else stdin = out;
    }
    return rc;
  }
  const concatAll = a => { const n = a.reduce((x, y) => x + y.length, 0), u = new Uint8Array(n); let o = 0; for (const p of a) { u.set(p, o); o += p.length; } return u; };
  async function exec(line) {
    let toks; try { toks = tokenize(line); } catch (e) { term.print('bash: ' + e.message + '\n'); lastCode = 2; return; }
    // découpe en listes : ; && ||
    const lists = []; let cur = [], op = ';';
    for (const t of toks) { if (t.t === 'op' && (t.v === ';' || t.v === '&&' || t.v === '||')) { lists.push({ toks: cur, op }); cur = []; op = t.v; } else cur.push(t); }
    lists.push({ toks: cur, op });
    for (const L of lists) {
      if ((L.op === '&&' && lastCode !== 0) || (L.op === '||' && lastCode === 0)) continue;
      const stages = []; let st = { argv: [], redir: null, stdinFile: null }, bad = false;
      const flush = () => { stages.push(st); st = { argv: [], redir: null, stdinFile: null }; };
      for (let i = 0; i < L.toks.length; i++) {
        const t = L.toks[i];
        if (t.t === 'op') {
          if (t.v === '|') flush();
          else if (t.v === '>' || t.v === '>>') { const n = L.toks[++i]; if (!n || n.t !== 'w') { term.print("bash: syntax error near unexpected token `newline'\n"); bad = true; break; } st.redir = { file: n.v, append: t.v === '>>' }; }
          else if (t.v === '<') { const n = L.toks[++i]; if (!n || n.t !== 'w') { term.print("bash: syntax error near unexpected token `newline'\n"); bad = true; break; } st.stdinFile = n.v; }
        } else if (t.glob && !t.quoted) st.argv.push(...globExpand(t.v)); else st.argv.push(t.v);
      }
      if (bad) { lastCode = 2; continue; }
      if (st.argv.length || st.redir || stages.length) flush();
      if (!stages.length || stages.every(s => !s.argv.length && !s.redir)) { if (stages.length) lastCode = 0; continue; }
      lastCode = await runPipeline(stages.filter(s => s.argv.length), {});
    }
  }

  /* ---------- complétion ---------- */
  function complete(val) {
    const m = /^(.*?)(\S*)$/.exec(val), pre = m[1], word = m[2], first = !pre.trim() || /[|;&]\s*$/.test(pre);
    let cands = [];
    if (first && !word.includes('/')) cands = Object.keys(C).filter(x => x.startsWith(word) && C[x]);
    else { const slash = word.lastIndexOf('/'), dirPart = slash >= 0 ? word.slice(0, slash + 1) : '', base = word.slice(slash + 1), d = norm(dirPart || '.'); if (isDir(d)) cands = children(d).filter(x => basename(x).startsWith(base) && (base.startsWith('.') || !basename(x).startsWith('.'))).map(x => dirPart + basename(x) + (isDir(x) ? '/' : '')); }
    cands.sort(); return { pre, word, cands };
  }
  const modDir = ch => MIS + '/' + ch.id + '-' + slug(ch.name);
  function setBar() {
    const t = document.getElementById('tmod'), q = document.querySelector('[data-termquit]'), m = document.querySelector('[data-termmission]'); if (!t) return;
    t.textContent = mod ? `Module ${mod.id} · ${mod.name}${mod.done ? '  ✔ terminé' : ''}` : 'cadet@station — aucun module lancé';
    if (q) q.hidden = !mod; if (m) m.hidden = !mod;
  }
  async function launch(id) {
    const ch = D.challenges.find(x => x.id === id); if (!ch) return;
    showTab('terminal'); mod = { id: ch.id, name: ch.name, done: !!S.solved[ch.id] };
    const d = modDir(ch); if (!isDir(d)) resetFS(); OLDPWD = cwd; cwd = d; setBar();
    term.print(`\n${ESC}1;36m▶ Module ${ch.id} · ${ch.name} lancé${ESC}0m — tu es dans son dossier.\n`);
    if (TM.run) { await TM.run('mission ' + ch.id); await TM.run('ls'); }
    TM.focus();
  }
  async function quit() {
    if (!mod) return; const m = mod; mod = null; OLDPWD = cwd; cwd = MIS; setBar();
    term.print(`\n${ESC}1;33m◀ Module ${m.id} quitté${ESC}0m${m.done ? ' (terminé ✔)' : ''}. Retour dans ~/missions.\n` + (m.done ? '' : `Tu peux le relancer depuis l'onglet Défis. Indice : « mission ${m.id} --indice ».\n`));
    if (TM.run) await TM.run('pwd'); TM.focus();
  }
  const missionCmd = () => mod && TM.run && TM.run('mission ' + mod.id);
  const prompt = () => 'cadet@station:' + (cwd === HOME ? '~' : cwd.startsWith(HOME + '/') ? '~' + cwd.slice(HOME.length) : cwd) + '$ ';

  /* ---------- interface ---------- */
  const ansiHtml = s => {
    let o = '', open = false; const parts = s.split(/\x1b\[([0-9;]*)m/);
    for (let i = 0; i < parts.length; i++) {
      if (i % 2 === 0) o += esc(parts[i]);
      else { if (open) { o += '</span>'; open = false; } const codes = parts[i].split(';'); const cl = []; for (const k of codes) { if (k === '1' || k === '01') cl.push('b'); else if (k === '31') cl.push('c1'); else if (k === '32') cl.push('c2'); else if (k === '33') cl.push('c3'); else if (k === '34') cl.push('c4'); else if (k === '35') cl.push('c5'); else if (k === '36') cl.push('c6'); } if (cl.length) { o += `<span class="${cl.join(' ')}">`; open = true; } }
    }
    return o + (open ? '</span>' : '');
  };
  const banner = () => `<span class="c6 b">▌ SOS STATION ORBITALE · terminal de bord</span>
<span class="c6">──────────────────────────────────────────</span>
Session ouverte sur <span class="b">station</span> (simulé) en tant que <span class="b">cadet</span>. Tu démarres dans <span class="c4 b">~/missions</span>.
  <span class="c2">missions</span>  liste des défis      <span class="c2">mission 01</span>  énoncé      <span class="c2">soumettre FLAG{…}</span>  valider      <span class="c2">help</span>  commandes
Tout est local et fictif : aucune commande ne sort de cette page.

`;
  function init() {
    resetFS();
    const el = document.getElementById('term'); if (!el) return;
    const out = el.querySelector('.tout'), inp = el.querySelector('input'), pl = el.querySelector('.tprompt');
    const scroll = () => { const b = el.querySelector('.tbody'); b.scrollTop = b.scrollHeight; };
    const addHtml = h => { const d = document.createElement('div'); d.innerHTML = h; while (d.firstChild) out.appendChild(d.firstChild); };
    const cap = s => s.length > 60000 ? s.slice(0, 60000) + '\n[… sortie tronquée]\n' : s;
    const clean = s => s.replace(/[\x00-\x08\x0b\x0c\x0e-\x1a\x1c-\x1f\x7f]/g, '\uFFFD');
    term = {
      print: s => { addHtml(ansiHtml(cap(clean(s)))); scroll(); },
      printBytes: b => { if (b.length) { addHtml(ansiHtml(cap(clean(dec(b))))); scroll(); } },
      node: n => { out.appendChild(n); out.appendChild(document.createTextNode('\n')); scroll(); },
      clear: () => { out.innerHTML = ''; }
    };
    addHtml(banner()); setBar();
    const setPrompt = () => { pl.textContent = prompt(); };
    setPrompt();
    let busy = false;
    el.addEventListener('click', e => { if (!window.getSelection().toString()) inp.focus(); });
    inp.addEventListener('keydown', async e => {
      if (busy) { e.preventDefault(); return; }
      if (e.key === 'Enter') {
        e.preventDefault(); const line = inp.value; inp.value = ''; addHtml(`<span class="tp">${esc(prompt())}</span>${esc(line)}\n`);
        if (line.trim()) { if (hist[hist.length - 1] !== line) hist.push(line); hpos = hist.length; busy = true; try { await exec(line); } catch (err) { term.print('bash: erreur interne : ' + err.message + '\n'); } busy = false; }
        setPrompt(); scroll(); inp.focus();
      } else if (e.key === 'ArrowUp') { e.preventDefault(); if (hpos > 0) inp.value = hist[--hpos]; setTimeout(() => inp.setSelectionRange(inp.value.length, inp.value.length)); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); hpos = Math.min(hist.length, hpos + 1); inp.value = hist[hpos] || ''; }
      else if (e.key === 'Tab') {
        e.preventDefault(); const { pre, word, cands } = complete(inp.value);
        if (cands.length === 1) inp.value = pre + cands[0] + (cands[0].endsWith('/') ? '' : ' ');
        else if (cands.length > 1) { let p = cands[0]; for (const x of cands) while (!x.startsWith(p)) p = p.slice(0, -1); if (p.length > word.length) inp.value = pre + p; else { addHtml(`<span class="tp">${esc(prompt())}</span>${esc(inp.value)}\n${esc(cands.join('  '))}\n`); scroll(); } }
      } else if (e.ctrlKey && e.key.toLowerCase() === 'l') { e.preventDefault(); term.clear(); }
      else if (e.ctrlKey && e.key.toLowerCase() === 'c') { e.preventDefault(); addHtml(`<span class="tp">${esc(prompt())}</span>${esc(inp.value)}^C\n`); inp.value = ''; }
    });
    TM.run = async line => { inp.value = ''; addHtml(`<span class="tp">${esc(prompt())}</span>${esc(line)}\n`); hist.push(line); hpos = hist.length; await exec(line); setPrompt(); scroll(); return; };
    TM.focus = () => inp.focus();
  }
  return { init, resetFS, launch, quit, mission: missionCmd, run: null, focus: () => {}, _fs: () => fs, _exec: l => exec(l), _mod: () => mod };
})();
