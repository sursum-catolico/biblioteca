"use strict";
const $ = id => document.getElementById(id), CDN = "https://cdn.jsdelivr.net/npm/";
const PDFV = CDN + "pdfjs-dist@5.7.284/", TV = "6.0.1", TC = "6.1.2";
const DICS = { spa: "dictionary-es@4.0.0", por: "dictionary-pt@4.0.0", eng: "dictionary-en@4.0.0", fra: "dictionary-fr@3.0.0", ita: "dictionary-it@2.0.0", deu: "dictionary-de@3.0.0", lat: "dictionary-la@2.0.0" };
const NOMES = { spa: "espanhol", por: "português", eng: "inglês", fra: "francês", ita: "italiano", deu: "alemão", lat: "latim" };
const HTML_LANG = { spa: "es", por: "pt-BR", eng: "en", fra: "fr", ita: "it", deu: "de", lat: "la" };
const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const espera = ms => new Promise(r => setTimeout(r, ms));

// ---------- guarda tudo no navegador ----------
const BD = new Promise((ok, erro) => { const r = indexedDB.open("ocr-livros", 1);
  r.onupgradeneeded = () => { const d = r.result; d.createObjectStore("livros", { keyPath: "id" }); d.createObjectStore("pdfs"); d.createObjectStore("paginas", { keyPath: ["livro", "n"] }); d.createObjectStore("aprendido", { keyPath: "id" }); d.createObjectStore("arquivos"); };
  r.onsuccess = () => ok(r.result); r.onerror = () => erro(r.error); });
async function bd(loja, f, modo = "readonly") { const d = await BD; return new Promise((ok, erro) => { const t = d.transaction(loja, modo), q = f(t.objectStore(loja)); t.oncomplete = () => ok(q?.result); t.onerror = t.onabort = () => erro(t.error); }); }
const ler = (l, k) => bd(l, s => s.get(k)), todos = (l, k) => bd(l, s => s.getAll(k)), por = (l, v, k) => bd(l, s => k === undefined ? s.put(v) : s.put(v, k), "readwrite"), tira = (l, k) => bd(l, s => s.delete(k), "readwrite");
const doLivro = id => IDBKeyRange.bound([id, 0], [id, 1e9]);

// ---------- peças que vêm da internet (e ficam guardadas) ----------
const script = src => new Promise((ok, erro) => { const s = document.createElement("script"); s.src = src; s.onload = ok; s.onerror = () => erro(new Error("Sem internet para baixar o leitor. Conecte-se e tente de novo.")); document.head.append(s); });
const uma = f => { let p; return () => p ??= f().catch(e => { p = undefined; throw e; }); };
const pdfjs = uma(async () => { const m = await import(PDFV + "legacy/build/pdf.min.mjs"); m.GlobalWorkerOptions.workerSrc = PDFV + "legacy/build/pdf.worker.min.mjs"; return m; });
const tesseract = uma(async () => { await script(CDN + `tesseract.js@${TV}/dist/tesseract.min.js`); return window.Tesseract; });
const zip = uma(async () => { await script(CDN + "jszip@3.10.1/dist/jszip.min.js"); return window.JSZip; });
const dados = uma(async () => { const b = Uint8Array.from(atob($("dados").textContent.trim()), c => c.charCodeAt(0)); return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).json(); });
async function arquivo(url) {
  let t = await ler("arquivos", url); if (t) return t;
  const r = await fetch(url); if (!r.ok) throw new Error("Não deu para baixar o dicionário."); t = await r.text(); await por("arquivos", t, url); return t;
}
const dics = {};
function dicionario(l) { return dics[l] ??= (async () => new Nucleo.Dicionario(...await Promise.all(["aff", "dic"].map(x => arquivo(CDN + DICS[l] + "/index." + x)))))().catch(e => { delete dics[l]; throw e; }); }
async function modeloDe(livro) {
  const extras = [...new Set([...(livro.latim || livro.lang === "por" ? ["lat"] : []), ...(livro.lang === "por" ? ["fra"] : [])])].filter(l => l !== livro.lang);
  const cs = (await todos("aprendido")).flatMap(a => a.t.map(([x, y]) => ({ onde: a.id, a: x, b: y, l: a.l })));
  return new Nucleo.Modelo(await dados(), livro.lang, await dicionario(livro.lang), await Promise.all(extras.map(dicionario)), cs);
}

// ---------- PDF -> imagem ----------
const docs = new Map();
async function abrirPdf(id) {
  if (!docs.has(id)) docs.set(id, (async () => { const lib = await pdfjs(), b = await ler("pdfs", id);
    return lib.getDocument({ data: new Uint8Array(await b.arrayBuffer()), wasmUrl: PDFV + "wasm/", cMapUrl: PDFV + "cmaps/", cMapPacked: true, standardFontDataUrl: PDFV + "standard_fonts/" }).promise; })());
  try { return await docs.get(id); } catch (e) { docs.delete(id); throw new Error(e?.name === "PasswordException" ? "Este PDF tem senha. Tire a senha e ponha de novo." : e?.name === "InvalidPDFException" ? "Este arquivo não abre como PDF." : e.message); }
}
let vez = Promise.resolve();
const emFila = f => vez = vez.then(f, f);
// lado: 0 = folha inteira, 1 = metade esquerda, 2 = metade direita. alvo = largura em pixels da página do livro (ou 0 = 300 dpi)
function desenhar(id, folha, lado, alvo = 0) { return emFila(async () => {
  const pg = await (await abrirPdf(id)).getPage(folha), v = pg.getViewport({ scale: 1 }), partes = lado ? 2 : 1, larg = v.width / partes;
  let e = alvo ? alvo / larg : 300 / 72; if (!alvo) { const maior = Math.max(larg, v.height); e = Math.min(3700, Math.max(2200, maior * e)) / maior; }
  const vp = pg.getViewport({ scale: e, offsetX: lado === 2 ? -v.width * e / 2 : 0 }), c = document.createElement("canvas");
  c.width = Math.round(larg * e); c.height = Math.round(v.height * e);
  const g = c.getContext("2d", { alpha: false }); g.fillStyle = "#fff"; g.fillRect(0, 0, c.width, c.height);
  await pg.render({ canvasContext: g, canvas: null, viewport: vp, intent: "print" }).promise;   // "print": continua mesmo com a aba escondida
  pg.cleanup(); return c;
}); }
const blob = (c, t = "image/png", q) => new Promise((ok, erro) => c.toBlob(b => b ? ok(b) : erro(new Error("Faltou memória para abrir a página.")), t, q));
function suavizar(c) {          // a segunda leitura vê a página maior e levemente desfocada: erra em lugares diferentes
  const n = document.createElement("canvas"); n.width = Math.round(c.width * 1.33); n.height = Math.round(c.height * 1.33);
  const g = n.getContext("2d", { alpha: false }); g.filter = "blur(1.1px)"; g.imageSmoothingQuality = "high"; g.drawImage(c, 0, 0, n.width, n.height); return n;
}

