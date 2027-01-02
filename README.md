# Biblioteca de Clássicos Católicos

Livros em domínio público, transcritos automaticamente dos escaneamentos e publicados como site,
EPUB e PDF. Tudo roda no GitHub Actions, de graça.

## Como adicionar um livro

1. Crie uma pasta em `livros/` com um nome curto, sem acentos nem espaços (ex.: `liberalismo-es-pecado`).
2. Copie `livros/ejercicio-perfeccion-2/meta.yml` para essa pasta e preencha.
3. Ponha o escaneamento como `fonte.pdf` na mesma pasta.
   Se o PDF passar de 100 MB (limite do GitHub), deixe-o de fora e coloque o link de download em `fonte_url` no `meta.yml`
   (por exemplo, o link "PDF" de um item do archive.org).
4. Faça o commit. Pelo site do GitHub: **Add file → Upload files**, arraste a pasta e clique em **Commit changes**.

Depois, o GitHub sozinho:

- faz o OCR (Tesseract) e a limpeza: cabeçalhos, números de página, hifenização e títulos de capítulo;
- grava no repositório `texto.md` (o texto editável), `ocr_bruto.txt` e `relatorio_ocr.md` (as páginas mais duvidosas);
- gera o EPUB, o PDF (A5) e a página do livro, e atualiza o site.

Para acompanhar, use a aba **Actions**. Um livro de 600 páginas leva uns 15 a 30 minutos.

## Como revisar

### Pelo site (qualquer pessoa, sem cadastro)

Cada livro tem o botão **Ajudar a revisar**. Ele mostra a imagem escaneada de cada página
ao lado do texto. Quem revisa corrige e clica em **Enviar correção**.
A correção chega como *pull request*, e você aprova com **Merge** (veja `worker/COMO-INSTALAR.md`).

### Direto no repositório

- O texto de cada livro fica em `livros/<livro>/paginas/0001.txt`, `0002.txt`… (uma página por arquivo,
  na mesma numeração da página "Revisar"). O livro final é montado a partir delas.
- Títulos: uma linha começando com `# ` (livro, parte) ou `## ` (capítulo) vira título e entra no sumário.
  Linhas que começam com `CAPÍTULO`, `TRATADO`, `LIBRO` etc. já são reconhecidas sozinhas.
