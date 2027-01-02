# Outras edições (testemunhos) — teste de 1/1/2027

`A069257100.txt`: Año Cristiano, enero, Madrid, Imprenta de la Compañía, 1818 (archive.org, texto do OCR deles).
Comparado por `scripts/testemunho.py` com `livros/ano-cristiano-01-enero` (París, 1864). Nada foi trocado no livro.

Resultado (3.794 dúvidas da página "Revisar"):
- 1.192: as duas edições trazem a mesma palavra; a dúvida pode cair
- 865: a edição de 1818 dá uma sugestão (659 em que a nossa palavra não existe, 206 em que pode existir)
- 1.737: continuam (trecho sem par em 1818, latim em coluna, só o acento diferente…)
- mais 995 prováveis erros que não estavam marcados como dúvida

Conferência na imagem, em amostra sorteada depois dos ajustes:
confirmadas 48 de 48 (letras; numa delas o acento não batia); sugestões 56 de 60; consultas 42 de 45;
erros fora das dúvidas 54 de 60. Por isso sugestão não é troca automática.

Erros típicos das sugestões: «æ» do latim lido como «e», acento (despreció/desprecio), palavra que mudou entre as edições.

`medir_enero.py` refaz as contas, a partir da raiz do repositório. Precisa de hunspell-es e do dicionário de latim
do npm (`dictionary-la`) em /tmp/la/package.
