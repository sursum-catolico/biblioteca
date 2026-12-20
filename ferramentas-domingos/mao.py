"""Consertos feitos à mão, vendo a imagem da página."""
# capitulares: página -> [(começo da linha como saiu do OCR, como é)]
_C = """3|N la|En la
17|L primero|El primero
24|NXcita|Excita
25|,,Despues|Despues
25|Asta|Hasta
32|Unque|1 Aunque
34|Stando|Estando
44|Xcita|Excita
46|TOdas|Todas
52|1 T A vida|1 La vida
54|L tercero|El tercero
65|TUrem|Aurem
66|A paz|La paz
74|Mamos|1 Amamos
76|¡EL quarto|El quarto
86|Xoita|Excita
88|DRocuremos|Procuremos
89|ANno|Anno
94|IInguna|1 Ninguna
95|(L hueco|El hueco
110|I somos|Si somos
118|Sí como|1 Así como
120|Omo|Como
129|»Tos|Dios
130|JOrotros|Nosotros
139|F Ste Domingocho|Este Domingo no
137|1 I queremos|1 Si queremos
149|»IIos|Dios
151|(O querais|No querais
157|IL Señor|1 El Señor
159|Omo|Como
168|Eus|Deus
168|Dios,|O Dios,
169|Rocurad|Procurad
176|154 Ues|1 Pues
177|A historia|La historia
186|N'Amiliam|Familiam
186|»(AS|Os
188|CObre|Sobre
194|Ué flaqueza|1 ¡Qué flaqueza
195|Omo|Como
204|DRæsta|Præsta
204|» Ios|Dios
205|,i La|La
205|? Osotros|Vosotros
210|Omo|Como
211|DDOR|1 Por
213|QE|Se
226|S suplicamos|Os suplicamos
227|Stas|Estas
235|y (VI|1 Si
237|L Domingo|El Domingo
248|Eus|Deus
251|S una|Es una
259|YRIO|1 No
260|L Domingo|El Domingo
272|ré como|Seré como
279|1CI|1 Si
281|HOy|Hoy
296|Resta|Præsta
296|Ec|Hæc
298|NOnvertios|Convertíos
305|1 I Mmo|1 Como,
306|Oro|Como
318|Eus|Deus
318|Dios,|O Dios,
318|TN|In
319|Regia los|Arregla los
324|C. Onsiderémos|Considerémos
326|rO omitas|1 No omitas
327|A Iglesia|La Iglesia
341|TNchoáta|Inchoáta
341|"L'Avoreced|Favoreced
341|LEC|Hæc
343|:DOR|¿Por
351|IE todos|1 De todos
352|ESTE|Este
365|IC|Hæc
365|LEC|Hæc
366|I te abs tuvieres|Si te abstuvieres
375|1TIO|1 No
377|L primer|El primer
390|Eus|Deus
390|Dios,|O Dios,
392|S exhortamos|Os exhortamos
399|TO atribuyamos|1 No atribuyamos
401|Omo|Como
408|COnvérte|Convérte
408|Onvertidnos|Convertidnos
408|JC|Hæc
409|O mismo|Yo mismo
413|N Onsidera|Considera
418|1TOR|1 Por
419|A Misa|La Misa
426|DEspice|Réspice
427|UN|In
428|Uanto|Quanto
435|I. AY|1. Hay
436|A Iglesia|La Iglesia
444|Ened|Tened
445|IN|In
446|Qué fin|¿A qué fin
448|IN|In
449|CJAbiendo|Habiendo
456|1. L|1. El
458|Introito|El Introito
463|Evotiónem|Devotiónem
464|TN|In
465|Odas|Todas
472|1RIO|1 No
474|y H Odos|Todos
479|Sto|Esto
479|21 Avoreced|Favoreced
479|Ac|Hæc
480|A justicia|La justicia
489|1. Onociendo|1. Conociendo
490|y IOdo|Todo
498|DOpulum|Pópulum
499|NVned|Tened
506|Asma|1 Pasma"""
CAPS = {}
for _l in _C.split("\n"):
    _n, _a, _b = _l.split("|"); CAPS.setdefault(int(_n), []).append((_a, _b))
NOTAS = {15: ["1. Cor. 3."], 37: ["Act. 3. 22.", "Act. 7.", "Joan. 4.", "Joan. 6."], 38: ["Isaiæ. 2.", "Joél."], 97: ["Joann. 1."],
 102: ["Rom. 2.", "Rom. 10.", "Joan. 1."], 104: ["1. Corint. 1."], 115: ["Joann. 20."], 154: ["Mar. 9.", "Joan. 11.", "Math. 9.", "Math. 21."],
 155: ["Luc. 8.", "2. Reg. 35.", "Psalm. 30."], 156: ["Psalm. 32.", "Psal. 33.", "Ps. 2.", "Psal. 124.", "Eccl. 32.", "Dan. 3.", "Ps. 72.", "Ps. 144."],
 241: ["Math. 10."], 254: ["2. ad Corint."], 276: ["Hebr. 6."], 283: ["2. Reg. 13.", "Job. 42."],
 284: ["Judiht 14.", "Esth. 4.", "Jerem. 2.", "Dan.", "Joan. 3.", "Mach. 3.", "Matt. 11."], 285: ["Lib. 1. ad Virg. laps. 8."], 307: ["Timoth. 1."],
 313: ["2. Paral. 32."], 340: ["Zac. 12."], 353: ["Exod.", "Levit 23."], 379: ["Her. 65.", "Ser. 37.", "Ser. 77. de Tem."], 380: ["Lib. 6.", "Ep. ad Marc."],
 382: ["Ep. ad Nep."], 383: ["Ser. 3. in Quad."], 386: ["Serm. 171. de diver."], 387: ["In Psalm. 99."], 388: ["Lib. 9. de Civ."], 460: ["Joan. 5."], 461: ["Apoc. 5.", "1. Cor. 5."]}
