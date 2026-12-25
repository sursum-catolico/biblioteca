// Núcleo: dicionário, correção aprendida, dúvidas e montagem do livro. Sem nada de tela.
// Vem dos scripts da biblioteca (aprender.py, confianca.py, limpar.py).
const Nucleo = (() => {
const PALAVRA = /\p{L}+/gu, LETRA = /\p{L}/u;
const cap = p => p ? p[0].toUpperCase() + p.slice(1) : p;
const miolo = p => p.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "");
const semAcento = t => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "");

// ---------- dicionário no formato do Hunspell (.aff + .dic) ----------
class Dicionario {
  constructor(aff, dic) {
    this.pal = new Map(); this.suf = new Map(); this.pre = new Map(); this.memo = new Map(); this.max = 0; this.iconv = []; this.latim = false;
    const cond = c => c === "." || !c ? null : c, res = new Map();
    for (const l of aff.split("\n")) {
      const c = l.trim().split(/\s+/);
      if (c[0] === "ICONV" && c.length === 3 && c[1].length === 1 && /\p{L}/u.test(c[1])) this.iconv.push([c[1], c[2]]);
      if ((c[0] !== "SFX" && c[0] !== "PFX") || c.length < 4 || /^[YN]$/.test(c[2]) && /^\d+$/.test(c[3])) continue;
      const tira = c[2] === "0" ? "" : c[2], [ad, cont] = c[3].split("/"), poe = ad === "0" ? "" : ad, s = c[0] === "SFX";
      const m = s ? this.suf : this.pre, e = { f: c[1], tira, cont: cont || "", re: null }, k = cond(c[4]);
      if (k) { const src = s ? k + "$" : "^" + k; try { if (!res.has(src)) res.set(src, new RegExp(src, "u")); e.re = res.get(src); } catch { continue; } }
      if (!m.has(poe)) m.set(poe, []);
      m.get(poe).push(e); if (s) this.max = Math.max(this.max, poe.length);
    }
    this.latim = this.iconv.length > 20;       // só o dicionário de latim iguala as letras com acento
    for (const l of dic.split("\n").slice(1)) {
      const [w, f = ""] = l.split(/[\t ]/)[0].trim().split("/");
      if (w) this.pal.set(w, this.pal.has(w) ? this.pal.get(w) + f : f);
    }
  }
  forma(w, quer, fundo) {
    const fl = this.pal.get(w);
    if (fl !== undefined && [...quer].every(q => fl.includes(q))) return true;
    if (fundo > 1) return false;
    for (let k = 0; k <= Math.min(this.max, w.length - 1); k++) {
      const es = this.suf.get(k ? w.slice(-k) : ""); if (!es) continue;
      const base = k ? w.slice(0, -k) : w;
      for (const e of es) {
        if (!k && !e.tira) continue;
        const r = base + e.tira; if (e.re && !e.re.test(r)) continue;
        const falta = [...quer].filter(q => !e.cont.includes(q)).join("") + e.f;
        if (fundo < 1 ? this.forma(r, falta, fundo + 1) : [...falta].every(q => this.pal.get(r)?.includes(q))) return true;
      }
    }
    return false;
  }
  tem(p) {
    let r = this.memo.get(p);
    if (r === undefined) {
      let w = p; for (const [a, b] of this.iconv) if (w.includes(a)) w = w.replaceAll(a, b);
      r = [w, cap(w)].some(x => this.forma(x, "", 0));
      for (let k = 1; !r && k <= Math.min(6, w.length - 2); k++)
        for (const e of this.pre.get(w.slice(0, k)) || []) {
          const b = e.tira + w.slice(k); if (e.re && !e.re.test(b)) continue;
          if (this.forma(b, e.f, 0)) { r = true; break; }
        }
      this.memo.set(p, r);
    }
    return r;
  }
}

// ---------- vocabulário de uma língua ----------
const VEZES = 3, FREQ = 30, FREQ_SUGESTAO = 8, NOME = 3000;
const ENCLITICO = /([áéíóú][a-zñ]*|r|ndo)(me|te|se|le|lo|la|les|los|las|nos)$/;
const TROCAS = [["t","l"],["i","l"],["c","e"],["n","u"],["h","b"],["f","s"],["f","t"],["rn","m"],["ni","m"],["in","m"],["cl","d"],["li","h"],["ii","u"],["v","y"]];
TROCAS.push(...TROCAS.map(([a, b]) => [b, a]));

function lerVocabulario(d) {
  const freq = new Map(), pares = new Map();
  for (const l of d.f.split("\n")) { const ws = l.split(" "), n = +ws[0]; for (let i = 1; i < ws.length; i++) freq.set(ws[i], n); }
  for (const l of d.p.split("\n")) { const ws = l.split(" "); for (let i = 1; i < ws.length; i++) { const m = /^(.*?)(\d+)$/.exec(ws[i]); if (m) pares.set(ws[0] + " " + m[1], +m[2]); } }
  return { freq, pares, conf: d.c, nomes: new Set(d.nomes.split(" ")), rev: new Set(d.rev.split(" ")) };
}

