#!/usr/bin/env python3
"""ЦСМ: правки директора по эстетической гинекологии, лазеру и PRP; убрано «бесплатно»;
плашка «Работа в праздники»; SEO-усиление приоритетных направлений.
Запуск в ~/www/csm-ci.ru:  python3 csm.py  (проверка)  /  --apply  (запись, копии в ~/csm-backup-2026-12-23)"""
import re, os, sys, json, glob, shutil, html
APPLY = '--apply' in sys.argv
BK = os.path.expanduser('~/csm-backup-2026-12-23')
log, files, orig = [], {}, {}
NB = '&nbsp;'

def load(p):
    if p not in files:
        if not os.path.exists(p): log.append('SKIP missing ' + p); return None
        files[p] = open(p, encoding='utf-8').read(); orig[p] = files[p]
    return files[p]

def rep(p, old, new, cnt=1, tag=''):
    s = load(p)
    if s is None: return
    n = s.count(old)
    if n == 0:
        log.append('SKIP %s: %s' % (p, (tag or old)[:90])); return
    files[p] = s.replace(old, new, -1 if cnt == 0 else cnt)
    log.append('OK   %s: %s%s' % (p, (tag or old)[:90], '' if n == 1 else ' (x%d)' % (n if cnt == 0 else cnt)))

def resub(p, pat, new, tag, flags=re.S):
    s = load(p)
    if s is None: return
    n, k = re.subn(pat, new, s, count=1, flags=flags)
    if k == 0: log.append('SKIP %s: %s' % (p, tag)); return
    files[p] = n; log.append('OK   %s: %s' % (p, tag))

def faq_del(p, q):
    resub(p, r'<details><summary>%s<i></i></summary>.*?</details>\n?' % re.escape(q), '', 'faq-del ' + q)

def faq_ans(p, q, a):
    resub(p, r'(<details><summary>%s<i></i></summary><div class="a">).*?(</div></details>)' % re.escape(q),
          lambda m: m.group(1) + '<p>' + a + '</p>' + m.group(2), 'faq-ans ' + q)

def faq_add(p, items):
    s = load(p)
    if s is None: return
    i = s.find('class="faq')
    m = re.compile(r'</details>\s*</div>').search(s, i) if i >= 0 else None
    if not m: log.append('SKIP faq-add ' + p); return
    blk = s[i:m.start()]
    add = ''
    for q, a in items:
        if ('<summary>%s<i>' % q) in blk: log.append('SAME faq %s: %s' % (p, q)); continue
        add += '\n<details><summary>%s<i></i></summary><div class="a"><p>%s</p></div></details>' % (q, a)
        log.append('OK   %s: faq+ %s' % (p, q))
    j = m.start() + len('</details>')
    files[p] = s[:j] + add + s[j:]

def ld_text(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', h)).replace('\xa0', ' ')).strip()

def faq_ld(p):
    s = load(p)
    if s is None: return
    i = s.find('class="faq')
    if i < 0: return
    m = re.compile(r'</details>\s*</div>').search(s, i)
    qs = re.findall(r'<details><summary>(.*?)<i></i></summary><div class="a">(.*?)</div></details>', s[i:m.end()], re.S)
    if not qs: log.append('SKIP faq-ld ' + p); return
    ent = [{"@type": "Question", "name": ld_text(q), "acceptedAnswer": {"@type": "Answer", "text": ld_text(a)}} for q, a in qs]
    for mm in re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S):
        try: d = json.loads(mm.group(2))
        except Exception: continue
        if isinstance(d, dict) and d.get('@type') == 'FAQPage':
            d['mainEntity'] = ent
            files[p] = s[:mm.start(2)] + json.dumps(d, ensure_ascii=False) + s[mm.end(2):]
            log.append('OK   %s: faq-ld rebuilt (%d)' % (p, len(ent))); return
    d = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": ent}
    files[p] = s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(d, ensure_ascii=False), 1)
    log.append('OK   %s: faq-ld created (%d)' % (p, len(ent)))

def meta(p, title=None, desc=None):
    s = load(p)
    if s is None: return
    if title:
        m = re.search(r'<title>(.*?)</title>', s)
        if m and m.group(1) != title:
            old = m.group(1)
            s = s.replace('<title>%s</title>' % old, '<title>%s</title>' % title).replace('content="%s"' % old, 'content="%s"' % title)
            log.append('OK   %s: title -> %s' % (p, title))
    if desc:
        m = re.search(r'<meta name="description" content="([^"]*)"', s)
        if m and m.group(1) != desc:
            s = s.replace(m.group(1), desc); log.append('OK   %s: desc' % p)
    files[p] = s

def h1k(p, key):
    s = load(p)
    if s is None: return
    if '<span class="h1k">' in s: log.append('SAME h1k ' + p); return
    resub(p, r'<h1>', '<h1><span class="h1k">%s</span> ' % key, 'h1k ' + key)

def li(x): return '<li>%s</li>' % x


