"""Correções feitas à mão, olhando a imagem da página (títulos, capitulares, orações em latim, páginas manchadas)."""
import json,re
O,WS=json.load(open('out.json'))
T={int(n):'\n\n'.join(b) for n,b in O.items()}
falhas=[]
def s(n,a,b,flags=re.S):
    t,k=re.subn(a,lambda m:b,T[n],count=1,flags=flags)
    if not k: falhas.append((n,a[:60]))
    T[n]=t
COL=r'\[latin\].*?(?=\n\n\[castellano\])'
def orac(n,lat,depois=''):
    """troca o primeiro bloco latino depois de `depois`"""
    i=re.search(depois,T[n],re.S).end() if depois else 0
    t,k=re.subn(COL,lambda m:'[latin] '+lat.strip(),T[n][i:],count=1,flags=re.S)
    if not k: falhas.append((n,'orac'))
    T[n]=T[n][:i]+t
# ---- capitulares e começo de dia
s(3,r'^.*?# Domingo',"# Domingo"); s(3,r'\nE: domingo','\nEl domingo')
s(38,r'^.*?# M','# M'); s(38,r'\n[^\n]{1,9} ?Dóminum, virfliter age[^\n]*\ntuum, \S+ [Ss]ust[ií]ne','\nExpécta Dóminum, viríliter age: & confortétur cor\ntuum, & sústine')
s(54,r'\nE, intróito','\nEl intróito'); s(71,r'\nL\. proximidad','\nLa proximidad'); s(86,r'\nE, el oficio','\nEn el oficio')
s(108,r"\nTr\nEl sabado(.*?)'va",'\nEl sábado despues del domingo de Pasion se llamó va')
s(126,r'\nD esde','\nDesde'); s(131,r'\nA adMia[^\n]*',''); s(131,r'# Domingo de Ramos\n\nN\n','# Domingo de Ramos\n\n'); s(131,r'\s*T Y[^\n]*$','')
s(160,r'la ngiga de\neste dia es, ug Vivo; y» Herpo.compendio de las priptipoles','la misa de\neste dia es un vivo y tierno compendio de las principales')
s(160,r'intróito de, la','intróito de la'); s(160,r'tra jos que nada omiten para perderlo, Ninguna cosa;con-\nviene mejor\.á Jesucristo quagdo:estaba en vísperas de ser\nsacrificado[^\n]*','tra los que nada omiten para perderlo. Ninguna cosa con-\nviene mejor á Jesucristo quando estaba en vísperas de ser\nsacrificado.')
s(201,r'\nE es prop','\nEste es prop'); s(201,r'el gran due-\nla de la Jglesia porque este-es','el gran due-\nlo de la Iglesia; porque este es'); s(201,r'de las sacerdotes','de los sacerdotes'); s(201,r'de la ley:, las','de la ley, los'); s(201,r'pasa prender','para prender'); s(201,r'Jesucrista','Jesucristo')
s(234,r'\nE, juéves','\nEl juéves'); s(256,r'\nE viérnes','\nEl viérnes')
s(291,r'\nE, sábado(.*?)ma-\npor» se','\nEl sábado santo, que tambien se llama el sábado ma-\nyor, se'); s(291,r'uno de:\s+os dias','uno de\nlos dias')
# ---- propósitos e reflexões
s(15,r'\nn B M E ?n? ?\n','\n'); s(21,r'\nD\.\. se','\nDios se'); s(21,r'meus::: ne discésseris á me\. Salm\. ar\.','meus, ne discésseris á me. Salm. 21.')
s(69,r'\n13 E, cordura','\n1 ¿Es cordura'); s(69,r'mibi:','mihi:'); s(69,r'24\. u','24.'); s(69,r'ámove d me','ámove á me'); s(69,r'Señor Señor,, del camino de -la','Señor, del camino de la')
s(107,r'1 U na','1 Una'); s(125,r'\nI D\. todo','\n1 De todo'); s(125,r'reflextones','reflexiones'); s(168,r'\nA bandoné','\nAbandoné'); s(168,r'me berian','me herian')
s(185,r'\nM\. e porté','\nMe porté'); s(199,r'\nLl [^\n]*(?=\nI L)',''); s(199,r'\nI L\. sola','\n1 La sola'); s(199,r'sa-\n, Carnos una','sa-\ncarnos una'); s(199,r'\negamos\.muy inconsolables:\?','\nestamos muy inconsolables?'); s(199,r'tristeza; y; qué','tristeza, y qué')
s(199,r'tu mibi','tu mihi'); s(199,r'mi alma a','mi alma.')
s(219,r'\nE: hombre','\nEl hombre'); s(229,r'De la: pasion.*?Ur\n','#### De la pasion de nuestro Señor Jesucristo en la ciudad de Jerusalen.\n'); s(229,r'\nM La,\n','\n')
s(232,r'cargásteis cón','cargásteis con'); s(248,r'\nY\nPor eso bdy','\nPor eso hay'); s(255,r'\n1\n\n## P','\n## P')
s(289,r'\nHO á Lora[^\n]*',''); s(289,r'Quid synt[^\n]*',"Quid sunt plagæ istæ in médio mánuum tuárum? Zach. 13."); s(289,r"Corozeo';- Señor, y -estoy",'Conozco, Señor, y estoy'); s(289,r'lo que sig-\nnifican esas llagas en medio de: tus','lo que sig-\nnifican esas llagas en medio de tus')
s(289,r'Absit mihl.*?Gak 6[^\n]*','Absit mihi gloriári, nisi in cruce Dómini nostri Jesu\nChristi. Gal. 6.'); s(289,r'glotiarme en adelante- de','gloriarme en adelante de')
s(289,r'## Propósitos\n.*?(?=1 |[Ii]nspice|Loss fac|X L)','## Propósitos\n\n')
s(309,r'\nS i habeis','\nSi habeis'); s(315,r'temeria\. L','temeria.'); s(315,r'“1 L\. Iglesia','1 La Iglesia')
s(50,r'#### Del buen uso”[^\n]*','#### Del buen uso de las cruces.'); s(50,r'\nAN A\n\n',''); s(50,r"de' él\n[^\n]*\n[^\n]*\n",'de él\npor miedo de los judíos.\n')
s(47,r'bas acordado','has acordado'); s(47,r'cho 5 podrá','cho ¿podrá'); s(47,r'lo bizo','lo hizo')
s(99,r'^.{0,12}devocion á la','devocion á la')
# ---- meditação sem subtítulo marcado
s(18,r'## Meditacion\n\n## Meditacion\n\nNo hay','## Meditacion\n\n#### No hay'); s(18,r'retirarse\nJesuc','retirarse Jesuc')
s(82,r'\nSobre el modelo','\n#### Sobre el modelo'); s(251,r'\nSobre la institucion del santísimo Sacramento\.\n','\n#### Sobre la institucion del santísimo Sacramento.\n\n### Punto primero\n\n')
s(312,r'\(5 7[^\n]*','#### Sobre el misterio del dia.'); s(196,r'#### De la pasion[^\n]*','#### De la pasion de Jesucristo en el huerto.')
# ---- títulos das leituras
s(29,r'## La epístela[^\n]*','## La epístola es del cap. 3 del profeta Jonás'); s(63,r'## La epistola[^\n]*','## La epístola es del cap. 19 del libro del Levítico')
s(14,r'## La epistola','## La epístola'); s(78,r'## La oracion[^\n]*','## La oracion de la misa es la siguiente'); s(78,r'## La epístola[^\n]*','## La epístola es del cap. 3 del profeta Daniel')
s(103,r'San juan','San Juan'); s(142,r'\n[^\n]{0,3}\n+La epistola[^\n]*','\n## La epístola es del cap. 2 de San Pablo á los filipenses'); s(142,r'\nios, no','\nDios, no')
s(144,r'\nEl evangelio de la misa del dia.*?27\.+','\n\n## El evangelio de la misa del dia es la pasion de nuestro Señor Jesucristo segun San Mateo, cap. 26 y 27')
s(155,r'## El evangelio de la misa[^\n]*(\nde San Mateo[^\n]*)?','## El evangelio de la misa de la fiesta de ramos es del capítulo 21 de San Mateo')
s(167,r'## La oracion[^\n]*','## La oracion de la misa es la siguiente'); s(167,r'cap\. so del','cap. 50 del'); s(185,r'cap, 11','cap. 11')
s(187,r'segun\n\nSan Márcos[^\n]*','segun San Márcos, cap. 14 y 15'); s(216,r'^En la misa.*?siguiente,?','## En la misa de este dia se dicen dos principales oraciones. La que se dice ántes de la primera epístola es la siguiente')
s(217,r'La oracion: que se dice[^\n]*','## La oracion que se dice ántes de la segunda epístola es la siguiente'); s(217,r'## La segunda epístola[^\n]*','## La segunda epístola es del cap. 53 del profeta Isaías')
s(220,r'\nEl evangelio es la pasion.*?23\.','\n\n## El evangelio es la pasion de nuestro Señor Jesucristo segun S. Lúcas, capítulos 22 y 23')
s(246,r'## La epístola.*?Fratres: Con','## La epístola es del capítulo 11 de la primera carta de San Pablo á los corintios\n\n[latin] Fratres: Con'); s(246,r'vobis Hermanos: Quando os [JjIl]unteis en[^\n]*','vobis\n\n[castellano] Hermanos: Quando os junteis en')
s(250,r'^.*?& -evangelio es de\.\nJui diem "?festum',"Jesucristo; y se concluye que vale mas apartarse de\nJesucristo, que dexar los malos hábitos y la irdevocion.\nComprehende no solo la impiedad, sino tambien la ridi-\nculez de una tan sacrílega preferencia.\n\n## El evangelio es del cap. 13 de San Juan\n\n[latin] Ante diem festum"); s(250,'irdev','indev')
s(275,r'viér-\nDES SANO.*?Oséar\.','viér-\nnes santo.\n\n## La primera epístola es del cap. 6 del profeta Oséas'); s(275,r'\[latin\].*?(?=\n\n\[cast)','''[latin] Hæc dicit Dóminus: In tri-
bulatióne sua mané consúrgent
ad me: Veníte, & revertámur
ad Dóminum: quia ipse cepit,
& sanábit nos: percútiet, &
curábit nos. Vivificábit nos post
duos dies: in die tértia susci-
tábit nos, & vivémus in cons-
péctu ejus. Sciémus, sequémur-'''); s(275,r'\[castellano\] [^\n]*\nEsto dice"el Señor En su aflic ?\n','[castellano] Esto dice el Señor: En su aflic-\n'); s(275,r'\ndedos dias: al tercero Via','\nde dos dias: al tercero dia')
s(279,r'\nEl evangelio es de la pasion.*?\n(?=\n\[latin)','\n\n## El evangelio es de la pasion de nuestro Señor Jesucristo, segun San Juan, en los capítulos 18 y 19\n')
s(279,r'\[latin\] Is illo','[latin] In illo'); s(279,r'\njeres cum discípulis:','\nJesus cum discípulis')
s(304,r'ORACION\.\n\nO mni','## Oracion\n\nOmni') if re.search(r'ORACION\.\n\nO mni',T[304]) else s(304,r'O mnipotens','Omnipotens')
s(304,r'\nDa omnipotente','\nDios omnipotente'); s(304,r'Dominum,\. Ec,','Dóminum, &c.'); 
s(309,r'\n\nt\.\n\n\[latin\] La epístola.*?Fratres:','\n\n## La epístola es del cap. 3 de la carta de San Pablo á los colosenses\n\n[latin] Fratres:'); s(309,r'\[castellano\] 3 de la carta de San Pablo\ncolosenses\.\n','[castellano] '); s(309,r'in\nglória o','in\nglória.')
s(309,r'“vosotros con él en la gloria\.\nEE N OT 4\.\n','vosotros con él en la gloria.\n\n## Nota\n\n'); s(309,r'persuadir 4: los','persuadir á los'); s(309,r'que: estaban','que estaban'); s(309,'con pene de','con pureza de'); s(309,'nuestro Señor, Bic','nuestro Señor, &c')
# ---- orações (latim lido na imagem)
orac(14,'''Quæsumus omnípotens Deus,
famíliam tuam propítius rés-
pice, ut te largiénte, regátur
in córpore, & te servánte cus-
todiátur in mente. Per Dó-
minum nostrum, &c.''')
orac(29,'''Sanctífica, quæsumus Dómi-
ne, nostra jejúnia: & cunc-
tárum nobis indulgéntiam pro-
pítius largíre culpárum. Per
Dóminum nostrum, &c.''')
orac(45,'''Nostra tibi, Dómine quæsu-
mus, sint accépta jejúnia: quæ
nos & expiándo, grátia tua
dignos effíciant, & ad remé-
dia perdúcant ætérna. Per Dó-
minum nostrum, &c.''')
s(62,r'\n[^\n]*La oracion de la misa.*$','''

## La oracion de la misa de este dia es la siguiente

[latin] Sanctificáto hoc jejúnio, Deus
tuórum corda fidélium miserá-
tor illústra: & quibus devotió-

[castellano] O Dios misericordioso, alum-
bra los corazones de tus siervos
por medio de este santo ayuno, y''')
orac(63,'''nis præstas afféctum: præbe
supplicántibus pium benígnus
audítum. Per Dóminum nos-
trum, &c.''')
s(63,r'\[latin\] In did.*?srael, & dices','[latin] In diébus illis: Locútus est Dó-\nminus ad Móysem, dicens: Ló-\nquere ad omnem cœtum filiórum\nIsrael, & dices')
orac(78,'''Præsta quæsumus, omnípotens
Deus, ut dígnitas conditiónis
humánæ per immoderántiam
sauciáta, medicinális parsimó-
niæ stúdio reformétur. Per Dó-
minum nostrum, &c.'''); s(78,r'\[castellano\] eee[^\n]*\n','[castellano] ')
orac(100,'''Deus, in cujus passióne, se-
cúndum Simeónis prophetíam,
dulcíssimam ánimam gloriósæ
vírginis & matris Maríæ do-
lóris gládius pertransívit: con-
céde propítius; ut qui transfi-
xiónem ejus, & passiónem ve-
nerándo recólimus, gloriósis
méritis, & précibus ómnium
Sanctórum cruci fidéliter astán-
tium intercedéntibus, passiónis
tuæ efféctum felícem consequá-
mur. Qui vivis & regnas, &c.'''); s(100,r'reynas úc, E','reynas, &c.'); s(100,'E! evang','El evang')
orac(100,'''Córdibus nostris, quæsumus
Dómine, grátiam tuam benígnus
infúnde: ut peccáta nostra
castigatióne voluntária cohibén-
tes, temporáliter pótius mace-
rémur, quam supplíciis deputé-
mur ætérnis. Per Dóminum nos-
trum, &c.''',r'de este dia es la siguiente')
s(117,r'\nn O 685.*?\[latin\] La epístola es del cay\n','''

## La oracion de la misa es la siguiente

[latin] Profíciat, quæsumus Dómine,
plebs tibi dicáta piæ devotiónis
afféctu: ut sacris actiónibus eru-
díta, quantò majestáti tuæ fit
grátior, tantò donis potióri-
bus augeátur. Per Dóminum
nostrum, &c.

[castellano] Haced, Señor, que el pueblo
consagrado á vos crezca en de-
vocion, para que quanto mas gra-
to se haga á vuestra magestad
con santas obras, tanto merezca
recibir mayores dones de vuestra
bondad. Por nuestro Señor, &c.

## La epístola es del cap. 18 del profeta Jeremías

[latin] '''); s(117,r'\[castellano\] m\. 18[^\n]*\n','[castellano] '); s(117,r'\nÁ sacerdóte, neque consilium á','\na sacerdóte, neque consílium a'); s(117,r'a:otros','á otros')
orac(142,'''Omnípotens sempitérne Deus,
qui humáno géneri ad imitán-
dum humilitátis exémplum, Sal-
vatórem nostrum carnem sú-
mere, & crucem subíre fecísti:
concéde propítius; ut & pa-
tiéntiæ ipsíus habére documén-
ta, & resurrectiónis consórtia
mereámur. Per eúmdem Dómi-
num nostrum, &c.''')
orac(167,'''Da, quæsumus omnípotens
Deus: ut qui in tot advérsis
ex nostra infirmitáte defíci-
mus; intercedénte unigéniti
Fílii tui passióne respirémus.
Qui tecum vivit, & regnat in
unitáte, &c.'''); s(167,r'\[castellano\] eo De[^\n]*\n','[castellano] '); s(167,r'VOS, Ge','vos, &c'); s(167,r'\nTem\. 11[^\n]*','')
s(185,r'siguiente\n\nO ?mnipotens.*?&c\.','''siguiente

[latin] Omnípotens sempitérne Deus,
da nobis ita Domínicæ passió-
nis sacraménta perágere; ut
indulgéntiam percípere mereá-
mur. Per eúmdem Dóminum
nostrum, &c.

[castellano] Dios omnipotente y eterno, haz
que celebremos los misterios de la
pasion de nuestro Señor, de mo-
do que merezcamos conseguir el
perdon de nuestros pecados. Por
el mismo Jesucristo, &c.'''); s(185,r'\[latin\] In diéhur illis, dixit gere-','[latin] In diébus illis, dixit Jere-'); s(185,r'Mir\nMittamus','Mit-\ntamus')
orac(216,'''Præsta quæsumus omnípotens
Deus: ut qui nostris excéssi-
bus incessánter afflígimur, per
unigéniti fílii tui passiónem li-
berémur. Qui tecum vivit, &c.'''); s(216,r'\[latin\] Hac dicit Dóminus Deus: Di-\ncite fílie Sion: Ecce Salvátor\nJuur','[latin] Hæc dicit Dóminus Deus: Dí-\ncite fíliæ Sion: Ecce Salvátor\ntuus')
s(217,r'^.*?\n\n##','''[latin] láudem Dómini super ómnibus,
quæ réddidit nobis, Dóminus
Deus noster.

[castellano] hizo por nosotros el Señor Dios
nuestro.

##'''); orac(217,'''Deus, qui pro nobis fílium
tuum crucis patíbulum subíre
voluísti, ut inimíci à nobis ex-
pélleres potestátem: concéde
nobis fámulis tuis; ut resur-
rectiónis grátiam consequámur.
Per eúmdem Dóminum, &c.''',r'antes|ántes'); s(217,r'resur-\.\ncion\. Por el mismo éic ézc','resur-\nreccion. Por el mismo, &c'); s(217,'tu hi\njo','tu hi-\njo'); s(217,r'\nDámine, quis','\nDómine, quis')
DEUS='''Deus, à quo & Judas reátus
sui pœnam, & confessiónis suæ
latro præmium sumpsit: con-
céde nobis tuæ propitiatiónis
efféctum: ut sicut in passióne
sua Jesus Christus Dóminus
noster divérsa utrísque íntulit
stipéndia meritórum; ita nobis,
abláto vetustátis erróre, resur-
rectiónis suæ grátiam largiátur.
Qui tecum vivit & regnat, &c.'''
orac(246,DEUS,r'siguiente'); s(246,r"del hombre viejo, 'y nós'conced",'del hombre viejo, y nos conceda'); s(246,'nosotras\n','nosotros\n')
s(276,r'\nLa oracion que se dice.*$','''

## La oracion que se dice despues de esta primera epístola, es la siguiente

[latin] '''+DEUS+'''

[castellano] ¡O Dios! de quien Júdas recibió
el castigo de su pecado, y el La-
dron el premio de su confesion:
haznos sentir el efecto de tu mi-
sericordia, para que como nues-
tro Señor Jesucristo trató á en-
trámbos segun sus méritos; así
destruya lo que hay en nosotros
del hombre viejo, y nos conceda
la gracia de participar de su re-
surreccion, el que siendo Dios,
vive y reyna, &c.

## La segunda epístola es del cap. 12 del Exôdo

[latin] In diébus illis: Dixit Dómi-

[castellano] En aquellos dias: Dixo el Señor''')
s(276,r'\[latin\].*?(?=\n\n\[cast)','''[latin] que ut cognoscámus Dóminum:
quasi dilúculùm præparátus est
egréssus ejus, & véniet qua-
si imber nobis temporáneus,
& serótinus terræ. Quid fá-
ciam tibi Ephraim? quid fá-
ciam tibi Juda? misericórdia
vestra quasi nubes matutína,
& quasi ros manè pertrán-
siens. Propter hoc dolávi in
prophétis, occídi eos in ver-
bis oris mei: & judícia tua
quasi lux egrediéntur. Quia
misericórdiam vólui, & non sa-
crifícium; & sciéntiam Dei
plus quam holocáusta.''')
T[277]='''[latin] nus ad Móysen, & Aaron in
terra Ægypti: Mensis iste,
vobis princípium ménsium: pri-
mus erit in ménsibus anni. Lo-
químini ad univérsum cœtum
filiórum Israel: & dícite eis:
Décima die mensis hujus tol-
lat unusquísque agnum per fa-
mílias & domos suas. Sin au-
tem minor est númerus ut suf-
fícere possit ad vescéndum ag-
num, assúmet vicínum suum
qui junctus est dómui suæ, jux-
ta númerum animárum, quæ suf-
fícere possunt ad esum agni.
Erit autem agnus absque má-
cula, másculus, annículus: jux-
ta quem ritum tollétis & hæ-
dum. Et servábitis eum usque
ad quartamdécimam diem men-
sis hujus: immolabítque eum
univérsa multitúdo filiórum Is-
rael ad vésperam. Et sument
de sánguine ejus, ac ponent
super utrúmque postem, & in
superlimináribus domórum, in
quibus cómedent illum. Et edent
carnes nocte illa assas igni,
& ázymos panes cum lactúcis
agréstibus. Non comedétis ex
eo crudum quid, nec coctum
aqua, sed tantùm assum igni,
caput cum pédibus ejus & in-
testínis vorábitis. Nec rema-
nébit quidquam ex eo usque
manè. Si quid resíduum fúe-
rit, igne comburétis. Sic au-
tem comedétis illum: Renes
vestros accingétis, & calcea-
ménta habébitis in pédibus, te-
néntes báculos in mánibus, &
comedétis festinánter: est enim
phase (id est tránsitus) Dó-
mini.

[castellano] á Moyses y Aaron en la tierra
de Egipto: Este mes será para
vosotros el principio de los me-
ses: será el primero entre los
meses del año. Hablad á toda la
congregacion de los hijos de Is-
rael, y decidles: En el décimo
dia de este mes tome cada uno
un cordero para cada familia y
cada casa; y si el número es
menor del que pueda bastar pa-
ra comer el cordero, llamará
á su vecino que está junto á su
casa, segun el número de perso-
nas que sean suficientes para
comer el cordero: y el corde-
ro será sin mancha, macho, de
un año; y segun este rito, to-
mareis tambien un cabrito, y le
guardareis hasta el dia décimo-
quarto de este mes; y le inmola-
rá toda la multitud de los hijos
de Israel al anochecer. Y toma-
rán de su sangre, y la pondrán
sobre ámbos linteles, y sobre el
arquitrave de las casas en que le
coman. Y en aquella noche co-
merán las carnes asadas al fue-
go, y pan ázimo, con lechugas
silvestres. No comereis nada de
él crudo, ni cocido en agua, si-
no solamente asado al fuego: co-
mereis la cabeza de él, y los
pies y los intestinos. Y no que-
dará nada para el dia siguien-
te: si sobrare algo, lo quemareis
con fuego, y lo comereis de es-
ta manera: ceñireis vuestros la-
dos, y tendreis vuestros pies cal-
zados con sandalias, y en vues-
tras manos tendreis báculos, y
comereis de priesa: porque es
la phase, (esto es el tránsito) del
Señor.'''
s(278,r'^.*?A mas del','''## Nota

Los judíos empezaban cada mes con la nueva luna.
El mes de que aquí se habla, es el que llamaban nisan,
que empezaba con la luna de marzo. Quiere Dios que en
adelante sea este para los israelitas el primer mes del
año, en memoria de su milagrosa libertad, la qual suce-
dió el catorce de su luna, y por consiguiente el catorce
de marzo.”

## Reflexiones

A mas del'''); s(278,r"epístola,\.hay tambien otro sentido que es moral\. “Todo es\nmisterioso en! esta descripcion de-las ceremonias que ha-,\nbian.*?\nquief",'epístola, hay tambien otro sentido que es moral. Todo es\nmisterioso en esta descripcion de las ceremonias que ha-\nbian de acompañar á la comida del cordero pascual. Si\nquief'); s(278,r'quiefé Dios: qué esta” víctitna','quiere Dios que esta víctima'); s(278,r'séa sin mancha, nd pidé ménos pureza inocencia','sea sin mancha, no pide ménos pureza é inocencia')
orac(308,'''Deus, qui hanc sacratíssimam
noctem glória Domínicæ re-
surrectiónis illústras: consér-
va in nova famíliæ tuæ pro-
génie adoptiónis spíritum quem
dedísti: ut córpore & mente''')
orac(309,'''renováti, puram tibi exhíbeant
servitútem. Per eúmdem Dó-
minum nostrum, &c.''')
# ---- página 159 (muito manchada)
s(159,r'^.*$','''Viva el hijo de David: bendito sea el que viene en el nom-
bre del Señor: vítor en lo mas alto de los cielos.

Etiam si oportúerit me mori tecum, non te negábo. Mat-
th. 26.

Señor, aunque me sea preciso morir, no te negaré jamas.

## Propósitos

1 Puede decirse que todas las fiestas solemnes, y espe-
cialmente todos los dias de comunion, son una especie de
triunfo para Jesucristo. Ese concurso tan exemplar de los
fieles en el templo, esa solemnidad magestuosa del oficio
divino, la magnificencia con que la Iglesia celebra las
grandes fiestas, son un tributo de respeto, de honor, de
religion y de reconocimiento que pagamos al Señor: nada
omitas para contribuir á él lo mas que pudieres con tus
deseos, con tu devocion, con tu fervor, y singularmen-
te con el exercicio de los actos de religion y buenas obras:
la modestia, la reverencia, la devocion y el respeto de
cada uno en particular, contribuyen mucho á estas santas
solemnidades: procura tener en ello mas parte que nin-
gun otro, y sobre todo no se te pase dia alguno de la se-
mana santa, sin santificarlo con nuevas buenas obras, y
nuevos exercicios de devocion.

2 Jesucristo hace su entrada en ti quando comulgas:
esta entrada debe ser triunfante. No cedas en amor, en
culto y en adoracion al pueblo judáico. Pero no quiera
Dios que esta entrada triunfante de Jesucristo en ti sea
un preludio de su pasion y de su muerte, como lo fué la
que hizo el Salvador en Jerusalen entre las aclamaciones
del pueblo. No obligues al hijo de Dios á salir de ti para
irse á hospedar á otra parte. Detenle en ti despues de la
comunion con tu devocion y tu fervor: apártate de hoy
en adelante de las ocasiones de negarlo: destiérrate para
siempre de esos concursos y de esas juntas donde se hace
profesion de no conocerlo. Haz que su mansion en tu al-
ma le sea dulce y agradable, lo que conseguirás con tu
amor, con tu inocencia, y con la reforma de tus cos-
tumbres.''')
# ---- linhas soltas junto às colunas
def fim(n,lat,cas,pad):
    '''tira o resto solto (pad) e põe a linha no fim de cada coluna'''
    s(n,pad,''); a,b=T[n].rsplit('\n\n[castellano]',1); T[n]=a.rstrip()+'\n'+lat+'\n\n[castellano]'+b.rstrip()+'\n'+cas