// [[errado, certo]] entre duas versões de uma página (comparação palavra a palavra)
function trocas(antes, depois) {
  const a = antes.split(/\s+/).filter(Boolean), b = depois.split(/\s+/).filter(Boolean), out = [];
  let i = 0, j = 0, fa = a.length, fb = b.length;
  while (i < fa && i < fb && a[i] === b[i]) i++;
  j = i;
  while (fa > i && fb > j && a[fa - 1] === b[fb - 1]) { fa--; fb--; }
  const n = fa - i, m = fb - j; if (!n && !m || n * m > 4e6) return out;
  const t = new Uint16Array((n + 1) * (m + 1)), L = m + 1;
  for (let x = n - 1; x >= 0; x--) for (let y = m - 1; y >= 0; y--)
    t[x * L + y] = a[i + x] === b[j + y] ? t[(x + 1) * L + y + 1] + 1 : Math.max(t[(x + 1) * L + y], t[x * L + y + 1]);
  let x = 0, y = 0, da = [], db = [];
  const fecha = () => { if (da.length && da.length === db.length) da.forEach((w, k) => out.push([w, db[k]])); else if (da.length === 1 && db.length === 2) out.push([da[0], db.join(" ")]); da = []; db = []; };
  while (x < n || y < m) {
    if (x < n && y < m && a[i + x] === b[j + y]) { fecha(); x++; y++; }
    else if (y >= m || x < n && t[(x + 1) * L + y] >= t[x * L + y + 1]) da.push(a[i + x++]);
    else db.push(b[j + y++]);
  }
  fecha(); return out;
}

// confusão de letras numa troca: «gaminho» → «caminho» = [g, c]. null se não é erro de letra parecida
function confusao(a, b) {
  a = (a.match(PALAVRA) || []).join(" ").toLowerCase(); b = (b.match(PALAVRA) || []).join(" ").toLowerCase();
  if (!a || !b || a === b || /\s/.test(a + b) || Math.max(a.length, b.length) < 3) return null;
  let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++;
  let x = a.length, y = b.length; while (x > i && y > i && a[x - 1] === b[y - 1]) { x--; y--; }
  const p = a.slice(i, x), q = b.slice(i, y);
  return p && q && p.length <= 2 && q.length <= 2 && semAcento(p) !== semAcento(q) ? [p, q] : null;
}

