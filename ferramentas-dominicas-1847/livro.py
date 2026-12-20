"""Escreve os quatro tomos em livros/."""
import json,re,subprocess,sys,shutil
from pathlib import Path
from gerar import *
from mapa import seq
from lacunas import monta
REPO=Path('/home/claude/biblioteca');sys.path.insert(0,str(REPO/'scripts'))
import confianca
INI={ # começo de cada dia: as capitulares não saem no OCR
'a10':('Si bien','nos propusimos'),'a16':('El domingo','y los'),'a22':('El primer','siástico,'),'a33':('Estando todo','al culto'),'a45':('El tercer','segundo antes'),'a59':('El cuarto','mero antes'),'a71':('El espacio','fanía se'),'a87':('Como el espacio','la Epifanía,'),'a99':('Este domingo','sabe que'),'a112':('Como el dia','domingos despues'),'a123':('Ninguna cosa','Como es'),'a135':('Como el dia','al catorce'),'a146':('Se llama','preceden al'),'a162':('El domingo',None),'a178':('El domingo','Iglesia que'),'a191':('Empezamos hoy,','tiempo de'),'a207':('Como el ayuno','las enfermedades'),'a220':('La Iglesia','hijos, empeñada'),'a235':('Este dia','cunstancia del'),'a251':('El primer','con una'),'a267':('Como nada','nitencia, al'),'a279':('La misa','mo 89:'),'a290':('La Iglesia','témporas de'),'a305':('El introito','to del'),'a315':('Todos los','rarnos una'),'a326':('Todo es','tivo en'),
'a346':('Este segundo','de muchos'),'a357':('La misa','Tened misericordia'),'a368':('La Iglesia','del salmo'),'a379':('El introito','versículos del'),'a392':('La Iglesia','to de'),'a404':('El introito','sículo del'),'a419':('Es tanta','gelio de'),'a437':('Comunmente se','el domingo'),'a453':('Como la','que se'),'a468':('El introito','cion que'),'a480':('Llamábase antiguamente','nes, á'),'a494':('Siempre se','como el'),'a506':('Puede decirse','y que'),'a523':('Llámase este','Evangelio contiene'),'a537':('Siempre ha','una solemnidad'),'a553':('Cuanto mas','gidas y'),'a573':('Obligado David','Jerusalen, abandonado'),'a591':('Llámase este dia el','sa del'),'a607':('La intencion','parnos en'),'a615':('En este','una imágen'),'a631':('Considerando la','Pascua como'),
'b10':('Siempre se','oficio, en'),'b29':('Como es','concurre tambien'),'b42':('Esperad al','nas, y'),'b56':('El introito','uno de'),'b70':('La proximidad','y del'),'b84':('La Iglesia','un modo'),'b89':('En muchas','sion de'),'b104':('El sábado','cante en'),'b124':('Pocos domingos','que el'),'b151':('Como la','la contemplacion'),'b164':('Al paso que se','de obra'),'b188':('En este','que en'),'b218':('En todos','solemnes de'),'b239':('El Viernes','Viernes á'),'b271':('El Sábado','ha mirado'),
'b298':('Este es','celebremos este'),'b319':('Hase dicho','fiesta compuesta'),'b336':('La solemnidad','de la'),'b349':('Este domingo','fin de'),'b365':('Llámase comunmente','tor, en'),'b376':('Todo el','que inspira'),'b390':('En los','institucion de'),'b406':('Nada particular','todo el'),'b421':('Parece que','sion que'),'b434':('Los tres','preceden inmediatamente'),'b450':('La fiesta','celebracion del'),'b470':('El domingo','una continuacion'),'b482':('La fiesta','tecostes judaica.'),'b503':('La semana','octava, se'),'b516':('Como las','solemnidad y'),'b529':('La fiesta','sumacion de'),'b544':('La festividad','ristía, no'),'b570':('Este domingo','lemne del'),'b584':('Las fiestas','solemnidad dura')}
NOMES=dict(adviento='Adviento',cuaresma='Cuaresma',navidad='Navidad',epifanía='Epifanía',epifania='Epifanía',septuagésima='Septuagésima',sexagésima='Sexagésima',quincuagésima='Quincuagésima',ceniza='Ceniza',pasion='Pasion',ramos='Ramos',pascua='Pascua',cuasimodo='Cuasimodo',san='san',josé='José',ascension='Ascension',señor='Señor',señora='Señora',nuestro='nuestro',jesucristo='Jesucristo',pentecostes='Pentecostes',trinidad='Trinidad',santísima='Santísima',santísimo='Santísimo',santisimo='Santísimo',sacramento='Sacramento',corpus='Corpus',christi='Christi',dios='Dios',resurreccion='Resurreccion',témporas='Témporas',temporas='Témporas',samaritana='Samaritana',dolores='Dolores',vírgen='Vírgen',virgen='Vírgen',compasion='Compasion',octava='Octava',patrocinio='Patrocinio',iii='III',santo='Santo',tomás='Tomás',tomas='Tomás',aquino='Aquino',ambrosio='Ambrosio',gregorio='Gregorio',miercoles='miércoles',sabado='sábado',ss='SS',sto='Santo',pange='Pange',gloriosi='gloriosi')
def caso(t):
    t=re.sub(r'-\n','',t).replace('\n',' ').replace('(*)','').strip(' .,·');t=re.sub(r'\bN\. ?S\. ?','nuestro Señor ',t)
    t=re.sub(r'[^\W\d_]+',lambda m:NOMES.get(m[0].lower(),m[0].lower()),t);t=re.sub(r'\s+([,;.])',r'\1',t)
    return re.sub(r'^(himno|secuencia)\W+Santo\W+Tom',lambda m:m[1].capitalize()+' de santo Tom',t,flags=re.I) if re.match('(?i)himno|secu',t) and 'omás' in t else t[:1].upper()+t[1:]