s(49,r'\n\nFRIA AT.*$',''); s(49,r'\nPO A AR 1',''); s(49,r'se quedó en Galilea\.|se-quedó en Galilea\.','se quedó en Galilea.\nPero luego que sus hermanos fué-')
if 'nondum implétum est' not in T[49][-2500:]: pass
s(78,r'\nA E Aa mat\nin con$',''); s(78,r'ceoiiMoSs','seguimos'); s(78,'quete agrade','que te agrade')
s(103,r'\n\npontífices, & fariseos.*$',''); s(103,r'\n\n\[castellano\] En aquel',"\npontífices, & pharisǽi concílium\n\n[castellano] En aquel"); T[103]=T[103].rstrip()+'\npontífices y fariseos concilio con-'
fim(155,'arbóribus, & sternébant in','mino; y la muchedumbre que iba',r'\n+erbóribus,.*$')
s(170,r'fervor M su religion tantos,','fervor y su religion tantos'); s(170,r'\nEl evangelio es del cap\. 12 de San Juan\.*','\n\n## El evangelio es del cap. 12 de San Juan')
s(229,r'^vidébant.*?(?=\n\n)','''[latin] vidébant quæ fiébant, percutién-
tes péctora sua revertebántur.

[castellano] las mugeres que le habian segui-
do desde Galilea, estaban retira-''')
s(276,r'\[castellano\] mo la lluvia de otoño y la de pai-\nmavera viene á la tierra ¿','''[castellano] mos al Señor para conocerle: su
venida está preparada como la
aurora, y vendrá á nosotros co-
mo la lluvia de otoño y la de pri-
mavera viene á la tierra. ¿'''); s(276,r'^.*?\[latin\]','[latin]')
fim(279,'bat autem & Judas, qui tra-\ndébat eum, cum ipsis. Ut ergo','pues, que les dixo: Yo soy, re-\ntrocediéron y cayéron en tierra.',r'\n+4JIg1.*$')
s(283,r'^.*?Exívit','''[latin] ad eum, & dicébant: Ave rex
Judæórum, & dabant ei álapas.
Exívit'''); s(283,r'per\npurpureum vestiméntum 3\) & dic\neis','& pur-\npúreum vestiméntum:) Et dicit\neis:'); s(283,r'\[castellano\] AUT[^\n]*\nle; traygo','[castellano] Salió, pues, otra vez Pilatos\nafuera, y les dixo: He aquí os\nle traygo')
s(283,r'sam\. Exivit','sam. (Exívit'); s(283,r'hunc mag-\nis timuit.*?dixit ad Jesum: Unde, es, 13\.','hunc ser-\nmónem magis tímuit. Et ingrés-\nsus est prætórium íterum: &\ndixit ad Jesum: Unde es tu?'); s(283,r'¡amado Látostotros','llamado Litostrotos'); s(283,r'non de\.\ndedit','non de-\ndit'); s(283,r'autem audiss-\net bos','autem cùm au-\ndísset hos')
s(283,r'Litbádgr\nAraioj','Lithós-\ntrotos'); s(283,r'hora quasi dic- ?it Ju-','hora quasi sexta, & dicit Ju-'); s(283,r'\ns dixo: He','\nles dixo: He'); s(283,r'gPixoles','Díxoles')
T[284]='''[latin] dæis: Ecce rex vester. Illi au-
tem clamábant: Tolle, tolle, cru-
cifíge eum. Dicit ei Pilátus: Re-
gem vestrum crucifígam? Res-
pondérunt pontífices: Non ha-
bémus regem, nisi Cæsarem.
Tunc ergo trádidit eis illum ut
crucifigerétur. Suscepérunt au-
tem Jesum, & eduxérunt. Et
bájulans sibi crucem exívit in
eum, qui dícitur Calváriæ, lo-
cum, hebráice autem Gólgotha:
ubi crucifixérunt eum, & cum eo
álios duos hinc, & hinc, mé-
dium autem Jesum. Scripsit
autem & títulum Pilátus, &
pósuit super crucem. Erat au-
tem scriptum: JESUS NAZARE-
NUS REX JUDÆORUM. Hunc er-
go títulum multi Judæórum le-
gérunt: quia propè civitátem
erat locus, ubi crucifíxus est
Jesus: & erat scriptum hebrái-
cè, græcè, latínè. Dicébant er-
go Piláto pontífices Judæórum:
Noli scríbere, rex Judæórum:
sed quia ipse dixit: Rex sum
Judæórum. Respóndit Pilátus:
Quod scripsi, scripsi. Mílites
ergo cum crucifixíssent eum, ac-
cepérunt vestiménta ejus, (&
fecérunt quátuor partes: uni-
cuíque míliti partem) & túni-
cam. Erat autem túnica incon-
sútilis désuper contéxta per to-
tum. Dixérunt ergo ad ínvicem:
Non scindámus eam, sed sortiá-
mur de illa cujus sit. Ut scrip-
túra implerétur, dicens: Partí-
ti sunt vestiménta mea sibi: &
in vestem meam misérunt sor-
tem. Et mílites quidem hæc fe-
cérunt. Stabant autem juxta cru-
cem Jesu mater ejus, & soror
matris ejus María Cléophæ, &

[castellano] vuestro rey. Pero ellos clamaban:
Quita, quita, crucifícale. Díxo-
les: ¿A vuestro rey tengo de cru-
cificar? Respondiéron los pontí-
fices: No tenemos mas rey que
al César. Entónces, finalmente,
se le entregó para que le crucifi-
casen. Tomáron, pues, á Jesus y
le sacáron. Y él, llevando su pro-
pia cruz, salió á aquel lugar que
se llama lugar de la Calavera, y
en hebreo Gólgotha, en donde le
crucificáron, y juntamente con él á
otros dos, uno á un lado y otro al
otro, y en medio á Jesus. Pilatos
escribió un cartel, y le puso so-
bre la cruz. Y en él estaba escri-
to: JESUS NAZARENO, REY DE LOS
JUDIOS. Leyéron, pues, este cár-
tel muchos de los judíos, porque
el sitio donde fué crucificado Je-
sus estaba junto á la ciudad. Y
estaba escrito en hebreo, en grie-
go y en latin. Decian, pues, á Pi-
latos los pontífices de los judíos:
No escribas Rey de los judíos, si-
no que el dixo: Soy Rey de los
judíos. Respondió Pilatos: Lo
que escribí, escribí. Los soldados,
pues, habiéndole crucificado, to-
máron sus vestidos, (é hiciéron
quatro partes, para cada solda-
do su parte) y la túnica. La túni-
ca era sin costura, texida toda
desde arriba á baxo. Dixéronse
mútuamente: No la partamos, si-
no sorteémosla á ver á quién le
toca, para que se cumpliese la
Escritura, que dice: Repartiéron
entre sí mis vestidos, y sobre mi
vestido echáron suertes: y los
soldados hiciéron esto ciertamen-
te. Junto á la cruz de Jesus esta-
ba su madre, y la hermana de su
madre, María de Cleofas y Ma-'''
s(309,r'tambien\n\nvosotros con él en la gloria\.','tambien\nvosotros con él en la gloria.')
s(311,r'\[latin\]','## El evangelio es del cap. 28 de San Mateo\n\n[latin]')
s(312,r'\n+vobis, — anticipo\.',''); s(312,r'he aqui que os lo','he aquí que os lo\nanticipo.')
s(313,r'\nto o PED;\n','\n')
s(160,r'## La epístola de la misa de este dia se ha tomado del pa\n+sage','La epístola de la misa de este dia se ha tomado del pa-\nsage')
s(312,r'^\[latin\] eum vidébitis\. Ecce prædíxi','[latin] eum vidébitis. Ecce prædíxi\nvobis.')
s(311,r'\ncordero[^\n]*\nEl aman[^\n]*','\ncordero.'); s(311,r'\[latin\][^\n]*\n','[latin] '); s(311,'venit|ve-\nnit Máría','ve-\nnit María')
s(49,r'tempus\.\nHEus[^\n]*','tempus\nnondum implétum est. Hæc cùm'); s(49,'Sc-\nenopegia','Sce-\nnopégia'); s(49,r'\nstaba, pues','\nEstaba, pues'); s(49,r'Taber-\nháculos','Taber-\nnáculos')
s(50,r'Quia Bonus eii.*?(?=\n\n\[cast)','Quia bonus est. Alii autem di-\ncébant: Non, sed sedúcit tur-\nbas. Nemo tamen palàm loque-\nbátur de illo propter metum Ju-\ndæórum.'); s(50,r'\nues, le buscaban én el dia de\nE fiesta','\npues, le buscaban en el dia de\nla fiesta')
s(160,r'llenq::de: sali-\nvas, y ba£to de oprobrios en el dia desu','lleno de sali-\nvas, y harto de oprobrios en el dia de su'); s(160,r'con tanta gruclz\ndad','con tanta cruel-\ndad'); s(160,r'los-demogios-,- y ¡perse-','los demonios, y perse-'); s(160,r'á de la conspiracion','ú de la conspiracion')
# ---- geral
P={}
for n,t in T.items():
    t=re.sub(r',? (?:ác»? )?(?:Gc|Óc|Cc|úc|ác|Ec|Sc|Bic|dica|ézc)[.,](?=\s|$)',', &c.',t)
    t=re.sub(r'^I (?=[A-ZN¿¡])','1 ',t,flags=re.M)
    t=re.sub(r"(?<=\w)['‘’](?=\s|\w)|(?<=\s)['‘’](?=\w)",'',t) ; t=re.sub(r"[«»^*_{}|\\]",'',t)
    t=re.sub(r'(?<=\w)[.:] ?(?=-\n)','',t); t=re.sub(r' +([,.;:?!])',r'\1',t); t=re.sub(r',,+',',',t); t=re.sub(r'([,;:])\.(?=\s)',r'\1',t)
    t=re.sub(r'(?<=[a-záéíóú]):-(?= )',':',t); t=re.sub(r'\n[^\w\n]{1,6}(?=\n|$)','',t)
    t=re.sub(r'\b([Ff])esu(?=s|cris|\b)','Jesu',t); t=re.sub(r'\bJglesia','Iglesia',t); t=re.sub(r'\bferusalen','Jerusalen',t)
    t=re.sub(r'(?<!#)(^| )-(?=\w)',r'\1',t,flags=re.M); t=re.sub(r'(?<=[a-z]),(?=[a-záéíóú])',', ',t); t=re.sub(r'(?<=[a-záéíóú])\.(?=[a-záéíóú])',' ',t); t=re.sub(r'(?<=[a-z])([;:])(?=[a-záéíóú])',r'\1 ',t)
    t=re.sub(r'(?<=[a-záéíóú,;]) [43][.:]?(?=\s(?:[a-záéíóúñ]|Dios|Jesu|Pil))',' á',t)
    t=re.sub(r'\n+(#{1,4} [^\n]*)\n+',r'\n\n\1\n\n',t); t=re.sub(r'\n+(#{1,4} [^\n]*)\n+',r'\n\n\1\n\n',t)
    t=re.sub(r'\n{3,}','\n\n',t); t=re.sub(r' {2,}',' ',t); t=re.sub(r' +\n','\n',t)
    P[n]=t.strip()+'\n'
