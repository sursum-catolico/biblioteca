import re,sys
for s in('dominicas-1-adviento-cuaresma','dominicas-2-cuaresma','dominicas-3-semana-santa','dominicas-4-resurreccion-corpus'):
    b=open(f'/home/claude/biblioteca/dist/{s}/{s}.md').read().split('\n\n');c=0
    print('=====',s,len(b))
    for i,x in enumerate(b):
        l=x.strip()
        if l[:1] in'#|^' or len(l)<3 or l[:3]=='---':continue
        if re.match(r'\*?[a-zá-ú]',l) or not re.search(r'[.?!:»)*…;\]][»)*\s]*$',l) or re.search(r'\*$',l) and not re.search(r'[.…:?]\s*\*$',l):print(i,'|',l[:50].replace('\n','/'),'...',l[-55:].replace('\n','/'))