from remendos import PATCH,GERAL
usados=set()
VERSO_INI=re.compile(r'HIMNO|SECUENCIA|LETRILLAS')
LIXO=re.compile(r'^\W*\d{2,3}\W+[A-ZÁÉÍÓÚ .]+$|NOV[IÍ]SIMO|AÑO CRIST|EJERCICIOS DEV|TODOS LOS DOM|FIESTAS MOVIBLES\.?$|\bABAD\b|\bGAB|\bADA|^A?DAL|^AL\.|what')
def limpa(t,latim=False):
    t=re.sub(r'\s+([,.;:?!»)])',r'\1',t) if not re.search(r'\n[,.;:]',t) else t
    t=re.sub(r',\s*,',',',t);t=re.sub(r';;+',';',t);t=re.sub(r'::+',':',t);t=re.sub(r'(?<!\.)\.\.(?!\.)','.',t);t=t.replace('R).','℟.').replace('R)','℟.')
    t=re.sub(r'(?<=\w)>+\.?»','.»',t).replace('>»','»').replace('«<','«');t=re.sub(r'[<>|_~=•⚫單`"“”]|[+}]$|(?<=\w\.)[+•]','',t);t=re.sub(r'& ?(?=[a-zá-ú])','¿',t) if not latim else t
    t=re.sub(r'(?<=[^\W\d])-(?=[^\W\d])',' ',t)
    if latim:t=re.sub(r'\bel\b','et',t);t=re.sub(r'\bEl\b','Et',t)
    t=re.sub(r',1,',',',t)
    if not latim:
        t=re.sub(r'(?<=[a-zá-ú]{4})(?<!vers)\. (?=[a-zá-ú])',' ',t)
        t=re.sub(r'(?<=[a-zá-ú,] )[51]\. (?=[A-ZÁ-Ú][a-zá-ú])','S. ',t);t=re.sub(r'\bS (?=[A-Z][a-zá-ú]+)','S. ',t)
        t=re.sub(r'(?m)^(\d)\s?\.?\s*(?=[¿¡A-ZÁ-Ú])',r'\1 ',t)
    t=re.sub(r' - ',' — ',t);t=re.sub(r' -(?=\n|$)','-',t);t=re.sub(r'(?<=[.?!])-(?=[A-ZÁ-Ú¿¡])',' — ',t)
    t=re.sub(r'([¿¡]) ',r'\1',t);t=re.sub(r'(?<=\w)([;:])(?=[A-Za-zÁ-Úá-ú¿¡])',r'\1 ',t);t=re.sub(r' {2,}',' ',t)
    return re.sub(r'(?m)^ +| +$','',t)
