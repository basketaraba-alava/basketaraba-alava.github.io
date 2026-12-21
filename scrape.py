import re,json,html,sys,urllib.request,datetime,concurrent.futures as cf
B='https://basketaraba.com/es/fab-online/'
def get(u):
    for _ in range(3):
        try:
            return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=30).read().decode('utf8','replace')
        except Exception as e: err=e
    raise err
def clean(s): return html.unescape(re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',re.sub(r"<span class=.tit-mobil.>.*?</span>",'',s)))).strip()
def rows(t): return [[clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>',r,flags=re.S)] for r in re.findall(r"<tr class='tm-body'>(.*?)</tr>",t,flags=re.S)]
cal='calendario-y-resultados-federacion-alavesa-de-baloncesto'; cla='clasificaciones-federacion-alavesa-de-baloncesto'
t=get(B+cla)
groups=[(a,clean(b),clean(c)) for a,b,c in re.findall(r"grupo=(\d+)&seccion=0'>\d+</a></td><td><span[^>]*>GRUPO: </span><a[^>]*>(.*?)</a></td><td><span[^>]*>CATEGOR[^<]*</span><a[^>]*>(.*?)</a>",t)]
def one(g):
    code,name,cat=g
    s=get(f'{B}{cla}?grupo={code}&seccion=0')
    st=[dict(pos=r[0],team=r[1],j=r[2],g=r[3],p=r[4],np=r[5],s=r[6],tf=r[7],tc=r[8],pts=r[9]) for r in rows(s) if len(r)>=10]
    c=get(f'{B}{cal}?grupo={code}&seccion=2')
    i0=c.find('<tbody>');i1=c.find('</tbody>',i0)
    clubs={r[0]:r[1] for r in rows(c[i0:i1]) if len(r)>=2 and r[0]!='DESCANSA'}
    rounds=[]
    for m in re.finditer(r'<th class="derecha">\s*(Jornada[^<]*)</th>\s*<th[^>]*>[^<]*</th>\s*<th class="izquierda">([^<]*)</th>(.*?)</table>',c,flags=re.S):
        ms=[dict(home=r[0],score=r[1].replace('–','-'),away=r[2]) for r in rows(m.group(3)) if len(r)>=3]
        rounds.append(dict(name=clean(m.group(1)),date=clean(m.group(2)),matches=ms))
    return dict(code=code,name=name,cat=cat,standings=st,rounds=rounds,clubs=clubs)
def add_postponed(source, groups):
    import collections, unicodedata
    def canonical(s):
        return ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if c.isalnum())
    def number(s):
        m = re.fullmatch(r'(?:Jornada\s+)?([0-9]+)', s, re.I)
        return int(m.group(1)) if m else None
    # Refuse layout changes/partial pages instead of dropping last published data.
    source = re.sub(r'<!--.*?-->', '', source, flags=re.S)
    headers = ['jornada','local','visitante','fecha','hora','campo','dirección','localidad','notas']
    tables = [t for t in re.findall(r'<table\b[^>]*>(.*?)</table>', source, re.S|re.I)
              if [clean(x).casefold() for x in re.findall(r'<th\b[^>]*>(.*?)</th>',t,re.S|re.I)] == headers]
    if len(tables) != 1:
        raise ValueError('No se reconoce la tabla oficial de partidos aplazados')
    table = tables[0]
    official, code = [], None
    for attrs, raw in re.findall(r'<tr\b([^>]*)>(.*?)</tr>', table, re.S|re.I):
        if re.search(r'\btit-equipo\b', raw):
            m = re.match(r'^(\d{4})(?=\s|$)', clean(raw))
            if not m:
                raise ValueError('Código oficial ausente en cabecera de aplazados')
            code = m.group(1)
        elif re.search(r'\btm-body\b',attrs):
            if code is None:
                raise ValueError('Partido aplazado sin cabecera de grupo')
            official.append((code,[clean(c) for c in re.findall(r'<td\b[^>]*>(.*?)</td>',raw,re.S|re.I)]))
    if not official and not re.search(r'no hay (?:partidos|encuentros) aplazados',clean(source),re.I):
        raise ValueError('La tabla de aplazados no contiene registros verificables')
    index = collections.defaultdict(list)
    for g in groups:
        for r in g['rounds']:
            for m in r['matches']:
                if 'DESCANSA' not in (m['home'],m['away']):
                    index[(g['code'], number(r['name']), canonical(m['home']), canonical(m['away']))].append((g['code'],m))
    matched, logged = {}, []
    resolved = 0
    for group_code,row in official:
        if len(row) != 9 or not number(row[0]) or not row[1] or not row[2]:
            raise ValueError('Fila de aplazados incompleta')
        rnd,home,away,date,time,venue,addr,town,_ = row
        date = '' if date in ('', '-', '–', '—') else date
        if date and datetime.datetime.strptime(date,'%d-%m-%Y').strftime('%d-%m-%Y') != date:
            raise ValueError('Fecha de aplazado con formato no previsto')
        candidates = index[(group_code, number(rnd), canonical(home), canonical(away))]
        if len(candidates) != 1:
            logged.append((group_code,rnd,home,away,len(candidates)))
            continue
        code, match = candidates[0]
        resolved += 1
        if re.search(r'\d', match['score']): # Closed result takes precedence.
            continue
        k = (code,number(rnd),match['home'],match['away'])
        details = dict(date=date,time=time,venue=venue,addr=addr,town=town)
        if k in matched and matched[k] != details:
            raise ValueError('Dos reprogramaciones incompatibles para el mismo partido')
        matched[k] = details
        match['postponed'] = details
    if logged:
        print('Aplazados sin enlace inequívoco (no se asignan):',logged)
    if official and not resolved:
        raise ValueError('Ningún aplazado pudo asociarse a un partido pendiente')
    print('Partidos aplazados:',len(official),'filas;',len(matched),'asociados a partidos sin resultado')
    return len(matched)

with cf.ThreadPoolExecutor(6) as ex: data=list(ex.map(one,groups))
# next round details (time/venue)
add_postponed(get(B+'partidos-aplazados-federacion-alavesa-de-baloncesto'), data)
try:
    n=get(B+'proxima-jornada-federacion-alavesa-baloncesto')
except (OSError, ValueError) as error:
    print('No se pudo descargar Próxima jornada:', type(error).__name__)
    n=''  # La validación conserva la última copia semanal; los resultados se verifican aparte.
nxt={}
for m in re.finditer(r"<table class=.fab-online.*?</table>",n,flags=re.S):
    pass
for blk in re.split(r'(?=\b\d{4}\s)',clean(n)): pass
txt=re.sub(r'\s+',' ',re.sub(r'<(?!/?(td|tr|th|table))[^>]+>','',n))
for m in re.finditer(r"<tr class='tm-body'>(.*?)</tr>",n,flags=re.S):pass
# parse sequentially with headers
pos=[(m.start(),m.group(1)) for m in re.finditer(r'<(?:h\d|div|td)[^>]*>\s*(\d{4}) ([^<]*?)\s*<',n)]
cur=None;up=[]
for m in re.finditer(r"<(?:[^>]*)>\s*(\d{4})\s+([A-Z0-9][^<]*?)\s*-\s*[^<]*<|<tr class='tm-body'>(.*?)</tr>",n,flags=re.S):
    if m.group(1): cur=m.group(1); continue
    r=rows("<tr class='tm-body'>"+m.group(3)+"</tr>")[0]
    if cur and len(r)>=7: up.append(dict(code=cur,home=r[0],away=r[1],date=r[2],time=r[3],venue=r[4],addr=r[5],town=r[6]))
if len(data)<50 or sum(len(g['standings']) for g in data)<300: raise SystemExit('GUARDIA_VACIO: origen sin datos validos (mantenimiento?), no se publica')
out=dict(updated=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='minutes'),groups=data,upcoming=up)
json.dump(out,open('data.json','w'),ensure_ascii=False)
print(len(data),'groups',sum(len(g['standings']) for g in data),'teams',len(up),'upcoming',[g['name'] for g in data][:3])