// ---------- fila de leitura ----------
let livros = [], rodando = false; const parar = new Set();
async function leitor(langs) {
  const T = await tesseract();
  const w = await T.createWorker(langs, 1, { workerPath: CDN + `tesseract.js@${TV}/dist/worker.min.js`, corePath: CDN + `tesseract.js-core@${TC}`, logger: () => {}, errorHandler: () => {} });
  await w.setParameters({ tessedit_pageseg_mode: "3", user_defined_dpi: "300" }); return w;
}
const reconhecer = async (w, c) => (await w.recognize(await blob(c), {}, { tsv: true, text: false })).data.tsv;
const salvarLivro = l => { mostrarLivros(); return por("livros", l); };

async function andar() {
  if (rodando) return; rodando = true;
  try { let l; while ((l = livros.find(x => x.estado === "fila"))) {
    l.estado = "lendo"; l.erro = ""; mostrarLivros();
    try { await lerLivro(l); } catch (e) {
      if (!parar.has(l.id)) { console.error(e); l.estado = "erro"; l.erro = /fetch|import|network|NetworkError/i.test(e?.message || e) ? "Sem internet para baixar as peças do leitor. Conecte-se e tente de novo." : e?.message || String(e); }
    }
    docs.get(l.id)?.then(d => d.loadingTask?.destroy?.(), () => {}); docs.delete(l.id);
    if (parar.has(l.id)) { parar.delete(l.id); continue; }
    await salvarLivro(l);
  } } finally { rodando = false; }
}
async function descobrirIdioma(l, doc) {
  const D = await dados(), voc = {}; for (const k in D) { const m = voc[k] = new Map(); for (const x of D[k].f.split("\n", 900)) { const ws = x.split(" "); for (let i = 1; i < ws.length; i++) m.set(ws[i], +ws[0]); } }
  let t = "";
  for (const f of [.3, .5, .7]) { const c = await (await doc.getPage(Math.max(1, Math.round(doc.numPages * f)))).getTextContent(); t += " " + c.items.map(i => i.str).join(" "); }
  let ws = t.toLowerCase().match(/\p{L}+/gu) || [];
  if (ws.length < 150) { const w = await leitor(["spa"]); try { for (const f of [.4, .6]) { const n = Math.max(1, Math.round(doc.numPages * f)); ws = ws.concat(Nucleo.lerTsv(await reconhecer(w, await desenhar(l.id, n, 0))).map(x => Nucleo.miolo(x[0]).toLowerCase())); } } finally { await w.terminate(); } }
  let melhor = ["spa", -Infinity];
  for (const k in voc) { const s = ws.reduce((s, w) => s + Math.log((voc[k].get(w) || 0) + 1), 0); if (s > melhor[1]) melhor = [k, s]; }
  return melhor[0];
}
async function lerLivro(l) {
  const doc = await abrirPdf(l.id);
  if (!l.lang) { l.passo = "Descobrindo o idioma…"; mostrarLivros(); l.lang = await descobrirIdioma(l, doc); if (l.lang === "eng" || l.lang === "deu") l.latim = l.latim && l.latimPedido; }
  if (!l.mapa) {                // cada página do livro: [folha do PDF, lado]
    l.passo = "Contando as páginas…"; mostrarLivros(); l.mapa = [];
    for (let f = 1; f <= doc.numPages; f++) { const v = (await doc.getPage(f)).getViewport({ scale: 1 });
      if (l.spread === "sim" || l.spread === "auto" && v.width > v.height * 1.15) l.mapa.push([f, 1], [f, 2]); else l.mapa.push([f, 0]); }
    await por("livros", l);
  }
  l.passo = "Preparando o leitor (na primeira vez baixa os idiomas)…"; mostrarLivros();
  const prontas = new Set((await todos("paginas", doLivro(l.id))).map(p => p.n)), falta = l.mapa.map((_, i) => i + 1).filter(n => !prontas.has(n));
  l.lidas = prontas.size; const quantos = Math.max(1, Math.min(4, Math.floor((navigator.hardwareConcurrency || 2) / 2), (navigator.deviceMemory || 8) < 6 ? 2 : 4));
  const ini = Date.now(); let feitas = 0, erro = null; const abertos = [];
  const abrir = async langs => { const w = await leitor(langs); abertos.push(w); return w; };
  const trabalhar = async () => {
    if (!falta.length) return;
    const comLat = l.latim && l.lang !== "lat", A = await abrir(comLat ? [l.lang, "lat"] : [l.lang]), B = l.dupla ? comLat ? await abrir([l.lang]) : A : null;
    for (let n; !erro && !parar.has(l.id) && (n = falta.shift());) {
      const c = await desenhar(l.id, ...l.mapa[n - 1]), a = Nucleo.lerTsv(await reconhecer(A, c));
      const b = B && a.length > 3 ? Nucleo.lerTsv(await reconhecer(B, suavizar(c))) : [];
      if (parar.has(l.id)) return;
      await por("paginas", { livro: l.id, n, a, b });
      feitas++; l.lidas++; const seg = (Date.now() - ini) / 1000 / feitas * falta.length;
      l.passo = `Lendo: ${l.lidas} de ${l.mapa.length} páginas` + (feitas > 3 ? ` · ${seg > 5400 ? "cerca de " + (seg / 3600).toFixed(1).replace(".", ",") + " h" : seg > 90 ? "cerca de " + Math.round(seg / 60) + " min" : "menos de 2 min"}` : ""); mostrarLivros();
    }
  };
  try { await Promise.all(Array.from({ length: Math.min(quantos, falta.length) }, () => trabalhar().catch(e => { erro ??= e; }))); } finally { abertos.forEach(w => w.terminate()); }
  if (erro) throw erro; if (parar.has(l.id)) return;
  l.passo = "Corrigindo com o que já foi aprendido…"; mostrarLivros(); await espera(30);
  await corrigirLivro(l, await todos("paginas", doLivro(l.id)));
  l.estado = "pronto"; l.certas = []; l.trocas = {}; }