# palavra-guia que sobrou no pé da página
for n in range(3,317):
    L=P[n].rstrip().split('\n'); u=L[-1]; m=re.search(r'(\w{2,})-?\W*$',u); pr=re.search(r'\w+',re.sub(r'^\[\w+\] ','',P[n+1]))
    if len(L)>2 and not u.startswith(('[','#')) and (len(u)<16 and m and pr and pr[0].lower().startswith(m[1].lower()) and len(u.split())<=3 or len(u)<=4): P[n]='\n'.join(L[:-1]).rstrip()+'\n'; print('pé',n,u)
# vocabulário: acento espúrio e letras trocadas, só quando há uma única palavra conhecida possível
exec(open('gera.py').read().split('# ---------- escolha')[0].replace('json.load(open(f)) for f in','json.load(open(f)) for f in'))
porsa={}; BONS='véz milagrós tús vóz altarés amár háce antiguó débe todó cómer crúz proféta esás puntó esós jucristó jesucristó siñó diciéndo'.split()
for w,k in F.items():
    if k>=15 and w.isalpha(): porsa.setdefault(sa(w),[]).append((k,w))
TR=[('b','h'),('h','b'),('e','c'),('c','e'),('f','s'),('t','l'),('l','t'),('u','n'),('n','u'),('j','i'),('d','á'),('1','l'),('a','n'),('o','c'),('i','l'),('4','a'),('g','q'),('r','t'),('t','r'),('a','s'),('m','in'),('rn','m'),('in','m'),('ti','n')]
trocas=Counter()
def conserta(m):
    w=m[0]; l=w.lower()
    if len(l)<3 or F[l]>1 or own[l]>3 or Vv[nl(l)]: return w
    if l in('glésia','ties','nió','nain','lló','tara','algú','guid','jámas'): return w
    c=[(k,x) for k,x in porsa.get(sa(l),[]) if x!=l and (len(re.findall('[áéíóúü]',l))>1 or l in BONS)]
    if not c:
        c=[]
        for a,b in TR:
            i=l.find(a)
            while i>=0:
                x=l[:i]+b+l[i+len(a):]
                if F[x]>=40: c.append((F[x],x))
                i=l.find(a,i+1)
        if len(l)<4 or len({x for _,x in c})!=1: return w
    x=max(c)[1]; trocas[(l,x)]+=1
    return x.capitalize() if w[0].isupper() else x