def verso(ls,c):
    xs=sorted(l['x'] for l in ls);est=[];at=None;ant=None
    for l in ls:
        v=sorted(m['x'] for m in ls if abs(m['y']-l['y'])<420);mg=v[len(v)//5] if len(v)>4 else v[0]
        if len(v)>4 and v[len(v)//5]-v[0]>12 and sum(x<v[0]+10 for x in v)>1:mg=v[0]
        d=l['x']-mg;t=limpa(l['tx'],c==1)
        if re.match(r'\W*Am[eé]n\W*(Al|$)',t) and est:est[-1].append(t);continue
        if d>=46 and est:
            p=est[-1][-1];est[-1][-1]=p[:-1]+t if p.endswith('-') else p+' '+t;continue
        if not est or 12<d<46:est.append([t])
        else:est[-1].append(t)
    if c==1:return ['\n'.join('| *'+v+'*' for v in e) for e in est]
    return ['\n'.join('| '+v for v in e) for e in est]
def troca_ini(tx,ini,k):
    if ini is None:return tx
    lt=[(i,c.lower()) for i,c in enumerate(tx) if c.isalnum()];z=''.join(c for _,c in lt)
    alvo=''.join(c for c in ini.lower() if c.isalnum());ult=''.join(c for c in ini.split()[-1].lower() if c.isalnum())
    q=z.find(alvo,0,len(alvo)+14);e=q+len(alvo) if q>=0 else z.find(ult,0,len(alvo)+14)+len(ult) if z.find(ult,0,len(alvo)+14)>=0 else -1
    if e<0:print('  capitular?',k,ini,'|',tx[:60]);return tx
    r=tx[lt[e-1][0]+1:].lstrip();return ini+(' ' if r[:1].isalnum() or r[:1] in '¿¡(«' else '')+(r.lstrip(',. ') if ini[-1] in ',.:' else r)
estado={'v':False}
def pagina(k):
    B,ls=blocos(k);out=[];novo=False;notas=[];cap=0;i=0
    if k=='a557' and B and B[0][0]=='dia':B=B[1:]
    if estado['v'] and B and B[0][0] in'12':novo=True
    # linha solta no alto que pertence à coluna da direita
    if len(B)>1 and B[0][0]=='p' and len(B[0][1])==1 and B[1][0]=='2' and B[0][1][0]['x2']-B[0][1][0]['x']<660:B=[['2',B[0][1]+B[1][1],False]]+B[2:]
    # fim de parágrafo curto tomado por coluna
    for q in range(1,len(B)):
        if q<len(B) and B[q][0]=='1' and B[q-1][0]=='p' and len(B[q][1])<=2 and not re.search(r'[.?!:»)…;*]\W*$',B[q-1][1][-1]['tx']) and not B[q][1][0]['tx'][:1].isupper():
            B[q-1][1].extend(B[q][1]);B[q][0]='x'
            if q+1<len(B) and B[q+1][0]=='2' and len(B[q+1][1])<=2:B[q-1][1].extend(B[q+1][1]);B[q+1][0]='x'
    B=[b for b in B if b[0]!='x']
    while i<len(B):
        b=B[i];tp=b[0]
        if tp in'12':
            j=i;grp={'1':[],'2':[]}
            while j<len(B) and B[j][0] in('1','2'):grp[B[j][0]]+=B[j][1];j+=1
            if estado['v']:
                for c in'12':
                    if grp[c]:out+=verso(grp[c],int(c) if k!='b569' else 2)
            else:
                for c,m in(('1','[latín]'),('2','[castellano]')):
                    if grp[c]:out.append(m+' '+limpa('\n'.join(l['tx'] for l in grp[c]),c=='1'))
            i=j;continue
        t=texto(b[1])
        if i==0 and tp in('p','dia') and b[1][0]['y']<150 and re.fullmatch(r'\W*(DE|DEL|DOMINGO|SANTO|LA) ?[A-ZÍÓÉÁ ]*\W*',t):i+=1;continue
        if k!='a12' and tp in('p','dia') and all(LIXO.search(x) or len(x)<4 for x in t.split('\n')):i+=1;continue
        m=re.match(r'\W{0,3}\*+\s*\)|^Esta SECUENCIA|^A su Pasion sacro',t)
        if tp=='p' and m and b[1][0]['y']>1350:
            n=b[1];
            while i+1<len(B) and B[i+1][0]=='p' and not re.match(r'\W{0,3}\*+\s*\)',texto(B[i+1][1])):i+=1;n=n+B[i][1]
            notas.append(re.sub(r'^\W*\*+\s*\)\s*','',limpa('\n'.join(l['tx'] for l in n))));i+=1;continue
        if tp=='p':
            if estado['v'] and not re.search('LETRILLAS|Véase',' '.join(out)[-300:]+t) and not (len(t)<40):estado['v']=False
            if not out:novo=bool(b[2])
            if cap:
                L=[x for x in t.split('\n')];L=L[1:] if len(re.sub(r'\W','',L[0]))<4 else L;L[0]=troca_ini(L[0],INI[k][0],k)
                if len(L)>1:L[1]=troca_ini(L[1],INI[k][1],k)
                t='\n'.join(L);cap=0
            t=limpa(t)
            if t:out.append(t)
        elif tp=='sec':out.append(b[3]);estado['v']=False
        elif tp in('h3','h4'):
            t=re.sub(r'-\n','',limpa(t)).replace('\n',' ').strip(' ·');t=re.sub(r'\s*[:.]$','',t) if tp=='h3' else t
            out.append(('### ' if tp=='h3' else '#### ')+t);estado['v']=False
        elif tp=='dia':
            if VERSO_INI.match(t):estado['v']=True;out.append('### '+caso(t))
            else:
                estado['v']=False;out.append('# '+caso('\n'.join(x for x in t.split('\n') if not LIXO.search(x) or k=='a12')));cap=k in INI
        i+=1
    T='\n\n'.join(out)
    for x,y in PATCH.get(k,[]):
        if x not in T:print('  remendo não achado',k,x[:50])
        T=T.replace(x,y,1)
    for q,(x,y) in enumerate(GERAL):
        if x in T:T=T.replace(x,y,1);usados.add(q)
    for n in notas:
        nt='^['+re.sub(r'-\n','',n).replace('\n',' ').replace('[','(').replace(']',')')+']'
        if '(**)' in T and T.find('(*)')<0:T=T.replace('(**)',nt,1)
        elif '(*)' in T:T=T.replace('(*)',nt,1);T=re.sub(r'\s+(\^\[)',r'\1',T) if '| ' not in T else T
        else:
            q=re.search(r'^\| .*$',T,re.M)
            if q:T=T[:q.end()]+nt+T[q.end():]
            else:print('  nota sem chamada',k,nt[:70]);T+='\n\n'+nt
    return T,novo
SLUG={1:'dominicas-1-adviento-cuaresma',2:'dominicas-2-cuaresma',3:'dominicas-3-semana-santa',4:'dominicas-4-resurreccion-corpus'}
TIT={1:'De Adviento al sábado primero de Cuaresma',2:'Del domingo segundo al sábado cuarto de Cuaresma',3:'De Pasion al Sábado santo',4:'De la Resurreccion á la Octava del Corpus'}
DESC={1:'Este tomo va del primer domingo de Adviento al sábado primero de Cuaresma',2:'Este tomo trae las tres semanas que van del domingo segundo al sábado cuarto de Cuaresma, dia por dia',3:'Este tomo va del domingo de Pasion al Sábado santo',4:'Este tomo va del domingo de Pascua á la Octava del Corpus'}
ROSTO={1:('a',8),2:('a',344),3:('b',8),4:('b',296)}
def insere(t):
    s=list(seq(t))
    if t!=2:return s
    from lacunas import G
    onde={('a',527):1,('a',557):2,('a',583):3,('a',607):4,('a',633):5};o=[]
    for x in s:
        o.append(x)
        if x in onde:o+=[('o',n) for n in G[onde[x]][0]]
    return o
if __name__=='__main__':
    LAC,_=monta();txt=defaultdict(list)
    for w in toks:txt[w['k']].append(w)
    for t in map(int,sys.argv[1:] or '1234'):
        estado['v']=False
        D=REPO/'livros'/SLUG[t];shutil.rmtree(D,ignore_errors=True);(D/'paginas').mkdir(parents=True)
        S=[ROSTO[t]]+insere(t);novos=[];conf={};ant_='.'
        for n,(f,q) in enumerate(S,1):
            k=f'{f}{q}'
            if n==1:T,nv='Novísimo Año Cristiano, ó Ejercicios devotos para todos los domingos, dias de Cuaresma y fiestas movibles. Escrito en francés por el P. Juan Croisset, y traducido al castellano por D. José María Diaz Jimenez, presbítero. Tomo '+['I','II','III','IV'][t-1]+'. Barcelona, Librería Católica de Pons y C.a, 1847.',True
            elif f=='o':T,nv=LAC[q],False
            else:T,nv=pagina(k)
            if nv and n>2 and not re.search(r'[.?!:»)…;*\]]\W*$',ant_) and not re.search(r'(^|\n)[#|][^\n]*$',ant_):nv=False
            ant_=T.strip()
            if nv:novos.append(n)
            (D/'paginas'/f'{n:04d}.txt').write_text(T.strip()+'\n',encoding='utf-8')
            d=[];ws=txt.get(k,[]) if f!='o' else [];p=P.get(k)
            for i,w in enumerate(ws):
                if w.get('ig') and w['ok']>=.35 or len(re.sub(r'\W','',w['f']))<3:continue
                if w['ok']<.7 or w['c']<50:
                    x,y,a,h=w['bx'];d.append([w['f'],ws[i-1]['f'] if i else '',ws[i+1]['f'] if i+1<len(ws) else '',1,round(x*1000/p['W']),round(y*1000/p['H']),round(a*1000/p['W']),round(h*1000/p['H'])])
            d=[x for x in d if x[0] in T]
            conf[n]={'h':confianca.hash_texto(T),'c':max(40,97-4*len(d)) if f!='o' else 70,'d':d}
        confianca.salvar(D,conf)
        # PDF de origem só com as páginas do tomo
        args=[]
        for f,q in S:
            a={'a':'/home/claude/n/a.pdf','b':'/home/claude/n/b.pdf','o':'/home/claude/n/velho2.pdf'}[f]
            if args and args[-2]==a:args[-1]+=f',{q}'
            else:args+=[a,str(q)]
        r=subprocess.run(['qpdf','--empty','--pages',*args,'--',str(D/'fonte.pdf')],capture_output=True,text=True)
        if r.returncode not in(0,3):print(r.stderr[:500])
        extra='\n# El ejemplar de Google repite unas páginas del tomo II y le faltan 16 (187-190, 219-220, 231-234, 259-262, 289-290): están tomadas de la\n# traduccion de Castellot (Madrid, 1818, tomo II), cuyas páginas se intercalaron en fonte.pdf. En el texto, una nota marca dónde empieza y termina cada trozo.' if t==2 else ''
        (D/'meta.yml').write_text(f'''titulo: "Año Cristiano — Domínicas, tomo {['I','II','III','IV'][t-1]}. {TIT[t]}"
autor: P. Juan Croisset, S.J.
autor_falecimento: 1738
tradutor: D. José María Díaz Jiménez, presbítero
ano: 1847
edicao_origem: Barcelona, Librería Católica de Pons y Cía., 1847, tomo {['I','II','III','IV'][t-1]} de las Domínicas — exemplar digitalizado por Google Books
idioma: spa+lat
status: automatico    # automatico | corrigido | revisado
descricao: Ejercicios devotos para todos los domingos, dias de Cuaresma y fiestas movibles. {DESC[t]} — historia y misterio de cada dia, oracion, epístola con reflexiones, evangelio, meditacion, jaculatorias y propósitos.
paginas_ignorar: 1   # rosto
# As páginas foram montadas à parte (texto do Google + Tesseract, coluna por coluna; latim conferido com a Vulgata; ver o ramo
# dominicas-1847-ferramentas): sem cabeçalhos; os trechos em duas colunas levam "[latín]" e "[castellano]"; hinos com "| ".{extra}
paginas_prontas: true
# a página continua o parágrafo da anterior, a não ser que esteja nesta lista
paginas_novo_paragrafo: {', '.join(map(str,novos))}
''',encoding='utf-8')
        print(t,len(S),'páginas;',sum(len(c['d']) for c in conf.values()),'dúvidas;',round((D/'fonte.pdf').stat().st_size/1e6,1),'MB')

    print('remendos não usados',[GERAL[q][0][:50] for q in range(len(GERAL)) if q not in usados])