// só mexe nas páginas em que você ainda não tocou
const intacta = p => !p.texto || p.texto === p.base && !p.ok.length && !p.mao;
async function corrigirLivro(l, ps) {
  const mod = await modeloDe(l); mod.somarLivro(ps.map(p => Nucleo.textoDe(p.a)[0])); let i = 0;
  for (const p of ps) { if (!intacta(p)) continue; const r = Nucleo.analisar(p.a, mod, p.b);
    Object.assign(p, { texto: r.texto, base: r.texto, d: r.d, autos: r.autos, desfeitas: [], conf: r.conf, ok: [], fora: r.n < 4 || r.conf < 45 && r.n < 40 });
    p.d.forEach(d => { d[9] = [...new Set([d[8], ...mod.sugerir(d[0])].filter(s => s && s !== d[0]))].slice(0, 3); });
    await por("paginas", p); if (++i % 10 === 0) await espera(0); }
  l.resta = ps.reduce((s, p) => s + (p.fora ? 0 : p.d.length - p.ok.length), 0); l.autos = ps.reduce((s, p) => s + p.autos.length, 0);
  l.sabia = (await todos("aprendido")).reduce((s, a) => s + a.t.length, 0);
}

// ---------- tela inicial ----------
function mostrarLivros() {
  if ($("ini").hidden) return;
  $("livros").innerHTML = livros.map(l => {
    const lendo = l.estado === "lendo", pc = l.mapa ? 100 * (l.lidas || 0) / l.mapa.length : 0;
    const est = l.estado === "fila" ? "Na fila" : lendo ? esc(l.passo || "Começando…") : l.estado === "erro" ? `<span class="erro">${esc(l.erro)}</span>`
      : `${l.resta ? `<b>${l.resta}</b> ${l.resta === 1 ? "dúvida" : "dúvidas"} para você revisar` : "Sem dúvidas pendentes"} · ${l.autos} corrigidas sozinhas · ${l.mapa.length} páginas em ${NOMES[l.lang]}`;
    return `<div class="livro" data-id="${l.id}"><div><h2>${esc(l.titulo)}</h2><div class="est">${est}</div></div><div class="ac">${l.estado === "pronto" ? `<button class="p" data-f="revisar">Revisar</button><button data-f="baixar">Baixar</button>` : l.estado === "erro" ? `<button class="p" data-f="tentar">Tentar de novo</button>` : ""}<button class="liso" data-f="apagar">Apagar</button></div>${lendo && l.mapa ? `<div class="barra"><i style="width:${pc}%"></i></div>` : ""}</div>`;
  }).join("");
}
$("livros").onclick = e => { const f = e.target.dataset.f; if (!f) return; const l = livros.find(x => x.id === e.target.closest(".livro").dataset.id);
  if (f === "revisar") revisar(l); if (f === "baixar") abrirBaixar(l); if (f === "tentar") { l.estado = "fila"; salvarLivro(l).then(andar); }
  if (f === "apagar") { $("d-apagar").showModal(); $("d-apagar").onclick = async ev => { const a = ev.target.dataset.a; if (!a) return; $("d-apagar").close(); if (a !== "sim") return;
    if (l.estado === "lendo") parar.add(l.id); livros = livros.filter(x => x !== l); mostrarLivros(); await tira("livros", l.id); await tira("pdfs", l.id); await tira("paginas", doLivro(l.id)); }; } };
