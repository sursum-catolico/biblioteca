# Como foi montado o tomo III das Domínicas
1. `z.py` acha as duas colunas pela calha branca; `le.py` lê cada zona no seu idioma (Tesseract, modelos best e fast).
2. `gera.py` funde as leituras, confere o latim com a Vulgata Clementina e separa títulos e parágrafos.
3. `post.py` aplica as correções feitas à mão, olhando a imagem; `instala.py` grava `livros/dominicas-3-semana-santa`.

Não rodar de novo depois que a revisão começar: apaga as correções.
