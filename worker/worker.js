// Servidor de correções da biblioteca (Cloudflare Worker, plano gratuito).
//
// Recebe a correção de uma página enviada pela página "Revisar" do site e cria,
// em nome do dono do repositório, uma proposta (pull request) no GitHub.
// Nada entra no livro sem a aprovação de quem administra o repositório.
//
// Nas traduções, "Li e está bom" (tipo: "leitura") não muda o livro: só deixa um arquivo pequeno no ramo
// "leituras", com o hash do texto lido, para o site contar os trechos revisados.
//
// Variáveis (Settings → Variables and Secrets do Worker):
//   GITHUB_TOKEN      (segredo) token fine-grained com Contents e Pull requests em leitura e escrita
//   TURNSTILE_SECRET  (segredo) chave secreta do Turnstile (anti-robô)
//   REPO              ex.: sursum-catolico/biblioteca
//   ORIGEM            ex.: https://sursum-catolico.github.io

const LIMITE_TEXTO = 20000;

export default {
  async fetch(req, env) {
    const cors = {
      "Access-Control-Allow-Origin": env.ORIGEM || "*",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "86400",
    };
    const responder = (dados, status = 200) =>
      new Response(JSON.stringify(dados), { status, headers: { ...cors, "Content-Type": "application/json" } });

    if (req.method === "OPTIONS") return new Response(null, { status: 204, headers: cors });
    if (req.method !== "POST") return responder({ ok: false, erro: "Use POST" }, 405);

    let d;
    try { d = await req.json(); } catch { return responder({ ok: false, erro: "Pedido inválido" }, 400); }

    // validação
    const livro = String(d.livro || "");
    const pagina = Number(d.pagina);
    const texto = String(d.texto ?? "");
    const original = String(d.original ?? "");
    const nome = String(d.nome || "").trim().slice(0, 80);
    const nota = String(d.nota || "").trim().slice(0, 300);
    if (d.site) return responder({ ok: true }); // campo-armadilha preenchido: robô, ignora em silêncio
    if (!/^[a-z0-9-]{1,80}$/.test(livro) || !Number.isInteger(pagina) || pagina < 1 || pagina > 9999)
      return responder({ ok: false, erro: "Livro ou página inválidos" }, 400);
    if (texto.length > LIMITE_TEXTO || original.length > LIMITE_TEXTO)
      return responder({ ok: false, erro: "Texto grande demais" }, 400);
    const leitura = d.tipo === "leitura";
    const classe = ["sentido", "estilo", "termo", "doutrina"].includes(d.classe) ? d.classe : "";
    if (!leitura && original.trim().length > 300 && texto.trim().length < original.trim().length * 0.3)
      return responder({ ok: false, erro: "A mudança apaga quase todo o texto da página; se a página deve mesmo ficar vazia, explique no comentário e avise o administrador" }, 400);

    // anti-robô
    if (env.TURNSTILE_SECRET) {
      const form = new FormData();
      form.append("secret", env.TURNSTILE_SECRET);
      form.append("response", String(d.captcha || ""));
      const ip = req.headers.get("CF-Connecting-IP");
      if (ip) form.append("remoteip", ip);
      const v = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form })
        .then(r => r.json()).catch(() => ({ success: false }));
      if (!v.success) return responder({ ok: false, erro: "Verificação anti-robô falhou; recarregue a página" }, 403);
    }

    const gh = async (caminho, opcoes = {}) => {
      const r = await fetch(`https://api.github.com/repos/${env.REPO}${caminho}`, {
        ...opcoes,
        headers: {
          Authorization: `Bearer ${env.GITHUB_TOKEN}`,
          Accept: "application/vnd.github+json",
          "User-Agent": "biblioteca-revisao",
          "X-GitHub-Api-Version": "2022-11-28",
          ...(opcoes.body ? { "Content-Type": "application/json" } : {}),
        },
      });
      const corpo = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(`GitHub ${r.status}: ${corpo.message || ""}`);
      return corpo;
    };

    try {
      const arquivo = `livros/${livro}/paginas/${String(pagina).padStart(4, "0")}.txt`;
      const atual = await gh(`/contents/${arquivo}?ref=main`);
      const textoAtual = decodificar(atual.content);
      if (leitura) {
        if (textoAtual.trim() !== original.trim())
          return responder({ ok: false, erro: "O texto mudou desde que a página foi aberta; recarregue a página" }, 409);
        await registrarLeitura(gh, livro, pagina, textoAtual, nome, nota);
        return responder({ ok: true, leitura: true });
      }
      const novo = texto.replace(/\r\n/g, "\n").trim() + "\n";
      if (novo.trim() === textoAtual.trim()) return responder({ ok: true, igual: true });

      const main = await gh("/git/ref/heads/main");
      const ramo = `correcao/${livro}-p${pagina}-${Date.now().toString(36)}`;
      await gh("/git/refs", { method: "POST", body: JSON.stringify({ ref: `refs/heads/${ramo}`, sha: main.object.sha }) });

      const autoria = nome ? ` (por ${nome})` : "";
      await gh(`/contents/${arquivo}`, {
        method: "PUT",
        body: JSON.stringify({
          message: `Correção: ${livro}, página ${pagina}${autoria}`,
          content: codificar(novo), sha: atual.sha, branch: ramo,
        }),
      });

      const mudouDepois = textoAtual.trim() !== original.trim();
      const corpo = [
        `Correção enviada pela página de revisão${autoria}.`,
        classe ? `\nTipo: **${classe}**` : "",
        nota ? `\n> ${nota.replace(/\n/g, " ")}` : "",
        env.ORIGEM ? `\nVer a página escaneada: ${env.ORIGEM}/${env.REPO.split("/")[1]}/${livro}/revisar/#p=${pagina}` : "",
        mudouDepois ? "\n⚠️ A página foi alterada depois que o revisor a abriu. Confira se esta correção não desfaz outra já aprovada." : "",
        "\nPara aceitar: **Merge pull request**. Para recusar: **Close pull request**.",
      ].join("\n");
      const pr = await gh("/pulls", {
        method: "POST",
        body: JSON.stringify({ title: `Correção${classe ? ` (${classe})` : ""}: ${livro}, p. ${pagina}${autoria}`, head: ramo, base: "main", body: corpo }),
      });
      return responder({ ok: true, pr: pr.html_url });
    } catch (e) {
      return responder({ ok: false, erro: "Falha ao registrar a correção (" + e.message + ")" }, 502);
    }
  },
};

