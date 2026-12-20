"""Trechos de Castellot (Madrid, 1818) para as 16 páginas que faltam no exemplar de 1847."""
import re,subprocess
B='/home/claude/biblioteca'
def velho(n):return subprocess.run(['git','-C',B,'show',f'6245d0a:livros/ano-cristiano-dominicas-2/paginas/{n:04d}.txt'],capture_output=True,text=True,check=True).stdout
AV="^[Faltan las páginas {} en el ejemplar digitalizado de la edicion de 1847. El texto que sigue, hasta la próxima nota, se toma de la traduccion de D. Joaquin Castellot (Madrid, 1818).]"
FIM="^[Aquí vuelve la edicion de 1847.]"
G={1:(range(211,216),'187 á 190'),2:(range(247,251),'219 y 220'),3:(range(261,267),'231 á 234'),4:(range(292,298),'259 á 262'),5:(range(327,330),'289 y 290')}
T={ # correções do OCR da edição velha, vistas pelo sentido e pelo latim do Missal/Vulgata
211:[('inocentes, Y','inocentes, y'),('qué, árbol','qué árbol'),('malvados.\n','malvados\n')],
212:[('Sa vador','Salvador'),('dé su muerte','de su muerte'),('únos','unos'),('la tenia, creyeron','le tenia, creyeron'),('ha-\nMar mejor','ha-\nllar mejor'),('eastiguen','castiguen'),('cónciliaria','conciliaria')],
213:[('las\nhabian','las\nhabian'),('vos\notros','vos-\notros'),('reprension','reprension'),(', Ó de',', ó de'),('tiempo s presencia','tiempo su presencia'),('aquellá','aquella')],
214:[('quasumus','quæsumus'),('affiigendo','affligendo'),('ha-\nbans','ha-\nbitans'),('Helcie pulchram','Helciæ pulchram'),('ti-\nmentem. Deum','ti-\nmentem Deum')],
215:[('secundúm','secundum'),('oa-\nchim','Joa-\nkim'),('va!dé','valdé'),('domui sue','domui suæ'),('confiuebant ju-\ndei','confluebant Ju-\ndæi'),('honorabi-\nJior','honorabi-\nlior'),('se-\ntioribus','se-\nnioribus'),('revertisset','revertisset')],
247:[('diligét','diliget'),('al úno','al uno'),('ha»\nbiendo','ha-\nbiendo'),('santas, Jun-','santas. Jun-'),('éllos:\n','ellos\n')],
248:[('traficantesen','traficantes en'),('sorprendieron al,\n','sorprendieron al\n'),('do-\nmus tuce','do-\nmus tuæ'),('hecho digo,','hecho, digo,')],
249:[('y quel la','y que la'),('embargo v tuvo','embargo tuvo'),('comun/de','comun de'),('expresar lo, que','expresar lo que'),('suceder vosotros','suceder), vosotros'),('ó et gran','ó el gran'),('consejo de:','consejo de'),('cold á','como á')],
250:[('cristianos! lazos é','cristianos falsos é'),('Proto, qierumus','Præsta, quæsumus'),],
261:[('dixeraenotro','dixera en otro'),('oraciones, No','oraciones. No'),('por que dixo','por qué dixo'),('fu-\nsor','fu-\nror')],
262:[('séptimo de san,','séptimo de san'),('en ei\n','en el\n')],
263:[('os ha:\nblo','os ha-\nblo'),('y ost\nblo','y os ha-\nblo'),('contra él, se\nofendió: vivamente v porque: amaba','contra él, se\nofendió vivamente, porque amaba'),('convencion «se','convencion se'),('esa suertó, ¿A','esa suerte. ¿A'),('mentira','mentira'),('man-\ndada','man-\ndado'),('todávía','todavía'),('á-\neste','á\neste'),('diciéndoles; Me','diciéndoles: Me'),('segun el\n','segun el\n')],
264:[('exteriór','exterior'),('lo «que','lo que'),('vosotros, Si','vosotros. Si'),('Es\ntos','Es-\ntos'),('únos','unos'),('habran','habrán'),('el: verdadero','el verdadero'),('tura, po','tura, no'),('era natural,\nLos','era natural.\nLos'),('á la: menos','á lo menos'),('orígen iEl..Salvador','orígen. El Salvador'),('á ría sazon','á la sazon'),('donde las doctores','donde los doctores'),('«de él; levantó','de él, levantó'),('sabéis','sabeis'),('Pero rosa-\nbeis','Pero no sa-\nbeis'),('mi»\nrais','mi-\nrais'),('que todos me han, visto','que todos me han visto')],
265:[('Señor del,','Señor del'),('faltar á sus, promesas','faltar á sus promesas'),('qué ha hecho','que ha hecho'),(', Y que',', y que'),('Él (qué mé\nha enviado','El que me\nha enviado'),('de natal\n','de naturaleza,\n'),('del quelo envia en calidad de Padre,','del que lo envia en calidad de Padre.'),('y: hacerles ver, cuán','y hacerles ver cuán'),('de tos homi\nbres','de los hom-\nbres'),('Se-\nfor','Se-\nñor'),('muchos de pueblo','muchos del pueblo'),('Jesucristo, Espíritus','Jesucristo. Espíritus'),('teneis con qué','teneis con qué'),('Nuestro corazon á','vuestro corazon á'),('cautiyará','cautivará')],
292:[],293:[('candelero, Estando','candelero. Estando'),('año, El','año. El'),('como su hi-','como su hi-'),('muerto mandó','muerto, mandó'),('dice an Am-','dice san Am-'),('Dios,\nPónese','Dios.\nPónese')],
294:[('como sé le','como se le'),('niño baxo la ley Gal. 4.)','niño baxo la ley (Gal. 4.)'),('servientes,\n','servientes.\n'),('mundo, pero','mundo; pero'),('Bostezo siete','Bostezó siete'),('por estornudo siete','por estornudó siete'),('ley de gracia,','ley de gracia.')],
295:[('te Tabor,','te Tabor.'),('acompa-\nfamiento','acompa-\nñamiento'),('siempre sí compasion','siempre su compasion'),('quele llevaban quese','que le llevaban que se')],
296:[('le hacer oír','le hace oir'),('ya ea por','ya sea por'),('profanaii Al','profana. Al'),('templos, da que','templos, lo que'),('de-los mártires lor, Pa','de los mártires.'),('sancta Icetificet; 5 ut','sancta lætificet: ut'),('\nalestia','\ncælestia'),('nostrum... n','nostrum...'),('[castellano] SA uE\nHaced','[castellano] Haced'),('mortíficamos','mortificamos'),('ayunées; expe-','ayunos, expe-'),('Jos dones','los dones'),('tem. Carmeli: cúmque','tem Carmeli: cúmque'),('ecnntra','è contra'),('Su-\nsamitis illa, Vade','Su-\nnamitis illa. Vade'),('Recié\nne agitur','Recté-\nne agitur'),('et circd vi-','et circa vi-'),('la muy\nger','la mu-\nger'),('ha-\nbiéndóía','ha-\nbiéndola'),('Suna-\nmitis, Vé','Suna-\nmitis. Vé'),('y tu hija? Y élla','y tu hijo? Y ella')],
297:[('Que respondit: Recté','Quæ respondit: Recté'),('mon\ntem, aprehendit','mon-\ntem, apprehendit'),('amoveret eam,','amoveret eam.'),('Que di-\nxit Mi:','Quæ di-\nxit illi:'),('filium\ná Domino','filium\nà Domino'),('Ne Mudas me? Et ille\nsit ad','Ne illudas me? Et ille\nait ad')],
327:[('Salvador Jos: pueblos','Salvador los pueblos'),('septentrioa','septentrion'),('Lau-\ndate, ra?, et','Lau-\ndate, cæli, et'),('Cie-\nlos; alabad','Cie-\nlos, alabad'),('su padre, Sin','su padre. Sin'),('Señor se na olvidado','Señor se ha olvidado'),('eran das amorosas','eran las amorosas'),('nin-\nuna cosa','nin-\nguna cosa'),('Dios\nLes da: Nuaguid oblivisci potest mulier infantem suum t','Dios\nles da: Numquid oblivisci potest mulier infantem suum?'),('cuando se: hallase','cuando se hallase'),('hijo y ¿podria','hijo, ¿podria'),('nos Convirtamos! y','nos convirtamos!'),('sobre su: divinidad, y na prueba','sobre su divinidad, y una prueba'),('no knpidió','no impidió'),('«que éllos le habian mostrado de odio\nenvidia','que ellos le habian mostrado de odio y\nenvidia'),('non ambulas a tenebris','non ambulat in tenebris'),('luz\nled mundo','luz\ndel mundo'),('en lattinieblas','en las tinieblas'),('del pecado; No','del pecado. No')],
328:[('les-decia; pero por; mas','les decia; pero por mas'),('su baca Iteras» de uncion y de ¡gracia, na podia','su boca llenas de uncion y de gracia, no podia'),('sino Criticarla,','sino criticarla.'),('¿Se te de»\nbe','¿Se te de-\nbe'),('mí misino; trespélndió: Jesus mi','mí mismo, respondió Jesus, mi'),('debe: ser: recibido: Yo! me conozco, y sa puedo','debe ser recibido. Yo me conozco, y no puedo'),('he: venido','he venido'),('de: dónde: vengo, ni adonde voy Y así\nne puedo','de dónde vengo, ni adonde voy. Y así\nno puedo'),('sabeis de dónde: vengo, ni adonde voy Y así\nne puedo','sabeis de dónde vengo, ni adonde voy. Y así\nno puedo'),('qué ni me conoceis, ni tampoco queréis co\nmocerme','que ni me conoceis, ni tampoco quereis co-\nnocerme'),('y ¡mí Padre','y mi Padre'),('enviado,\nPodemos dar es te testimonio seguro, «infalible. Yo os prue-\nmi','enviado,\npodemos dar este testimonio seguro, infalible. Yo os prue-\nbo mi'),('la apruer-\nba','la aprue-\nba'),('no queréis hacerla debida','no quereis hacer la debida'),('juzgais, dé mf sino','juzgais de mí sino'),('una cone\ndicion','una con-\ndicion'),('que debes ser','que debe ser'),('Salvador hace','Salvador, hace'),('minaeimienta','mi nacimiento'),('decis\n','decis\n'),('impiden al ver la luz, y igos á layerdad','impiden el ver la luz, y os ciegan á la verdad'),('juzgue de los otros, Ó que dé testimonio, de','juzgue de los otros, ó que dé testimonio de'),('juicios do pueden','juicios no pueden'),('como que vier\nnen','como que vie-\nnen'),('para que osdhstrujía','para que os instruya'),('Ciertamente quie\nmi palabra ápoyada','Ciertamente que\nmi palabra apoyada'),('reputarse pos verdadero, y ser creido,','reputarse por verdadero, y ser creido.'),('que es ésta su','que en ésta su')],
329:[('ren\ndiros','ren-\ndiros'),('Her locutus est Jesus in ga&ophylatio','Hæc locutus est Jesus in gazophylacio')]}
def monta():
    out={};falhou=[]
    for g,(ps,n) in G.items():
        for p in ps:
            t=velho(p)
            for a,b in T.get(p,[]):
                if a not in t:falhou.append((p,a))
                t=t.replace(a,b)
            t=re.sub(r'[ÉéE]ll([oa]s?)\b',lambda m:('E' if m[0][0] in'ÉE' else 'e')+'ll'+m[1],t)
            t=re.sub(r'^\*(La (?:oracion|epístola).*?)\.?\*$',r'### \1',t,flags=re.M)
            out[p]=t.strip()
    def corta(p,ini=None,fim=None,com=True):
        t=out[p]
        if ini:t=t[t.index(ini):]
        if fim:t=t[:t.index(fim)+(len(fim) if com else 0)]
        out[p]=t
    av=lambda g:AV.format(G[g][1])
    # 1
    t=out[211];i=t.index('rompido con el oro');out[211]=t[i:].replace('rompido con',f'rompido{av(1)} con',1)
    t=out[215];lat,cas=t.split('[castellano]');lat=lat[:lat.index('suum, et decli-')+len('suum, et de-')-0].rstrip();lat=lat[:lat.rindex('et de')]+'et de-'
    cas=cas[:cas.index('la veian todos los dias entrar,')+len('la veian todos los dias entrar,')]+f'{FIM}\ny que se pa-';out[215]=lat+'\n\n[castellano]'+cas
    # 2
    t=out[247];out[247]=f'preciará á aquel.{av(2)}'+t[t.index('\n\nEl evangelio'):]
    t=out[250];a=t.index('### La oracion');out[250]=t[:a]+'### La oracion de la misa es la siguiente\n\n[latín] Præsta, quæsumus, omnipotens\nDeus, ut observationes\n\n[castellano] Concédenos, Dios omnipotente,\nque cele-'
    # 3
    t=out[261];i=t.index('cuando se entrega á su propio');out[261]=t[i:].replace('cuando se entrega',f'cuando{av(3)} se entrega',1)
    out[266]='### La oracion de la misa es la siguiente\n\n[latín] Sacræ nobis, quæsumus, Do-\nmine, observationis jejunia, et\npiæ conversationis augmentum,\net tuæ propitiationis continuum\npræstent auxilium: Per\n\n[castellano] Señor, haced que estos ayunos que\nguardamos en el santo tiempo de\nCuaresma, sirvan para hacernos a-\ndelantar en la devocion,'+FIM+' y'
    # 4
    out[292]=f'tinguida,{av(4)} la que con el'
    t=out[297];lat,cas=t.split('[castellano]');k='Accinge lum';lat=lat[:lat.index(k)+len(k)]+'-'
    k='¿No te di-' if '¿No te di-' in cas else 'No te di-';cas=cas[:cas.index(k)]+f'¿No te dixe á ti,{FIM}'
    out[297]=lat+'\n\n[castellano]'+cas
    # 5
    t=out[327];i=t.index('como se perdian');out[327]=t[i:].replace('como se perdian,',f'como se perdian,{av(5)}',1)
    t=out[329];k='riesgo que amenazaba á su vida';out[329]=t[:t.index('persona: les habla como')]+f'persona:{FIM} les ha-'
    # 261 começa no meio do parágrafo, com maiúsculas no lugar
    return out,falhou
if __name__=='__main__':
    o,f=monta();print('não achados',f)
    for p in o:print('#',p,len(o[p]),'|',o[p][:150].replace('\n',' / '),'...',o[p][-170:].replace('\n',' / '))