function receber(fs) {
  fs = [...fs].filter(f => /\.pdf$/i.test(f.name) || f.type === "application/pdf"); if (!fs.length) return avisar("Só arquivos PDF.");
  $("n-tit").textContent = fs.length === 1 ? fs[0].name.replace(/\.pdf$/i, "") : `${fs.length} livros`;
  const d = $("d-novo"); d.returnValue = ""; d.showModal();
  d.onclose = async () => { if (d.returnValue !== "sim") return; navigator.storage?.persist?.();
    const lang = $("n-lang").value, latim = $("n-lat").checked;
    for (const f of fs) { const l = { id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), titulo: f.name.replace(/\.pdf$/i, "").replace(/_+/g, " ").trim(), autor: "", arquivo: f.name, lang: lang === "auto" ? "" : lang, latim, latimPedido: lang !== "auto" && latim, dupla: $("n-dupla").checked, spread: $("n-spread").value, estado: "fila", criado: Date.now() };
      try { await por("pdfs", new Blob([await f.arrayBuffer()], { type: "application/pdf" }), l.id); } catch { avisar(`Não coube no navegador: ${f.name}. Libere espaço no disco e tente de novo.`); continue; }
      livros.push(l); await salvarLivro(l); }
    andar(); };
}
$("arq").onchange = e => { receber(e.target.files); e.target.value = ""; };
for (const t of ["dragover", "drop", "dragleave"]) addEventListener(t, e => { e.preventDefault(); $("soltar").classList.toggle("sobre", t === "dragover"); if (t === "drop" && !$("ini").hidden) receber(e.dataTransfer.files); });
let tempo; function avisar(t, botao, f) { const a = $("aviso"); a.textContent = t; if (botao) { const b = document.createElement("button"); b.textContent = botao; b.onclick = () => { a.hidden = true; f(); }; a.append(b); } a.hidden = false; clearTimeout(tempo); tempo = setTimeout(() => a.hidden = true, botao ? 12000 : 5000); }