async function registrarLeitura(gh, livro, pagina, texto, nome, nota) {
  const soma = await crypto.subtle.digest("SHA-1", new TextEncoder().encode(texto.trim()));
  const hash = [...new Uint8Array(soma)].map(b => b.toString(16).padStart(2, "0")).join("").slice(0, 12);   // = hash_texto()
  const arquivo = `leituras/${livro}/${String(pagina).padStart(4, "0")}/${hash}-${crypto.randomUUID().slice(0, 8)}.json`;
  const gravar = () => gh(`/contents/${arquivo}`, {
    method: "PUT",
    body: JSON.stringify({
      message: `Leitura: ${livro}, trecho ${pagina}`, branch: "leituras",
      content: codificar(JSON.stringify({ nome, nota, data: new Date().toISOString() }) + "\n"),
    }),
  });
  for (let vez = 1; ; vez++) {
    try { return await gravar(); } catch (e) {
      if (vez === 4) throw e;
      if (e.message.startsWith("GitHub 404")) {      // primeira leitura de todas: cria o ramo
        const main = await gh("/git/ref/heads/main");
        await gh("/git/refs", { method: "POST", body: JSON.stringify({ ref: "refs/heads/leituras", sha: main.object.sha }) }).catch(() => {});
      } else if (!e.message.startsWith("GitHub 409")) throw e;   // 409: duas leituras ao mesmo tempo
      await new Promise(ok => setTimeout(ok, 300 * vez));
    }
  }
}

function codificar(texto) {
  const bytes = new TextEncoder().encode(texto);
  let bin = "";
  for (let i = 0; i < bytes.length; i += 0x8000) bin += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(bin);
}

function decodificar(b64) {
  const bin = atob(String(b64).replace(/\n/g, ""));
  return new TextDecoder().decode(Uint8Array.from(bin, c => c.charCodeAt(0)));
}