class Modelo {
  // dados: dados.json inteiro; dic: Dicionario da língua principal (ou null); extras: das outras línguas do livro
  constructor(dados, lingua, dic, extras = [], correcoes = []) {
    const v = lerVocabulario(dados[lingua] || dados.spa);
    Object.assign(this, v, { dic, extras, lingua, memo: new Map() });
    // palavrinhas de latim e francês que aparecem nas citações («et», «ut», «le»)
    this.curtas = new Set(extras.some(d => d.latim) || lingua === "lat" ? "et ut in ad ac ex ab de si ne te se me tu id is ea eo ei ob an at os re tt".split(" ") : []);
    if (lingua !== "fra" && extras.some(d => !d.latim) && dados.fra) for (const l of dados.fra.f.split("\n")) { const ws = l.split(" "); if (+ws[0] < 1500) break; for (const w of ws) if (w.length <= 2 && !/\d/.test(w)) this.curtas.add(w); }
    if (!dados[lingua]) { this.freq = new Map(); this.pares = new Map(); this.nomes = new Set(); this.rev = new Set(); }
    // confusões: as desta língua, mais as vistas nas outras (o erro é do desenho das letras, não da língua), mais as suas
    this.conf = new Map();
    const soma = (a, b, n) => this.conf.set(a + ">" + b, (this.conf.get(a + ">" + b) || 0) + n);
    for (const l in dados) for (const [a, b, n] of dados[l].c) soma(a, b, n);
    this.diretas = new Map();
    const vistas = new Set();
    for (const { onde, a, b } of correcoes) {
      const c = confusao(a, b), k = c && c.join(">") + "@" + onde;
      if (c && !vistas.has(k)) { vistas.add(k); soma(c[0], c[1], 1); }
      const x = miolo(a).toLowerCase(), y = miolo(b).toLowerCase();
      if (x.length > 2 && y && x !== y) this.diretas.set(x, y);
      for (const w of y.match(PALAVRA) || []) this.rev.add(w);
      for (const w of x.match(PALAVRA) || []) this.rev.delete(w);
    }
    this.lista = [...this.conf].map(([k, n]) => [...k.split(">"), n]);
  }
  somarLivro(textos) {       // o vocabulário do próprio livro também conta
    this.livro = new Map(); const pares = new Map();
    for (const t of textos) { let ant = ""; for (const m of t.matchAll(PALAVRA)) { const w = m[0].toLowerCase();
      this.livro.set(w, (this.livro.get(w) || 0) + 1); if (ant) pares.set(ant + " " + w, (pares.get(ant + " " + w) || 0) + 1); ant = w; } }
    for (const [w, n] of this.livro) this.freq.set(w, (this.freq.get(w) || 0) + n);
    for (const [w, n] of pares) this.pares.set(w, (this.pares.get(w) || 0) + n);
    this.memo.clear();
    const conta = re => [...this.livro].reduce((s, [w, n]) => s + (re.test(w) ? n : 0), 0), total = conta(/./) || 1;
    // acento diferencial de antes de 1971 («êle», «tôda»)
    this.antiga = this.lingua === "por" && conta(/^(êle|êles|êste|êstes|êsse|êsses|tôda|tôdas|sôbre|fôrça|êrro|côr|nêle|dêle|nêste|dêste)$/) >= 3;
    // livro com s longo (ſ), que o OCR lê como f: «efpecie», «fua»
    let n = 0; for (const [w, q] of this.livro) if (/f./.test(w) && !this.boa(w) && this.f(w) - q < 25 && this.sLongo(w, true)) n += q;
    this.longo = n >= 5 && n / total > .012; this.memo.clear();
  }
  // «efpecie» → «especie», «Santiffima» → «Santissima». No fim da palavra o s longo não existe
  sLongo(p, so) {
    const partes = p.split(/(f[fl]|f(?=.))/), oc = partes.map((x, i) => i % 2 ? (x === "f" ? ["f", "s"] : [x, "ss", "s" + x[1]]) : [x]);
    if (oc.filter(x => x.length > 1).length > 4) return null;
    let v = [""]; for (const o of oc) v = v.flatMap(a => o.map(b => a + b));
    v = v.filter(w => w !== p && (this.boa(w) || this.f(w) >= 40)).sort((a, b) => this.f(b) - this.f(a));
    if (v.length || so) return v[0] || null;
    const w = p.replace(/f(?=[tpmcqgbdnv])/g, "s").replace(/f[fl](?=[aeiouáéíóúâêô])/g, "ss"); return w !== p ? w : null;
  }
  f(w) { return this.freq.get(w) || 0; }
  par(a, b) { return this.pares.get(a + " " + b) || 0; }
  existe(p) { return this.curtas.has(p) || (this.antiga && /[êô]/.test(p) && !!this.dic?.tem(p.replace(/ê/g, "e").replace(/ô/g, "o"))) || (this.dic ? this.dic.tem(p) || p.length > 2 && this.extras.some(d => !(d.latim && this.lingua === "por" && /[áéíóúâêôãõ]/.test(p)) && d.tem(p)) : this.f(p) >= FREQ); }
  boa(p) { return this.dic ? this.dic.tem(p) : this.f(p) >= FREQ; }
  // acento de tipo errado (o OCR troca ê por é, á por à). Nunca põe nem tira acento: isso seria mexer na ortografia
  acento(p) {
    const vale = w => this.dic?.tem(w) || this.f(w) >= 8 && this.f(w) > 20 * this.f(p);
    if (this.lingua === "spa") {
      const w = p.replace(/[àâäãå]/g, "á").replace(/[èêë]/g, "é").replace(/[ìîï]/g, "í").replace(/[òôöõ]/g, "ó").replace(/[ùû]/g, "ú");
      return w !== p && vale(w) ? w : null;
    }
    if (this.lingua !== "por") return null;
    const tis = [p.replace(/[áàâä](?=o)/g, "ã"), p.replace(/[áàâä]$/, "ã"), p.replace(/[óôòö](?=es$)/, "õ"), p.replace(/[áàâä](?=es?$)/, "ã")].find(w => w !== p && vale(w));
    if (tis) return tis;
    const w = p.replace(/[éèë]/g, "ê").replace(/[óòö]/g, "ô").replace(/ä/g, "â");
    if (w === p) return null;
    if (vale(w)) return w;
    if (/[éó]i|[éó]$/.test(p)) return null;       // «idéia», «herói»: acento agudo de verdade
    // ortografia de antes de 1971: «tôda», «êste», «sôbre». O acento diferencial era sempre o circunflexo
    return !/(mente|zinh[oa]s?)$/.test(p) && this.dic?.tem(semAcento(w)) && !this.dic.tem(p) ? this.cedilha(w) : null;
  }
  cedilha(w) {
    const s = semAcento(w), c = s.replace(/c(?=[aou])/, "ç");
    return c !== s && this.f(c) > 3 * this.f(s) ? w.replace(/c(?=[aou])/, "ç") : w;
  }
  // acertos que dependem do sinal, e não só das letras: [novo, seguro?] ou null
  sinais(w, seg) {
    const L = this.lingua, por = L === "por";
    if (por && /(^|[^\p{L}])Ih(e|es|a|o|as|os)(?!\p{L})/u.test(w)) return [w.replace(/(^|[^\p{L}])Ih(?=(e|es|a|o|as|os)(?!\p{L}))/gu, "$1lh"), true];
    if (w === "&") return por ? ["a", false] : L === "spa" ? ["á", false] : null;
    if (L === "spa" && w === "à" && this.f("á") > 100) return this.boa(seg) || this.f(seg) >= FREQ ? ["á", !this.extras.some(d => d.tem(seg)) || this.boa(seg)] : null;
    if (por && /^[àÀ]$/.test(w) && /^(\p{Ll}*(?:o|os|ar|er|ir)|um|uma|seu|sua|seus|suas|que|cada|esta|este|êste)$/u.test(seg)) return [w === "à" ? "a" : "A", false];
    const m = miolo(w);
    if (/&/.test(w) && /\p{L}/u.test(w) && !/&c/.test(w)) {
      const nu = w.replace(/^[^\p{L}&]+|[^\p{L}&]+$/gu, ""), vs = [...(por ? "aãáàâ" : "aáà")].map(a => nu.replace("&", a)).filter(x => this.existe(x.toLowerCase()) && !x.includes("&"))
        .sort((a, b) => this.f(b.toLowerCase()) - this.f(a.toLowerCase()));
      if (vs.length) return [w.replace(nu, vs[0]), /\p{L}&os?$/u.test(nu) && this.f(vs[0].toLowerCase()) >= 8 && (vs.length === 1 || this.f(vs[0].toLowerCase()) > 20 * this.f(vs[1].toLowerCase()))];
    }
    return null;
  }
  candidatas(p) {
    const out = new Map();
    for (const [a, b, n] of this.lista) {
      if (n < (p.length > 4 ? 2 : 5)) continue;
      for (let i = p.indexOf(a); i >= 0; i = p.indexOf(a, i + 1)) {
        const c = p.slice(0, i) + b + p.slice(i + a.length);
        if (this.f(c) >= FREQ_SUGESTAO && this.f(c) > 20 * this.f(p)) out.set(c, Math.max(out.get(c) || 0, n));
      }
    }
    return out;
  }
  perto(p) {
    const letras = "abcdefghijlmnopqrstuvxyzáéíóúñçãõâêô", s = new Set();
    for (let i = 0; i <= p.length; i++) { if (i < p.length) s.add(p.slice(0, i) + p.slice(i + 1));
      for (const x of letras) { s.add(p.slice(0, i) + x + p.slice(i)); s.add(p.slice(0, i) + x + p.slice(i + 1)); } }
    return s;
  }
  outraPerto(p, c) { for (const w of this.perto(p)) if (w !== p && w !== c && this.f(w) >= 2 && (this.f(w) >= FREQ || this.boa(w))) return true; return false; }
  coladas(p) {
    let n = 0, c = null;
    for (let i = 1; i < p.length; i++) { const a = p.slice(0, i), b = p.slice(i);
      if (this.f(a) >= 200 && this.f(b) >= FREQ && this.par(a, b) > n) { n = this.par(a, b); c = [a, b]; } }
    return c && n >= FREQ_SUGESTAO && n > 20 * this.f(p) ? c : null;
  }
  julgar(palavra) {
    if (!this.memo.has(palavra)) this.memo.set(palavra, this._julgar(palavra));
    return this.memo.get(palavra);
  }
  _julgar(palavra) {
    const p = palavra.toLowerCase();
    if (p.length < 3 || palavra.length > 1 && palavra === palavra.toUpperCase() || this.boa(p)) return null;
    const outra = this.existe(p);                 // existe só no latim ou em outra língua do livro: no máximo sugere
    if (this.diretas.has(p)) return [recompor(palavra, this.diretas.get(p)), !outra && p.length >= 5 && this.boa(this.diretas.get(p))];
    if (this.longo && /f./.test(p)) { const l = this.sLongo(p); if (l) return [recompor(palavra, l), this.boa(l) || this.f(l) >= 40]; }
    const ac = this.acento(p);
    if (ac) return [recompor(palavra, ac), !this.rev.has(p) && palavra.slice(1) === palavra.slice(1).toLowerCase() && (this.f(ac) >= 2 || this.boa(ac)) && (this.antiga || this.lingua !== "por" || !this.boa(semAcento(ac))) && !(this.lingua === "por" && this.extras.some(d => !d.latim && d.tem(p)))];
    const cs = this.candidatas(p);
    if (cs.size) {
      const o = [...cs.keys()].sort((a, b) => this.f(b) - this.f(a)), c = o[0];
      const unica = o.length === 1 || this.f(c) > 50 * this.f(o[1]);
      const segura = !outra && unica && p.length >= 5 && cs.get(c) >= VEZES && this.f(c) >= FREQ && this.boa(c) && !this.rev.has(p)
        && palavra.slice(1) === palavra.slice(1).toLowerCase() && !this.outraPerto(p, c)
        && (palavra[0] === p[0] || c[0] === p[0] && this.f(c) >= 10 * FREQ)
        && (!this.nomes.has(c) || palavra[0] !== p[0] && this.f(c) >= NOME)
        && !(this.lingua === "spa" && ENCLITICO.test(p));
      return [recompor(palavra, c), segura];
    }
    const c = !outra && p.length >= 4 ? this.coladas(p) : null;
    if (c) return [recompor(palavra, c.join(" ")), this.par(...c) >= FREQ && !this.rev.has(p) && palavra === p && this.boa(c[0]) && this.boa(c[1])
      && p.length >= 5 && this.f(p) <= 3 && !this.outraPerto(p, "")];
    return null;
  }
  // [[início, fim, palavra, correção, segura?]] no texto de uma página
  pagina(texto) {
    const ms = [...texto.matchAll(PALAVRA)], out = [];
    ms.forEach((m, i) => {
      const p = m[0], j = this.julgar(p), ini = m.index, fim = ini + p.length;
      if (!j) { const c = this.noContexto(ms, i); if (c) out.push([ini, fim, p, c, false]); return; }
      let [c, segura] = j;
      const antes = texto.slice(Math.max(0, ini - 1), ini), depois = texto.slice(fim, fim + 2);
      if (depois[0] === "-" || /[-=—]\s*$/.test(texto.slice(Math.max(0, ini - 4), ini))) return;   // palavra cortada na linha
      segura = segura && /^($|\s|[.,;:?!)»”"](\s|$))/.test(depois) && (!antes || " \n(«“\"¿¡".includes(antes));
      const viz = [...ms.slice(Math.max(0, i - 4), i), ...ms.slice(i + 1, i + 5)].map(x => x[0].toLowerCase());
      const ok = viz.filter(v => this.boa(v) || this.longo && /f./.test(v) && this.sLongo(v)).length;
      segura = segura && ok >= .75 * Math.max(4, viz.length);
      if (ok < .75 * viz.length) {
        const a = i ? ms[i - 1][0].toLowerCase() : "", s = i + 1 < ms.length ? ms[i + 1][0].toLowerCase() : "";
        const par = w => { const x = w.split(" "); return this.par(a, x[0]) + this.par(x.at(-1), s); };
        if (par(c.toLowerCase()) <= Math.max(1, 5 * par(p.toLowerCase()))) return;
      }
      out.push([ini, fim, p, c, segura]);
    });
    return out;
  }
  noContexto(ms, i) {        // palavra que existe, mas não naquele lugar («el» por «et»)
    const p = ms[i][0].toLowerCase();
    if (p.length > 3 || i < 1 || i > ms.length - 2) return null;
    const a = ms[i - 1][0].toLowerCase(), s = ms[i + 1][0].toLowerCase();
    if (this.par(a, p) > 1 || this.par(p, s) > 1) return null;
    for (const [x, y, n] of this.lista) if (n >= VEZES && p.includes(x)) {
      const c = p.replace(x, y);
      if (this.f(c) >= 200 && Math.min(this.par(a, c), this.par(c, s)) >= 2 && this.par(a, c) + this.par(c, s) >= 8) return recompor(ms[i][0], c);
    }
    return null;
  }
  parecida(m) {              // rara e, trocando letras parecidas, vira palavra comum
    if (m.length < 2 || !/^\p{L}+$/u.test(m)) return null;
    const alvo = Math.max(m.length > 2 ? 25 : 2000, 60 * this.f(m));
    let melhor = null;
    for (const [a, b] of TROCAS) for (let i = m.indexOf(a); i >= 0; i = m.indexOf(a, i + 1)) {
      const c = m.slice(0, i) + b + m.slice(i + a.length);
      if (this.f(c) >= alvo && (!melhor || this.f(c) > this.f(melhor))) melhor = c;
    }
    return melhor;
  }
  sugerir(p) {               // para a revisão: palavras conhecidas a uma letra de distância
    const m = miolo(p).toLowerCase(); if (m.length < 3 || m.length > 24 || !/^\p{L}+$/u.test(m)) return [];
    const c = [...this.perto(m)].filter(w => w !== m && semAcento(w.replace(/ñ/g, "nh")) !== semAcento(m) && this.f(w) >= FREQ_SUGESTAO && this.existe(w)).sort((a, b) => this.f(b) - this.f(a)).slice(0, 3);
    return c.map(w => p.replace(miolo(p), recompor(miolo(p), w)));
  }
  // 0 = sem dúvida; 1 = leitura incerta; 2 = letras provavelmente trocadas; 4 = palavra fora do dicionário
  motivo(palavra, conf, cortada) {
    const m = miolo(palavra); if (!m) return 0;
    if (/\p{L}&|&\p{L}/u.test(palavra) && !/&c/.test(palavra)) return 2;
    if (/\p{L}\d|\d\p{L}/u.test(m) && !/^\d+[ªºao.]*$/.test(m)) return 2;
    if (/\p{Ll}\p{Lu}/u.test(m) || /\p{Ll}[;:!?|{}\[\]»+*=]\p{Ll}/u.test(m)) return 2;
    const p = m.toLowerCase(), f = this.f(p), so = /^\p{L}+$/u.test(m);
    if (cortada) return conf < 40 ? 1 : 0;
    if (/^\p{L}{1,4}\.$/u.test(palavra) && conf >= 75 && !this.parecida(p)) return 0;      // abreviatura: «pp.», «Cfr.»
    const conhecida = so && this.existe(p);
    if (conf < (conhecida && f >= 5 ? 35 : f >= 5 && so ? 45 : 65)) return 1;
    if (so && !conhecida && f < 25 && m !== m.toUpperCase() && m.length > 3 && /^\p{Lu}/u.test(m) && [...this.perto(p)].some(x => this.f(x) >= 300 && this.boa(x))) return 2;
    if (conhecida && !this.boa(p) && f < 25 && this.parecida(p)) return 2;
    if (so && !conhecida && m !== m.toUpperCase()) {
      if (this.parecida(p)) return 2;
      const l = this.livro?.get(p) || 0;
      if ((m.length < 4 ? f - l < 400 : l <= 2 && f - l < 25) && (conf < 85 || !/^\p{Lu}/u.test(m))) return 4;
    }
    return 0;
  }
}
function recompor(palavra, certa) {
  if (palavra.length > 1 && palavra === palavra.toUpperCase()) return certa.toUpperCase();
  return palavra[0] !== palavra[0].toLowerCase() ? cap(certa) : certa;
}

// ---------- do resultado do Tesseract (tsv) à página ----------
// palavras: [texto, nota, x, y, larg, alt, bloco.parágrafo, linha], posições em milésimos da página
function lerTsv(tsv) {
  let L = 1, A = 1; const out = [];
  for (const l of tsv.split("\n")) {
    const c = l.split("\t");
    if (c[0] === "1") { L = +c[8] || 1; A = +c[9] || 1; }
    if (c.length < 12 || c[0] !== "5" || !c[11].trim()) continue;
    const [x, y, w, h] = c.slice(6, 10).map(Number), k = v => Math.round(1000 * v);
    out.push([c[11].trim(), Math.round(+c[10]), k(x / L), k(y / A), k(w / L), k(h / A), c[2] + "." + c[3], +c[4]]);
  }
  return out;
}
// linha feita só de sujeira: nada legível, nota baixa
function tirarSujeira(ws, mod) {
  const fica = [], fora = [];
  for (let i = 0; i < ws.length;) {
    let j = i; while (j < ws.length && ws[j][6] === ws[i][6] && ws[j][7] === ws[i][7]) j++;
    const l = ws.slice(i, j), media = l.reduce((s, w) => s + w[1], 0) / l.length;
    const legivel = l.some(w => { const m = miolo(w[0]).toLowerCase(); return m.length >= 3 && w[1] >= 30 && (mod.existe(m) || mod.f(m) >= 20) || m.length >= 5 || w[1] >= 85 && m; });
    if (!legivel && media < 60 && !l.some(w => /^\W*\d+\W*$/.test(w[0]))) fora.push(l.map(w => w[0]).join(" ")); else fica.push(...l);
    i = j;
  }
  return [fica, fora];
}
function textoDe(ws) {       // texto e a posição de cada palavra nele
  let t = ""; const pos = [];
  ws.forEach((w, i) => { if (i) t += w[6] !== ws[i - 1][6] ? "\n\n" : w[7] !== ws[i - 1][7] ? "\n" : " "; pos.push(t.length); t += w[0]; });
  return [t, pos];
}
function distancia(a, b) {
  let v = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) { const n = [i]; for (let j = 1; j <= b.length; j++) n[j] = Math.min(n[j - 1] + 1, v[j] + 1, v[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)); v = n; }
  return v[b.length];
}
function conferir(w, m, sug, segunda, mod, fixa) {
  if (fixa || !segunda.length) return { m };
  const cy = w[3] + w[5] / 2;
  const b = segunda.find(x => Math.min(w[2] + w[4], x[2] + x[4]) - Math.max(w[2], x[2]) > .6 * Math.max(w[4], x[4]) && cy > x[3] && cy < x[3] + x[5]);
  if (!b) return { m };
  const A = miolo(w[0]), B = miolo(b[0]), a = A.toLowerCase(), z = B.toLowerCase(); if (!A || !B) return { m };
  const sabe = p => mod.boa(p) || mod.f(p) >= (p.length < 4 ? 400 : 25);
  if (A === B) {
    if (!m || m === 2 || m === 3) return { m };
    if (sabe(a)) return { m: 0 };
    // as duas leram igual, mas não é palavra conhecida: nome próprio, ou palavra com letra comida («uede»)
    const perto = /^\p{L}+$/u.test(a) && [...mod.perto(a)].some(x => x !== a && mod.f(x) >= (/^\p{Lu}/u.test(A) ? 60 : 8) && mod.boa(x));
    return { m: Math.min(w[1], b[1]) >= 80 && A.length > 3 && !perto && /^\p{L}+$/u.test(A) ? 0 : m };
  }
  if (a === z) return { m };
  if (!m) return b[1] > w[1] && b[1] >= 80 && w[1] < 96 && sabe(z) && distancia(a, z) <= 2 && !/\d/.test(B) ? { m: 5, sug: w[0].replace(A, B) } : { m };
  if (!sabe(z) || distancia(a, z) > 3) return { m };
  const troca = w[0].replace(A, B);
  if (!sabe(a) && mod.boa(z) && b[1] >= 75 && z.length > 2 && distancia(a, z) <= 2 && /^\p{L}+$/u.test(B) && !a.endsWith(z) && !a.startsWith(z) && (!sug || sug === troca)) return { m: 0, troca };
  return { m, sug: sug || troca };
}
// página pronta: texto já com as trocas seguras, dúvidas d = [palavra, anterior, seguinte, motivo, x, y, l, a, sugestão] e autos = [de, para, x, y, l, a]
// segunda = a mesma página lida outra vez, em outro tamanho: quando as duas leituras concordam, a dúvida cai
function analisar(palavras, mod, segunda = []) {
  let [ws, sujeira] = tirarSujeira(palavras, mod);
  ws = ws.map(w => [...w]);
  const sug = new Map(), autos = [], tocadas = new Set();
  ws.forEach((w, i) => {
    const s = ws[i + 1], fimLinha = s && s[7] !== w[7];
    // hífen do fim da linha lido como travessão: «debe—/rá»
    if (fimLinha && /\p{L}[—–=¬]$/u.test(w[0]) && /^\p{Ll}/u.test(s[0])) {
      const j = miolo(w[0].slice(0, -1) + s[0]).toLowerCase();
      if (mod.existe(j) || mod.f(j) >= 5 || !mod.existe(miolo(w[0]).toLowerCase())) w[0] = w[0].slice(0, -1) + "-";
    }
    const c = mod.sinais(w[0], s ? miolo(s[0]).toLowerCase() : "");
    if (c && c[1]) { autos.push([w[0], c[0], ...w.slice(2, 6), i]); w[0] = c[0]; tocadas.add(i); } else if (c) sug.set(i, c[0]);
  });
  const [t, pos] = textoDe(ws);
  let k = 0; const mexer = new Map();
  for (const [ini, fim, p, c, segura] of mod.pagina(t)) {
    while (k + 1 < pos.length && pos[k + 1] <= ini) k++;
    if (!mexer.has(k)) mexer.set(k, []);
    mexer.get(k).push([ini - pos[k], fim - pos[k], c, segura]);
  }
  const aplicar = (s, xs) => [...xs].reverse().reduce((s, [i, f, c]) => s.slice(0, i) + c + s.slice(f), s);
  for (const [i, xs] of mexer) {
    const certas = xs.filter(x => x[3]), de = ws[i][0];
    if (xs.length === certas.length) { ws[i][0] = aplicar(de, xs); autos.push([de, ws[i][0], ...ws[i].slice(2, 6), i]); tocadas.add(i); }
    else sug.set(i, aplicar(de, xs));
  }
  const d = [], n = ws.length;
  ws.forEach((w, i) => {
    const cortada = /-$/.test(w[0]) || i > 0 && /[-¬]$/.test(ws[i - 1][0]) && ws[i - 1][7] !== w[7];
    let inteira = 0;
    if (/\p{L}-$/u.test(w[0]) && ws[i + 1] && /^\p{Ll}/u.test(ws[i + 1][0])) {     // julga a palavra cortada inteira
      const j = miolo(w[0].slice(0, -1) + ws[i + 1][0]).toLowerCase();
      if (/^\p{L}+$/u.test(j) && !mod.existe(j) && mod.f(j) < 5 && Math.min(w[1], ws[i + 1][1]) < 92) inteira = 4;
    }
    let m = tocadas.has(i) ? 0 : sug.has(i) ? 3 : mod.motivo(w[0], w[1], cortada) || inteira;
    const c = conferir(w, m, sug.get(i), segunda, mod, tocadas.has(i) || cortada);
    if (c.troca) { autos.push([w[0], c.troca, ...w.slice(2, 6), i]); w[0] = c.troca; }
    m = c.m; if (c.sug) sug.set(i, c.sug);
    if (m) d.push([w[0], i ? ws[i - 1][0] : "", i + 1 < n ? ws[i + 1][0] : "", m, ...w.slice(2, 6), sug.get(i) || ""]);
  });
  // as vizinhas podem ter mudado depois de anotadas
  { let k = 0; ws.forEach((w, i) => { if (d[k] && d[k][4] === w[2] && d[k][5] === w[3] && d[k][0] === w[0]) { d[k][1] = i ? ws[i - 1][0] : ""; d[k][2] = i + 1 < n ? ws[i + 1][0] : ""; k++; } }); }
  autos.sort((a, b) => a[6] - b[6]);
  return { texto: textoDe(ws)[0], d, autos, sujeira, conf: n ? Math.round(ws.reduce((s, w) => s + w[1], 0) / n) : 0, n };
}