- Páginas que não devem entrar no livro (folha de rosto, índices, marcas d'água) vão em
  `paginas_ignorar` no `meta.yml`, por exemplo `paginas_ignorar: 1-7, 59, 234-238`.
- `relatorio_ocr.md` lista as páginas em que o OCR teve menos confiança.
- Status do livro no `meta.yml`: `automatico` (só OCR), `corrigido` (já corrigido, falta a revisão final)
  ou `revisado`.
- Livros importados de um EPUB já pronto (sem escaneamento): ponha o `texto.md` na pasta e rode `python scripts/trechos.py SLUG`,
  que o divide em trechos (`paginas/`) para a revisão. A partir daí, corrija em `paginas/`; `origem.md` é só o texto automático.

### O que o sistema aprende

A cada publicação, `scripts/aprender.py` lê as correções aprovadas e aprende os erros que se repetem
(«miscricordia», «laprimera»). Nas páginas que ninguém corrigiu ainda, faz sozinho as trocas seguras e
deixa as outras como sugestão na página **Revisar**. Nunca muda uma página já corrigida.
O que foi trocado fica em `livros/<livro>/automaticas.json`. Para vetar uma troca errada, desfaça-a numa
correção comum. `python scripts/aprender.py --medir` mede o acerto.

### Outras edições

`scripts/testemunho.py` compara cada livro com outras edições do archive.org, listadas em `livros/<slug>/edicoes.yml`.
Se outra edição traz a mesma palavra, a dúvida cai; se traz outra, a página "Revisar" mostra a leitura dela e um botão.
Nada é trocado sozinho. Livro novo sem `edicoes.yml`: o sistema procura edições e cria o arquivo (vale conferir se são a
mesma obra e tradução). Para procurar de novo: Actions → Biblioteca → Run workflow, campo "procurar".
Mede-se o acerto com `python scripts/testemunho.py --medir SLUG`.

### Latim

`scripts/latim.py` acha os trechos em latim (sublinhado azul na página "Revisar") e alinha o que vem da Bíblia com a
Vulgata Clementina (`dados/vulgata.txt.gz`, domínio público, de github.com/scrollmapper/bible_databases). A leitura da
Vulgata aparece com o versículo. As orações, antífonas e citações dos Padres são conferidas com o Missal e o Breviário
(`dados/liturgia.txt.gz`, textos do Divinum Officium, licença MIT; ver `dados/LEIA-ME.md`). Também aqui nada é trocado sozinho: o missal às vezes muda a palavra.

## Traduções

Para obras sem tradução livre já publicada. Tudo roda sem API: a tradução é feita num chat, e as ferramentas
daqui preparam, conferem e publicam.

1. Crie `livros/<slug>/meta.yml` com `publicar: false` (o livro não sai no site enquanto isso) e o bloco:

   ```yaml
   idioma: spa              # língua da tradução
   publicar: false
   traducao:
     de: fra                # língua do original
     revisor:               # quem revisou; enquanto vazio, o site diz "ainda sem revisão"
     tom: fiel e sóbrio
   ```
2. `python scripts/traducao.py dividir SLUG original.md` corta o original em trechos (`original/0001.txt`…).
   Opcional: o escaneamento do original em `fonte.pdf`, com `<!-- p. N -->` no texto onde muda a página.
3. `python scripts/traducao.py contexto SLUG N` mostra o que consultar antes de traduzir: glossário, trechos
   aprovados parecidos e o trecho anterior. A tradução vai em `paginas/NNNN.txt`, com os mesmos parágrafos.
   Nota nossa: `^[… (Nota de esta edición.)]`.
4. `python scripts/traducao.py conferir SLUG` acusa omissões, parágrafos, notas e números diferentes e termos
   fora do glossário. Ele não julga o sentido: isso é do revisor.
5. Troque por `publicar: revisao`: o livro aparece só em **Cómo colaborar**, para os voluntários revisarem.
   Cada trecho está *sem revisão*, *lido* (um voluntário clicou em "Li e está bom") ou *aprovado*.
   As correções chegam como *pull request*, com o tipo (sentido, estilo, termo, doutrina).
6. Para aprovar: **Actions → Biblioteca → Run workflow**, campo **aprovar**, por exemplo `vida-intelectual 1-12`.
   A aprovação vale para o texto daquele momento; se ele mudar, aprove de novo. Os trechos aprovados entram na
   memória, e o livro só vira "revisado" com todos aprovados.
7. Tire o `publicar:` para pôr o livro no catálogo. O site ganha a leitura "Original e tradução" e a página **Revisar** com o original ao lado.

O glossário é `glossario/termos.yml`. Em `glossario/memoria/*.tsv` vão trechos de traduções **livres** de outros;
nunca de traduções protegidas, porque o repositório é público.

## Año Cristiano

Os 12 volumes (`livros/ano-cristiano-*`) são montados por `scripts/importar_ano_cristiano.py` com os textos do
repositório [ano-cristiano](https://github.com/sursum-catolico/ano-cristiano), a cada publicação do site: o texto
corrigido (`fiel/`) quando existe, senão o OCR. As páginas daqui (`paginas/`) são atualizadas a cada
publicação, sem perder as correções feitas na página **Revisar** (ver `scripts/trechos.py`). Essas correções não vão sozinhas para o podcast.
Os títulos dos dias ficam em `scripts/ano-cristiano-titulos.yml`.

## Programa de OCR no navegador

`https://sursum-catolico.github.io/biblioteca/ocr/` (fora do menu). Quem abre solta os PDFs, o programa lê e corrige
no próprio computador da pessoa, e as dúvidas são revisadas com a imagem ao lado do texto. Os PDFs não são enviados ao site.
Em **Baixar → Pasta para a Biblioteca** sai um .zip: descompacte e ponha a pasta em `livros/`.

O código está em `modelos/ocr/`. A cada publicação, `scripts/programa_ocr.py` junta a ele o vocabulário dos livros e as
correções aprovadas. `frequencias.json.gz` vem do projeto [wordfreq](https://github.com/rspeer/wordfreq) (dados CC BY-SA 4.0).

## Refazer o OCR de um livro

Vá em **Actions → Biblioteca → Run workflow** e escreva o nome da pasta do livro. Isso **apaga as páginas revisadas** e refaz tudo do zero,
então só faça antes de começar a revisão.

## Configuração única (primeira vez)

**Settings → Pages → Build and deployment → Source: GitHub Actions.**
O site fica em `https://<usuario>.github.io/<repositorio>/`.

## Domínio público — confira antes de publicar

- No Brasil e na Argentina, a obra entra em domínio público 70 anos após a morte do autor. Isso vale **também para o tradutor**.
- Edições modernas com notas, introdução ou atualização de texto podem ter direitos próprios. Prefira escaneamentos de edições antigas
  e registre em `edicao_origem` qual edição foi usada.

## Rodar no próprio computador (opcional)

Precisa de Python 3, Tesseract (com os idiomas), Poppler e Pandoc.

```
pip install pyyaml weasyprint
python scripts/ocr.py
python scripts/construir.py   # o site fica em dist/
```

## Idiomas do site

Os livros ficam sempre no idioma original. A interface (menus, botões, "Como colaborar") sai em
cada idioma listado em `idiomas:` no `biblioteca.yml`: o primeiro na raiz do site, os outros em
`/pt/`, `/en/`... Os textos estão em `textos-site.yml`. A página de cada livro usa o idioma do próprio livro.
Para publicar em inglês, acrescente `en` à lista (os textos já estão prontos).