for n in P:
    t=P[n].replace('$','').replace('*','')
    t=re.sub(r'(?<=[a-záéíóú])[—–-][.,:;]*\n([A-ZÁÉÍÓÚ])(?=[a-z])',lambda m:'-\n'+m[1].lower(),t)
    b=t.split('\n\n')
    for i,x in enumerate(b):
        if x.startswith('[latin]'): continue
        b[i]=re.sub(r'(?<![\w-])(?<!-\n)[^\W_]+(?![\w-])',conserta,x)
    P[n]=re.sub(r'^## ','### ','\n\n'.join(b),flags=re.M)
print(len(trocas),sum(trocas.values()),list(trocas)[:150])
# a página continua o parágrafo da anterior?
novos=[]
for n in P:
    ini=WS[str(n)][1]; b=P[n]
    ant=P.get(n-1,'').strip()
    if ini or n==3 or (ant and ant[-1] in '.!?”' and re.match(r'[A-Z¡¿\d]',b) and ant.split('\n')[-1][-1]!='-' and len(ant.split('\n')[-1])<46): novos.append(n)
novos=[n for n in novos if not P[n].startswith(('[','#'))]
P[317]='''tianas liberalidades provees á tan estrechas necesidades!
Una limosna abundante, dada con este espíritu, es un
manantial de bienes para la otra vida, y aun para esta.

FIN DEL TERCER TOMO.
''' if 1 else ''
json.dump([P,novos],open('final.json','w'),ensure_ascii=False)
print('falhas',falhas); print('novos',novos)