// ---------- páginas -> livro (limpar.py) ----------
const NUM_PAGINA = /^[^\p{L}\p{N}]*(\d{1,4}|[ivxlcdmIVXLCDM]{1,7})[^\p{L}\p{N}]*$/u;
const B = "(?![\\p{L}\\p{N}_])", MAIOR = "(LIBRO|TRATADO|PARTE|LIVRO|BOOK|PART|SECCI[OÓ]N)" + B;
const CAPIT = "(CAP[IÍ]TULO|CAP\\.|CHAPTER|CAPITOLO|LECCI[OÓ]N|PL[AÁ]TICA|DISCURSO)" + B;
const TIT = new RegExp("^(?:" + MAIOR + "|" + CAPIT + ")", "u"), reM = new RegExp("^" + MAIOR, "iu"), reC = new RegExp("^" + CAPIT, "iu");
const SUBST = [["ﬁ","fi"],["ﬂ","fl"],["ﬀ","ff"],["ﬃ","ffi"],["ﬄ","ffl"],["ſ","s"],["¬","-"],["—-","—"],["--","—"]];
const FIM = '.!?:;»"”)]…';
const manual = l => l.trimStart().startsWith("#");
const upper = s => s === s.toUpperCase() && s !== s.toLowerCase();
const norm = l => semAcento(l.toLowerCase()).replace(/[^\p{L}]+/gu, "");
const C_CAP = /^(\d{1,4}\s+)?(TRATADO|LIBRO|PARTE)\s+[A-ZÁÉÍÓÚÑ0-9IVXL]+\s*[,.]+[\s.,]*CAP[,.]\s*[\p{L}\p{N}_]{1,7}[\s.,:;*'\-—]*/u;
const C_PARTE = /^(\d{1,4}\s+)?PARTE\s+[IVXl1]{1,4}\s*[.,]*$/;
function maiusculo(p) { const l = [...p].filter(c => LETRA.test(c)); return l.length && l.filter(c => c !== c.toLowerCase()).length / l.length > .7; }
function tirarCorrente(l) {
  const s = l.replace(/^[ '"‘’|*-]+|[ '"‘’|*-]+$/g, "");
  if (manual(l)) return l; if (C_PARTE.test(s)) return null;
  const m = C_CAP.exec(s); return m ? s.slice(m[0].length).replace(/^[ ,.|]+/, "") || null : l;
}
function removerCabecalhos(pags, minimo) {
  const bl = pags.map(t => t.replace(/^(#{1,3} .*)$/gm, "\n$1\n").trim().split(/\n\s*\n/).map(b => b.trim()).filter(Boolean));
  const cont = new Map();
  for (const b of bl) {
    const borda = b.length ? [...b[0].split("\n").slice(0, 2), ...b.at(-1).split("\n").slice(-2)] : [];
    for (const v of new Set(borda.filter(l => l.length < 90).map(norm))) if (v.length >= 4) cont.set(v, (cont.get(v) || 0) + 1);
  }
  const titulo = s => TIT.test(s) && upper(s.split(/\s+/)[0]);
  const fora = l => { const s = l.trim(); if (manual(s)) return false; if (s && titulo(s)) return false;
    return !s || NUM_PAGINA.test(s) || s.length < 90 && (cont.get(norm(s)) || 0) >= minimo; };
  const comNumero = l => { const s = l.replace(/^[ |\\'"“”)+]+|[ |\\'"“”)+]+$/g, "");
    if (s.length > 80 || manual(s) || TIT.test(s)) return false;
    return (/^\S{0,3}\d\S{0,3}\s*[—–-]+\s*\D{4,}$/.test(s) || /^\D{4,}?\s*[—–.-]+\s*\d[\d,\]]{0,3}$/.test(s)) && maiusculo(s); };
  return bl.map(b => {
    b = b.map(x => x.split("\n").map(tirarCorrente).filter(l => l !== null && !comNumero(l)).join("\n")).filter(x => x.trim());
    const plano = b.flatMap((x, i) => x.split("\n").map(l => [i, l])); let ini = 0, fim = plano.length;
    while (ini < Math.min(3, fim) && fora(plano[ini][1])) ini++;
    while (fim > Math.max(ini, plano.length - 2) && fora(plano[fim - 1][1])) fim--;
    const novos = new Map(); for (const [i, l] of plano.slice(ini, fim)) novos.set(i, [...(novos.get(i) || []), l]);
    return [...novos.values()].map(x => x.join("\n")).filter(x => x.trim());
  });
}
function juntarLinhas(t) {
  let o = "";
  for (const l of t.split("\n").map(x => x.trim()).filter(Boolean)) o = !o ? l : o.endsWith("-") && /^\p{Ll}/u.test(l) ? o.slice(0, -1) + l : o + " " + l;
  return o;
}
function nivelTitulo(p) { if (p.length > 120) return null; const u = upper(p.split(/\s+/)[0] || ""); return reM.test(p) && u ? "#" : reC.test(p) && u ? "##" : null; }
function continua(a, s) {
  if (manual(s) || manual(a) || nivelTitulo(s.split("\n")[0]) || nivelTitulo(a)) return false;
  return a && !FIM.includes(a.at(-1)) && (/^\p{Ll}/u.test(s) || a.endsWith("-"));
}
function corrigir(p) {
  for (const [a, b] of SUBST) p = p.replaceAll(a, b);
  return p.replace(/\s+([,.;:!?)\]])/g, "$1").replace(/([¿¡(\[«])\s+/g, "$1").replace(/\s+»/g, "»").replace(/ {2,}/g, " ").trim();
}
// textos das páginas que entram no livro -> [{n: 0|1|2, t}]  (n = nível do título, 0 = parágrafo)
function montar(textos) {
  const pars = [];
  for (const b of removerCabecalhos(textos, textos.length >= 20 ? 3 : 2)) b.forEach((x, i) => {
    let p = juntarLinhas(x);
    const antes = pars.at(-2), min = /^\p{Ll}/u.test(p);
    // uma nota de rodapé no meio de uma palavra cortada: «es-» / (1) nota… / «piritual»
    if (min && antes && !manual(antes) && !nivelTitulo(antes)) {
      if (antes.endsWith("-") && !pars.at(-1).endsWith("-")) { pars[pars.length - 2] = antes.slice(0, -1) + p; return; }
      if (/^[(\[]\d{1,3}[)\]]/.test(pars.at(-1)) && !FIM.includes(antes.at(-1)) && !antes.endsWith("-")) { pars[pars.length - 2] = antes + " " + p; return; }
    }
    if (pars.length && (!i || min) && continua(pars.at(-1), p)) { const a = pars.pop(); p = a.endsWith("-") ? a.slice(0, -1) + p : a + " " + p; }
    pars.push(p);
  });
  const out = [];
  for (let i = 0; i < pars.length; i++) {
    if (manual(pars[i])) { const m = /^(#+)\s*(.*)$/s.exec(pars[i].trim()); out.push({ n: Math.min(2, m[1].length), t: m[2] }); continue; }
    let p = corrigir(pars[i]);
    const m = /^C\p{L}{4,8}(?=\s+[IVXLC1l]{1,4}\.?(\s+[A-ZÁÉÍÓÚÂÊÔÃÕÇ—-]|\s*$))/u.exec(p);
    if (m) p = "CAPÍTULO" + p.slice(m[0].length);
    const nv = nivelTitulo(p);
    if (nv) {
      if (i + 1 < pars.length) { const x = corrigir(pars[i + 1]);
        if (x.length < 160 && maiusculo(x) && !nivelTitulo(x) && !manual(x)) { p = p.replace(/\.+$/, "") + " — " + x.replace(/\.+$/, ""); i++; } }
      p = p.replace(/^(\S+\s+)([IVXLCDM1l]+)(?=[.\s]|$)/, (_, a, b) => a + b.replace(/[1l]/g, "I"));
      p = p.replace(/^(\S+ [IVXLCDM]+)\.? +(?=[\p{L}])/u, "$1 — ");
      out.push({ n: nv.length, t: p });
    } else if (p) out.push({ n: 0, t: p });
  }
  return out;
}
return { Dicionario, Modelo, trocas, confusao, miolo, lerTsv, analisar, montar, textoDe, recompor };
})();
if (typeof module !== "undefined") module.exports = Nucleo;