// ---------- revisão ----------
let L, pags = [], at = 0, modo = "duv", duv = [], k = -1, zoom = false; const imagens = new Map(), historia = [];
const pag = () => pags[at], chaveDe = p => Nucleo.miolo(p).toLowerCase();
const MOTIVO = { 1: "leitura incerta", 2: "letras estranhas", 3: "erro que se repete", 4: "fora do dicionário", 5: "as duas leituras não bateram" };
// acha no texto de agora as palavras duvidosas; a que já foi corrigida não é mais achada
function localizar(p) {
  if (!p.d.length || p.fora) return [];
  const t = [...p.texto.matchAll(/\S+/g)], ok = new Set(p.ok), certas = new Set(L.certas), out = []; let de = 0;
  p.d.forEach((d, id) => {
    let f = -1;
    for (let i = de; i < t.length; i++) if (t[i][0] === d[0] && ((i ? t[i - 1][0] : "") === d[1] || (i + 1 < t.length ? t[i + 1][0] : "") === d[2])) { f = i; break; }
    if (f < 0 && !ok.has(id)) for (let i = de; i < Math.min(t.length, de + 40); i++) if (t[i][0] === d[0] && d[0].length > 3) { f = i; break; }
    if (f < 0) return; de = f + 1; const c = chaveDe(d[0]);
    if (!ok.has(id) && !(c.length > 4 && certas.has(c))) out.push({ id, ini: t[f].index, fim: t[f].index + d[0].length, d, sug: [...new Set([L.trocas[c] && d[0].replace(Nucleo.miolo(d[0]), Nucleo.recompor(Nucleo.miolo(d[0]), L.trocas[c])), ...(d[9] || [])].filter(Boolean))] });
  });
  return out;
}
const contar = () => { L.resta = pags.reduce((s, p) => s + localizar(p).length, 0); };
const guardar = p => { const t = p.fora ? [] : Nucleo.trocas(p.base, p.texto); por("paginas", p); const id = L.id + ":" + p.n; t.length ? por("aprendido", { id, l: L.lang, t }) : tira("aprendido", id); por("livros", L); };
async function revisar(l) {
  const ps = await todos("paginas", doLivro(l.id));
  if ((await todos("aprendido")).reduce((s, a) => s + a.t.length, 0) - (l.sabia || 0) >= 15 && ps.some(intacta)) {
    $("aviso").textContent = "Aplicando o que você já corrigiu nas páginas que faltam…"; $("aviso").hidden = false; await espera(50);
    try { await corrigirLivro(l, ps); } catch (e) { console.error(e); } $("aviso").hidden = true; }
  L = l; pags = ps; historia.length = 0; imagens.clear(); contar();
  $("ini").hidden = true; $("rev").hidden = false; $("r-tit").textContent = l.titulo; $("tot").textContent = "de " + pags.length;
  modo = "duv"; const i = pags.findIndex(p => localizar(p).length); ir(i < 0 ? Math.min(l.onde || 0, pags.length - 1) : i);
}
$("voltar").onclick = async () => { $("rev").hidden = true; $("ini").hidden = false; await salvarLivro(L); scrollTo(0, 0); };
function imagem(p) {
  if (!imagens.has(p.n)) { imagens.set(p.n, desenhar(L.id, ...L.mapa[p.n - 1], 1300).then(c => blob(c, "image/jpeg", .85)).then(b => URL.createObjectURL(b)).catch(e => { imagens.delete(p.n); throw e; }));
    if (imagens.size > 14) { const v = imagens.keys().next().value; imagens.get(v).then(u => URL.revokeObjectURL(u), () => {}); imagens.delete(v); } }
  return imagens.get(p.n);
}
async function ir(i, qual = 0) {
  at = Math.max(0, Math.min(pags.length - 1, i)); const p = pag(); L.onde = at; k = qual;
  $("num").value = p.n; $("texto").value = p.texto; $("scan").innerHTML = '<p class="fraco">Abrindo a imagem…</p>'; pintar(); $("lado").scrollTop = 0;
  try { const u = await imagem(p); if (pag() !== p) return; const f = document.createElement("div"); f.className = "folha"; const im = new Image(); im.src = u; im.alt = "Página escaneada " + p.n; await im.decode(); if (pag() !== p) return; f.append(im); $("scan").replaceChildren(f); largura(); marcar(); const s = vizinha(1); if (s >= 0) imagem(pags[s]).catch(() => {}); }
  catch (e) { if (pag() === p) $("scan").innerHTML = `<p class="erro">Não deu para abrir a imagem: ${esc(e.message)}</p>`; }
}
const largura = () => { const f = document.querySelector(".folha"); if (f) f.style.width = zoom ? "190%" : "100%"; };
$("lente").onclick = () => { zoom = !zoom; largura(); marcar(); };
function vizinha(d) {
  const serve = p => modo === "duv" ? localizar(p).length : modo === "auto" ? p.autos.length && !p.fora : true;
  for (let i = at + d; i >= 0 && i < pags.length; i += d) if (serve(pags[i])) return i; return -1;
}
function pintar() {
  const p = pag(); duv = localizar(p); if (k < 0) k = duv.length + k; k = duv.length ? Math.max(0, Math.min(duv.length - 1, k)) : -1;
  const t = p.texto, fu = $("fundo"); fu.textContent = ""; let fim = 0;
  if (modo !== "auto") duv.forEach((x, i) => { fu.append(t.slice(fim, x.ini)); const m = document.createElement("mark"); m.textContent = t.slice(x.ini, x.fim); if (i === k) m.className = "a"; fu.append(m); fim = x.fim; });
  fu.append(t.slice(fim) + "\n"); const ta = $("texto"); ta.style.height = "auto"; ta.style.height = ta.scrollHeight + 2 + "px";
  document.querySelectorAll("#modo button").forEach(b => b.setAttribute("aria-pressed", b.dataset.m === modo));
  $("modo").firstChild.textContent = `Dúvidas (${L.resta})`; $("ant").disabled = vizinha(-1) < 0; $("prox").disabled = vizinha(1) < 0;
  $("r-pag").textContent = `Página ${p.n}` + (p.fora ? ", fora do livro" : ""); $("fora").textContent = p.fora ? "Pôr de volta no livro" : "Tirar esta página do livro"; $("papel").classList.toggle("fora", !!p.fora);
  $("fimrev").hidden = !(modo === "duv" && !L.resta);
  if (!$("fimrev").hidden) { $("fimrev").innerHTML = "<b>Não há mais dúvidas.</b> Se quiser, passe os olhos página por página: pode haver erro que o programa não percebeu. Depois é só baixar. "; const b = document.createElement("button"); b.className = "p"; b.textContent = "Baixar o livro"; b.onclick = () => abrirBaixar(L); $("fimrev").append(b); }
  autos(p); lupa();
}
function lupa(focar = true) {
  const x = duv[k]; $("lupa").hidden = !x || modo === "auto"; marcar(); if (!x || modo === "auto") return;
  document.querySelectorAll("#fundo mark").forEach((m, i) => m.classList.toggle("a", i === k));
  $("conta").textContent = `Dúvida ${k + 1} de ${duv.length} nesta página · ${MOTIVO[x.d[3]]}`; $("pal").value = x.d[0]; rotulo(); $("desfaz").disabled = !historia.length;
  $("sug").replaceChildren(...x.sug.slice(0, 3).map(s => { const b = document.createElement("button"); b.type = "button"; b.textContent = s; b.onclick = () => resolver(s); return b; }));
  if (focar && innerWidth > 820) $("pal").focus({ preventScroll: true });
}
let autoAqui = 0;
function marcar() {
  const f = document.querySelector(".folha"); f?.querySelectorAll("i").forEach(i => i.remove()); $("recorte").replaceChildren();
  const cx = modo === "auto" ? pag().autos[autoAqui]?.slice(2, 6) : duv[k]?.d.slice(4, 8); if (!f || !cx || !cx[2]) return;
  const [X, Y, W, H] = cx, i = document.createElement("i"); i.style.cssText = `left:${X / 10 - .3}%;top:${Y / 10 - .3}%;width:${W / 10 + .6}%;height:${H / 10 + .6}%`; f.append(i);
  const s = $("scan"); s.scrollTo({ top: Y / 1000 * f.clientHeight - s.clientHeight / 2, left: X / 1000 * f.clientWidth - s.clientWidth / 2 });
  if (modo === "auto") return;
  const im = f.querySelector("img"), r = $("recorte"), rl = r.clientWidth, faixa = Math.min(1, Math.max(.42, W / 1000 + .2)), L2 = rl / faixa, A2 = L2 * im.naturalHeight / im.naturalWidth, alt = Math.min(170, Math.max(84, H / 1000 * A2 * 2.6));
  const esq = Math.min(0, Math.max(rl - L2, rl / 2 - (X + W / 2) / 1000 * L2)), top = alt / 2 - (Y + H / 2) / 1000 * A2; r.style.height = alt + "px";
  const c = new Image(); c.src = im.src; c.alt = "Recorte da página"; c.style.cssText = `width:${L2}px;left:${esq}px;top:${top}px`; const u = document.createElement("i"); u.style.cssText = `left:${X / 1000 * L2 + esq}px;width:${W / 1000 * L2}px;top:${Math.min(alt - 4, (Y + H) / 1000 * A2 + top + 2)}px`; r.append(c, u);
}
const rotulo = () => { $("conf").textContent = $("pal").value.trim() === duv[k]?.d[0] ? "Está certo" : "Corrigir"; };
$("pal").oninput = rotulo;
const foto = p => historia.push({ desf: p.desfeitas, i: at, k, texto: p.texto, ok: [...p.ok], fora: p.fora, certas: [...L.certas], trocas: { ...L.trocas } });
function resolver(novo) {
  const x = duv[k], p = pag(); if (!x) return; novo = novo.trim(); foto(p); p.ok.push(x.id);
  const c = chaveDe(x.d[0]), n = chaveDe(novo); let oferta = null;
  if (novo !== x.d[0]) {
    let { ini, fim } = x; if (!novo) { if (/\s/.test(p.texto[fim] || "")) fim++; else if (/\s/.test(p.texto[ini - 1] || "")) ini--; }
    p.texto = p.texto.slice(0, ini) + novo + p.texto.slice(fim); $("texto").value = p.texto;
    if (c.length > 2 && n && c !== n) { L.trocas[c] = Nucleo.miolo(novo); oferta = [c, L.trocas[c]]; }
  } else if (c.length > 4 && /^\p{L}+$/u.test(c)) L.certas.push(c);
  guardar(p); contar();
  if (oferta) { const quantas = pags.reduce((s, q) => s + localizar(q).filter(y => chaveDe(y.d[0]) === oferta[0]).length, 0);
    if (quantas) avisar(`«${c}» aparece em mais ${quantas} ${quantas === 1 ? "dúvida" : "dúvidas"}.`, `Trocar por «${oferta[1]}»`, () => trocarTodas(...oferta)); }
  if (localizar(p).length > k) pintar(); else { const s = modo === "duv" ? vizinha(1) >= 0 ? vizinha(1) : pags.findIndex(q => localizar(q).length) : -1; if (s >= 0 && s !== at) ir(s); else { k = 0; pintar(); } }
}
function trocarTodas(c, certo) {
  let n = 0; for (const p of pags) for (let y; (y = localizar(p).find(y => chaveDe(y.d[0]) === c));) { const m = Nucleo.miolo(y.d[0]); p.ok.push(y.id); p.texto = p.texto.slice(0, y.ini) + y.d[0].replace(m, Nucleo.recompor(m, certo)) + p.texto.slice(y.fim); n++; guardar(p); }
  historia.length = 0; contar(); const s = pag(); $("texto").value = s.texto; if (modo === "duv" && !localizar(s).length && vizinha(1) >= 0) ir(vizinha(1)); else pintar(); avisar(`${n} ${n === 1 ? "trocada" : "trocadas"}.`);
}
$("form").onsubmit = e => { e.preventDefault(); resolver($("pal").value); };
$("apaga").onclick = () => resolver("");
$("desfaz").onclick = () => { const h = historia.pop(); if (!h) return; const p = pags[h.i]; Object.assign(p, { texto: h.texto, ok: h.ok, fora: h.fora, desfeitas: h.desf }); L.certas = h.certas; L.trocas = h.trocas; guardar(p); contar(); if (h.i === at) { $("texto").value = p.texto; k = h.k; pintar(); } else ir(h.i, h.k); };
$("d-prox").onclick = () => { if (k < duv.length - 1) { k++; lupa(); } else { const s = vizinha(1); if (s >= 0) ir(s); } };
$("d-ant").onclick = () => { if (k > 0) { k--; lupa(); } else { const s = vizinha(-1); if (s >= 0) ir(s, -1); } };
let demora; $("texto").oninput = () => { const p = pag(); p.texto = $("texto").value; clearTimeout(demora); demora = setTimeout(() => guardar(p), 400); contar(); const f = document.activeElement; pintar(); f.focus({ preventScroll: true }); };
$("texto").onclick = () => { const c = $("texto").selectionStart, i = duv.findIndex(x => c >= x.ini && c <= x.fim); if (i >= 0 && modo !== "auto") { k = i; lupa(false); } };
$("titulo").onclick = () => { const ta = $("texto"), c = ta.selectionStart, t = ta.value, i = t.lastIndexOf("\n", c - 1) + 1; const l = t.slice(i); ta.value = t.slice(0, i) + (l.startsWith("## ") ? l.slice(3) : "## " + l); ta.oninput(); avisar(l.startsWith("## ") ? "Deixou de ser título." : "Linha marcada como título: vai para o índice."); };
$("fora").onclick = () => { const p = pag(); foto(p); p.fora = !p.fora; p.mao = true; guardar(p); contar(); if (p.fora && modo === "duv" && vizinha(1) >= 0) ir(vizinha(1)); else pintar(); };
$("ant").onclick = () => { const s = vizinha(-1); if (s >= 0) ir(s); }; $("prox").onclick = () => { const s = vizinha(1); if (s >= 0) ir(s); };
$("num").onchange = () => { const n = parseInt($("num").value); if (n) { if (modo === "duv") modo = "pag"; ir(n - 1); } };
$("modo").onclick = e => { const m = e.target.dataset.m; if (!m) return; modo = m; autoAqui = 0; const serve = m === "duv" ? localizar(pag()).length : m === "auto" ? pag().autos.length : 1; const i = serve ? at : m === "duv" ? pags.findIndex(p => localizar(p).length) : pags.findIndex(p => p.autos.length && !p.fora); ir(i < 0 ? at : i); };
// onde está agora a palavra que o programa trocou: a ocorrência mais perto do lugar original
function acharTroca(p, a) {
  const [x, y] = a[1].split(" "), t = [...p.texto.matchAll(/\S+/g)]; let m = null, dist = 40;
  t.forEach((w, i) => { if (w[0] === x && (!y || t[i + 1]?.[0] === y) && Math.abs(i - a[6]) < dist) { dist = Math.abs(i - a[6]); m = [w.index, y ? t[i + 1].index + y.length : w.index + x.length]; } });
  return m;
}
function autos(p) {
  $("autos").hidden = modo !== "auto"; if (modo !== "auto") return;
  $("autos").replaceChildren(...(p.autos.length ? p.autos.map((a, i) => { const d = document.createElement("div"), s = document.createElement("span"), b = document.createElement("button"), tem = !p.desfeitas?.includes(i) && acharTroca(p, a);
    d.className = "troca" + (i === autoAqui ? " aqui" : ""); s.textContent = `${a[0]} → ${a[1]}`; s.onclick = () => { autoAqui = i; autos(p); marcar(); }; b.textContent = tem ? "Voltar atrás" : "Desfeita"; b.disabled = !tem;
    b.onclick = () => { foto(p); p.desfeitas = [...(p.desfeitas || []), i]; p.texto = p.texto.slice(0, tem[0]) + a[0] + p.texto.slice(tem[1]); $("texto").value = p.texto; guardar(p); autoAqui = i; pintar(); };
    d.append(s, b); return d; }) : [Object.assign(document.createElement("p"), { className: "fraco", textContent: "Nenhuma troca automática nesta página." })]));
}
addEventListener("keydown", e => { if ($("rev").hidden || /TEXTAREA|INPUT|SELECT/.test(e.target.tagName)) return; if (e.key === "ArrowLeft") $("ant").click(); if (e.key === "ArrowRight") $("prox").click(); });
let rd; addEventListener("resize", () => { if ($("rev").hidden) return; clearTimeout(rd); rd = setTimeout(() => { const f = document.activeElement; pintar(); f?.focus?.({ preventScroll: true }); }, 150); });