head_bk = None
P = 'ginekologiya.html'
rep(P, 'ощущение «широкого» влагалища, посторонние звуки', 'ощущение «широкого» влагалища, «хлюпающие» звуки', cnt=0, tag='хлюпающие')
rep(P, 'Оценка состояния мышц тазового дна и слизистой, БОС-терапия, лазерные и регенеративные методики', 'Оценка состояния мышц тазового дна и слизистой, лазерные и регенеративные методики, PRP-терапия', cnt=0, tag='после родов без БОС')
rep(P, 'Плазмолифтинг и введение препаратов разной плотности для восстановления тканей.', 'Плазмолифтинг и современные регенеративные препараты для восстановления слизистой влагалища и вульвы.', cnt=0, tag='без плотности')
faq_ans(P, 'Помогает ли лазер при недержании мочи?', 'Сухость, атрофия слизистой' + NB + '— одна из причин недержания мочи. Лазер в сочетании с другими методиками позволяет решить эти проблемы. Подходит ли метод именно вам, врач решает после осмотра. Подробнее' + NB + '— на странице <a href="lazernaya-ginekologiya" style="color:var(--acc)">лазерной гинекологии</a>.')
faq_ld(P)
# комплексная лазеротерапия 40 000 -> 48 000 в прайсе
for p_ in ['ginekologiya.html', 'ceny.html']:
    resub(p_, r'(Комплексная лазеротерапия при заболеваниях женских половых органов</td><td[^>]*>)40' + NB + '000', r'\g<1>48' + NB + '000', 'прайс: комплекс 48 000')
    resub(p_, r'("price": ?"?)40000("?, ?"priceCurrency": ?"RUB", ?"itemOffered": ?\{"@type": ?"Service", ?"name": ?"Комплексная лазеротерапия)', r'\g<1>48000\2', 'LD: комплекс 48000')
resub('ceny.html', r'(Комплексная лазеротерапия при заболеваниях женских половых органов</span><b>)40(&nbsp;|\s|\xa0)000', r'\g<1>48\g<2>000', 'ceny: комплекс 48 000 (div)')
rep('assets/data.js', "'Комплексная лазеротерапия при заболеваниях женских половых органов','40 000'", "'Комплексная лазеротерапия при заболеваниях женских половых органов','48 000'", tag='data.js: комплекс 48 000')
# лазерная: убрать БОС из OfferCatalog
resub('lazernaya-ginekologiya.html', r',? ?\{"@type": ?"Offer", ?"price": ?"?3000"?, ?"priceCurrency": ?"RUB", ?"itemOffered": ?\{"@type": ?"Service", ?"name": ?"БОС-терапия мышц тазового дна с обучением"\}\}', '', 'LD без БОС')
# регенеративные технологии
rep('regenerativnye-tekhnologii.html', '<li><b>регенеративные препараты и БОС-терапия</b> в восстановлении мышц тазового дна.</li>', '<li><b>современные регенеративные препараты</b> для восстановления слизистой влагалища и вульвы.</li>', tag='без БОС')
rep('regenerativnye-tekhnologii.html', 'лечение вульвы, курсом от 3 до 5 процедур;', 'лечение вульвы, курсом из 4 процедур (от 3 до 5) по одной в месяц;', tag='курс')
# поиск по сайту (pages.js)
J = 'assets/pages.js'
rep(J, 'Их не нужно терпеть молча:', 'Их не нужно терпеть:', cnt=0, tag='поиск: молча')
rep(J, 'посторонние звуки', '«хлюпающие» звуки', cnt=0, tag='поиск: хлюпающие')
rep(J, 'Лазеротерапия, PRP, регенеративные препараты и БОС-терапия мышц тазового дна. Эти методы применяют при сухости и дискомфорте,', 'Лазеротерапия, PRP-терапия и методы современных регенеративных технологий. Их применяют при сухости, жжении и зуде, дискомфорте,', cnt=0, tag='поиск: lead лазерной')
rep(J, 'Оценка состояния мышц тазового дна и слизистой, БОС-терапия, лазе', 'Оценка состояния мышц тазового дна и слизистой, лазе', cnt=0, tag='поиск: гинекология без БОС')
rep(J, 'регенеративный препарат БОС-терапия мышцы тазового дна', 'регенеративные технологии лейкоплакия крауроз вульва', cnt=0, tag='поиск: ключи лазерной')
rep(J, 'регенеративные препараты БОС тазовое дно', 'регенеративные технологии', cnt=0, tag='поиск: ключи статьи')
for p_ in ['ginekologiya','ceny','regenerativnye-tekhnologii','lazernaya-ginekologiya']:
    pass
VER = '2612231400'
for p_ in sorted(glob.glob('*.html')):
    s = load(p_)
    n = re.sub(r'(site|data|pages)\.js\?v=\d+', lambda m: m.group(1) + '.js?v=' + VER, s)
    if n != s: files[p_] = n
s = load('assets/site.js'); n = re.sub(r'(data|pages)\.js\?v=\d+', lambda m: m.group(1) + '.js?v=' + VER, s)
if n != s: files['assets/site.js'] = n; log.append('OK   site.js: версии data/pages.js')
# ---------- проверка и запись ----------
ch = [p for p in files if files[p] != orig[p]]
print('\n'.join(log))
print('\nИзменится файлов: %d' % len(ch))
bad = False
for p in ch:
    if p.endswith('.html'):
        if files[p].count('<section') != files[p].count('</section>'): print('CHECK sections', p); bad = True
        if files[p].count('<details') != files[p].count('</details>'): print('CHECK details', p); bad = True
        if files[p].count('<li') - files[p].count('<link') != files[p].count('</li>'): print('CHECK li', p, files[p].count('<li') - files[p].count('<link'), files[p].count('</li>'))
        for mm in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', files[p], re.S):
            try: json.loads(mm.group(1))
            except Exception as e: print('CHECK json', p, e); bad = True
if bad: sys.exit(1)
if APPLY:
    for p in ch:
        dst = os.path.join(BK, p); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(p, dst); open(p, 'w', encoding='utf-8').write(files[p])
    print('APPLIED, backup in', BK)
else: print('DRY RUN (add --apply)')
