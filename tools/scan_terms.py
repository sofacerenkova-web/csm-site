import glob,re,sys,html
terms={'БОС':r'БОС','бесплатн':r'[Бб]есплатн','молча':r'молча','посторонн':r'посторонн','лекарствен':r'[Лл]екарствен','за 2 дня':r'[Зз]а 2 дня','плотност':r'плотност','обезбол':r'[Оо]безбол|анестез','40 000':r'40(&nbsp;|\s| )000','регенеративн.. препарат':r'[Рр]егенеративн\w+ препарат','лейкоплак':r'лейкоплак','крауроз':r'крауроз','анализ':r'анализ','поддерж':r'поддержк|поддерживающ','после родов':r'после родов'}
ctx=re.compile(r'гинеколог|лазер|PRP|вульв|влагалищ|интим|тазового дна',re.I)
out=[]
for p in sorted(glob.glob('*.html'))+['assets/pages.js','assets/data.js','assets/site.js']:
    try: s=open(p,encoding='utf-8').read()
    except Exception: continue
    m=re.search(r'<main.*?</main>',s,re.S); body=(m.group(0) if m else s)
    head=s[:s.find('</head>')] if '</head>' in s else ''
    txt=body+head
    for k,pat in terms.items():
        for mm in re.finditer(pat,txt):
            a=txt[max(0,mm.start()-160):mm.end()+120]
            a=re.sub(r'<svg.*?</svg>','',a,flags=re.S); a=re.sub(r'<[^>]+>',' ',a); a=html.unescape(a); a=re.sub(r'\s+',' ',a)
            if not ctx.search(a): continue
            out.append('%s | %s | %s'%(p,k,a))
open('_tmp_scan.txt','w',encoding='utf-8').write('\n'.join(out))
print(len(out))