// ---------- saídas ----------
let B;
function abrirBaixar(l) { B = l; $("b-tit").value = l.titulo; $("b-aut").value = l.autor; $("b-falta").textContent = l.resta ? `Ainda há ${l.resta} dúvidas sem revisar. Dá para baixar assim mesmo.` : ""; $("d-baixar").showModal(); }
$("d-baixar").onclose = () => { if (B) { B.titulo = $("b-tit").value.trim() || B.titulo; B.autor = $("b-aut").value.trim(); if (L === B) $("r-tit").textContent = B.titulo; salvarLivro(B); } };
$("d-baixar").onclick = async e => { const b = e.target.closest("[data-b]")?.dataset.b; if (!b) return; if (b === "fecha") return $("d-baixar").close();
  B.titulo = $("b-tit").value.trim() || B.titulo; B.autor = $("b-aut").value.trim(); const jan = b === "pdf" ? open("", "_blank") : null;
  try { await SAIDAS[b](B, await todos("paginas", doLivro(B.id)), jan); } catch (x) { console.error(x); jan?.close(); avisar("Não deu para gerar: " + x.message); } };
const nomeArq = l => ((l.autor ? l.autor + " - " : "") + l.titulo).replace(/[^\p{L}\p{N} ._-]+/gu, "").replace(/ {2,}/g, " ").trim().slice(0, 120) || "livro";
function baixar(b, nome) { const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = nome; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 60000); }
const blocos = ps => Nucleo.montar(ps.filter(p => !p.fora && p.texto.trim()).map(p => p.texto));
const slugDe = l => l.titulo.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 60) || "livro";
async function sha(t) { try { return [...new Uint8Array(await crypto.subtle.digest("SHA-1", new TextEncoder().encode(t.trim())))].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 12); } catch { return ""; } }
const SAIDAS = {
  async txt(l, ps) { baixar(new Blob([blocos(ps).map(b => b.t).join("\r\n\r\n") + "\r\n"], { type: "text/plain;charset=utf-8" }), nomeArq(l) + ".txt"); },
  async epub(l, ps) {
    const Z = await zip(), z = new Z(), lang = HTML_LANG[l.lang], bs = blocos(ps), caps = [{ t: l.titulo, h: [], tit: false }];
    if (!bs.length) throw new Error("não há texto para pôr no livro");
    bs.forEach(b => { if (b.n) caps.push({ t: b.t, n: b.n, h: [`<h${b.n}>${esc(b.t)}</h${b.n}>`] }); else caps.at(-1).h.push(`<p>${esc(b.t)}</p>`); });
    const cs = caps.filter(c => c.h.length), arq = i => `t${String(i + 1).padStart(3, "0")}.xhtml`, data = new Date().toISOString().replace(/\.\d+/, ""), id = "ocr-livros-" + l.id;
    const x = (t, c, ns = "") => `<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml"${ns} lang="${lang}" xml:lang="${lang}"><head><title>${esc(t)}</title><link rel="stylesheet" type="text/css" href="e.css"/></head><body>${c}</body></html>`;
    z.file("mimetype", "application/epub+zip", { compression: "STORE" });
    z.file("META-INF/container.xml", `<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="O/c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>`);
    z.file("O/e.css", "body{margin:0}h1,h2{text-align:center;font-weight:normal;page-break-after:avoid;margin:2.5em 0 1.2em;line-height:1.25}h1{font-size:1.5em}h2{font-size:1.25em}p{margin:0;text-indent:1.4em;text-align:justify}h1+p,h2+p{text-indent:0}.r{text-align:center;margin-top:30%}.r p{text-align:center;text-indent:0;margin-top:1em}");
    z.file("O/rosto.xhtml", x(l.titulo, `<div class="r"><h1>${esc(l.titulo)}</h1>${l.autor ? `<p>${esc(l.autor)}</p>` : ""}</div>`));
    cs.forEach((c, i) => z.file("O/" + arq(i), x(c.t, c.h.join("\n"))));
    z.file("O/nav.xhtml", x("Índice", `<nav epub:type="toc"><ol>${cs.map((c, i) => `<li><a href="${arq(i)}">${esc(c.t)}</a></li>`).join("")}</ol></nav>`, ' xmlns:epub="http://www.idpf.org/2007/ops"'));
    z.file("O/toc.ncx", `<?xml version="1.0" encoding="utf-8"?><ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1"><head><meta name="dtb:uid" content="${id}"/></head><docTitle><text>${esc(l.titulo)}</text></docTitle><navMap>${cs.map((c, i) => `<navPoint id="n${i}" playOrder="${i + 1}"><navLabel><text>${esc(c.t)}</text></navLabel><content src="${arq(i)}"/></navPoint>`).join("")}</navMap></ncx>`);
    z.file("O/c.opf", `<?xml version="1.0" encoding="utf-8"?><package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="i"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="i">${id}</dc:identifier><dc:title>${esc(l.titulo)}</dc:title>${l.autor ? `<dc:creator>${esc(l.autor)}</dc:creator>` : ""}<dc:language>${lang}</dc:language><meta property="dcterms:modified">${data}</meta></metadata><manifest><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/><item id="css" href="e.css" media-type="text/css"/><item id="rosto" href="rosto.xhtml" media-type="application/xhtml+xml"/>${cs.map((_, i) => `<item id="c${i}" href="${arq(i)}" media-type="application/xhtml+xml"/>`).join("")}</manifest><spine toc="ncx"><itemref idref="rosto"/>${cs.map((_, i) => `<itemref idref="c${i}"/>`).join("")}</spine></package>`);
    baixar(await z.generateAsync({ type: "blob", mimeType: "application/epub+zip", compression: "DEFLATE" }), nomeArq(l) + ".epub");
  },
  async pdf(l, ps, jan) {
    if (!jan) throw new Error("o navegador bloqueou a janela; permita pop-ups para esta página");
    jan.document.write(`<!DOCTYPE html><html lang="${HTML_LANG[l.lang]}"><meta charset="utf-8"><title>${esc(nomeArq(l))}</title><style>@page{size:A5;margin:18mm 16mm 20mm;@bottom-center{content:counter(page);font:9pt Georgia,serif}}@page:first{@bottom-center{content:""}}body{font:11pt/1.45 "Palatino Linotype",Palatino,Georgia,serif;margin:0}p{margin:0;text-indent:1.4em;text-align:justify;hyphens:auto;orphans:2;widows:2}h1,h2{font-weight:normal;text-align:center;break-after:avoid;margin:0 0 1.6em;padding-top:2.5em;text-wrap:balance}h1{font-size:17pt;break-before:page}h2{font-size:13.5pt;break-before:page}h1+h2{break-before:auto}h1+p,h2+p{text-indent:0}.r{break-after:page;text-align:center;padding-top:50mm}.r h1{break-before:auto;font-size:22pt;padding:0}.r p{text-align:center;text-indent:0;font-size:13pt}</style><div class="r"><h1>${esc(l.titulo)}</h1><p>${esc(l.autor)}</p></div>${blocos(ps).map(b => b.n ? `<h${b.n}>${esc(b.t)}</h${b.n}>` : `<p>${esc(b.t)}</p>`).join("")}</html>`);
    jan.document.close(); await espera(400); jan.focus(); jan.print();
  },
  async bib(l, ps) {
    const Z = await zip(), z = new Z(), s = slugDe(l), d = z.folder(s), pdf = await ler("pdfs", l.id), fora = ps.filter(p => p.fora).map(p => p.n), y = JSON.stringify, conf = [];
    for (const p of ps) { d.file(`paginas/${String(p.n).padStart(4, "0")}.txt`, p.texto.trim() + "\n"); conf.push(`"${p.n}": ` + JSON.stringify({ h: p.texto === p.base ? await sha(p.texto) : "", c: p.conf, d: p.d.filter((_, i) => !p.ok.includes(i)).map(x => [x[0], x[1], x[2], x[3] === 1 || x[3] === 5 ? 1 : 2, ...x.slice(4, 8)]) })); }
    d.file("confianca.json", "{\n" + conf.join(",\n") + "\n}\n"); const grande = pdf.size > 95e6; if (!grande) d.file("fonte.pdf", pdf, { compression: "STORE" });
    d.file("meta.yml", `titulo: ${y(l.titulo)}\nautor: ${y(l.autor || "")}\nautor_falecimento:    # ano; confira o domínio público\nedicao_origem:    # cidade, editora, ano do exemplar escaneado\nidioma: ${l.lang}${l.latim && l.lang !== "lat" ? "+lat" : ""}\nstatus: ${l.resta ? "automatico" : "corrigido"}\n${l.spread === "auto" ? "" : `paginas_duplas: ${l.spread === "sim"}\n`}${fora.length ? `paginas_ignorar: ${fora.join(", ")}\n` : ""}${grande ? "fonte_url:    # o PDF passa do limite do GitHub: ponha aqui o link de download\n" : ""}`);
    baixar(await z.generateAsync({ type: "blob", compression: "DEFLATE" }), s + ".zip");
  },
  async copia(l, ps) { const Z = await zip(), z = new Z(); z.file("livro.json", JSON.stringify({ v: 1, l, ps, ap: (await todos("aprendido")).filter(a => a.id.startsWith(l.id + ":")) })); z.file("fonte.pdf", await ler("pdfs", l.id), { compression: "STORE" }); baixar(await z.generateAsync({ type: "blob", compression: "DEFLATE" }), nomeArq(l) + " - copia.zip"); }
};
$("baixar-r").onclick = () => abrirBaixar(L);
$("abrir-copia").onclick = () => $("arq-copia").click();
$("arq-copia").onchange = async e => { const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  try { const z = await (await zip()).loadAsync(f), j = JSON.parse(await z.file("livro.json").async("string")), l = j.l; await por("pdfs", new Blob([await z.file("fonte.pdf").async("arraybuffer")], { type: "application/pdf" }), l.id);
    for (const p of j.ps) await por("paginas", p); for (const a of j.ap || []) await por("aprendido", a); livros = livros.filter(x => x.id !== l.id).concat(l); docs.delete(l.id); await salvarLivro(l); avisar("Cópia aberta."); }
  catch (x) { console.error(x); avisar("Este arquivo não é uma cópia feita por este programa."); } };

addEventListener("beforeunload", e => { if (livros.some(l => l.estado === "lendo")) e.preventDefault(); });
(async () => {
  try { livros = (await todos("livros")).sort((a, b) => a.criado - b.criado); } catch { $("geral").innerHTML = '<span class="erro">Este navegador não deixa guardar os livros. Abra no Chrome ou no Edge, fora da janela anônima.</span>'; return; }
  livros.forEach(l => { if (l.estado === "lendo") l.estado = "fila"; }); mostrarLivros(); andar();
})();
