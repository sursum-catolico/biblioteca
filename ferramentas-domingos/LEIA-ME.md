# Domingos (Croisset), tomo I — como as páginas foram feitas
Fonte: Madrid, Andrés Ramírez, 1785 (trad. Castellot), PDF do Google Books. Página do PDF = impressa + 6. Completo.
1. `ocr_kraken.py` (GitHub Actions) -> `linhas/`. 2. `montar.py`: colunas, margens, cabeçalhos.
3. `conferir.py` + `votar.py`: compara Kraken, Tesseract (spa_old+lat) e o texto do Google; latim bíblico pela Vulgata.
4. `gerar.py` grava as páginas; `titulos.py`, `mao.py` e `paginas_mao.py` têm o que foi conferido na imagem.
Os caminhos /home/claude/w são da pasta de trabalho. Depois que a revisão começar, NÃO rodar `gerar.py`: apaga as correções.
