#!/usr/bin/env python3
"""Усиление существующих SEO-страниц csm-ci.ru (22.12.2026).
Точечные правки поверх текущих файлов на хостинге. Запуск в ~/www/csm-ci.ru:
  python3 seo_2026_12_22.py          — проверка (ничего не пишет)
  python3 seo_2026_12_22.py --apply  — запись, копии в ~/seo-backup-2026-12-22
Фрагменты, которые не нашлись, пропускаются с SKIP."""
import re, os, sys, json, glob, shutil, html

APPLY = '--apply' in sys.argv
TODAY = '2026-12-22'
BK = os.path.expanduser('~/seo-backup-2026-12-22')
log = []
files = {}

def rd(p):
    if p not in files:
        files[p] = open(p, encoding='utf-8').read()
    return files[p]

def wr(p, s):
    files[p] = s

orig = {}
def load(p):
    s = rd(p); orig.setdefault(p, s); return s

# ---------- 1. пробел после ключевой строки .h1k в H1 ----------
for p in sorted(glob.glob('*.html')):
    s = load(p)
    n = re.sub(r'(<span class="h1k">[^<]*</span>)(?=[^\s<]|<(?!/))', r'\1 ', s)
    if n != s:
        wr(p, n); log.append('OK   h1k-space ' + p)

# ---------- helpers ----------
def head_replace(p, new_title=None, new_desc=None):
    s = rd(p)
    hi = s.find('</head>')
    head, rest = s[:hi], s[hi:]
    if new_title:
        m = re.search(r'<title>(.*?)</title>', head, re.S)
        if not m: log.append('SKIP title ' + p)
        else:
            old = m.group(1)
            if old.strip() == new_title: log.append('SAME title ' + p)
            else:
                head = head.replace('content="%s"' % old, 'content="%s"' % new_title)
                head = head.replace('<title>%s</title>' % old, '<title>%s</title>' % new_title)
                log.append('OK   title %s: %s  ->  %s' % (p, old, new_title))
    if new_desc:
        m = re.search(r'<meta name="description" content="([^"]*)"', head)
        if not m: log.append('SKIP desc ' + p)
        else:
            old = m.group(1)
            head = head.replace('content="%s"' % old, 'content="%s"' % new_desc)
            log.append('OK   desc ' + p)
    wr(p, head + rest)

def h1k_add(p, key):
    s = rd(p)
    m = re.search(r'<h1([^>]*)>(?!<span class="h1k">)', s)
    if not m or 'class="h1k"' in s[m.start():m.start()+300]:
        log.append('SKIP h1k-add ' + p); return
    s = s[:m.end()] + '<span class="h1k">%s</span> ' % key + s[m.end():]
    wr(p, s); log.append('OK   h1k-add %s: %s' % (p, key))

def ld_text(h):
    t = re.sub(r'<[^>]+>', '', h)
    return re.sub(r'\s+', ' ', html.unescape(t).replace('\xa0', ' ')).strip()

def faq_add(p, items):
    """items: [(вопрос, ответ_html, ключ_дубля)]"""
    s = rd(p)
    i = s.find('<div class="faq rv">')
    if i < 0: log.append('SKIP faq-block ' + p); return
    j = s.find('</div>\n</div></section>', i)
    if j < 0: log.append('SKIP faq-end ' + p); return
    block = s[i:j]
    add, addld = '', []
    for q, a, key in items:
        if key.lower() in block.lower():
            log.append('SAME faq %s: %s' % (p, q)); continue
        add += '<details><summary>%s<i></i></summary><div class="a"><p>%s</p></div></details>\n' % (q, a)
        addld.append({"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ld_text(a)}})
        log.append('OK   faq %s: %s' % (p, q))
    if not add: return
    s = s[:j] + add + s[j:]
    # JSON-LD FAQPage
    m = None
    for mm in re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', s, re.S):
        if '"FAQPage"' in mm.group(2): m = mm; break
    if not m: log.append('SKIP faq-ld ' + p)
    else:
        d = json.loads(m.group(2)); d['mainEntity'].extend(addld)
        s = s[:m.start(2)] + json.dumps(d, ensure_ascii=False) + s[m.end(2):]
    wr(p, s)

def insert_before_section(p, marker, block, guard):
    s = rd(p)
    if guard in s: log.append('SAME block %s: %s' % (p, guard)); return
    k = s.find(marker)
    if k < 0: log.append('SKIP block %s: нет «%s»' % (p, marker)); return
    st = k if marker.startswith('<section') else s.rfind('<section', 0, k)
    s = s[:st] + block + '\n\n' + s[st:]
    wr(p, s); log.append('OK   block %s: %s' % (p, guard))

ICO = '<div class="ico"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="8"/><path d="M12 8v4l2.5 2.5"/></svg></div>'
GRID = 'style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:18px"'

# ---------- 2. Главная ----------
if os.path.exists('index.html'):
    load('index.html')
    head_replace('index.html',
        'Медицинский центр в Красноярске — частная клиника ЦСМ на Карла Маркса',
        'Центр современной медицины (ЦСМ) — частная клиника в Красноярске на Карла Маркса, 75А: гинеколог, невролог, травматолог-ортопед, кардиолог, УЗИ и анализы. Запись: +7 (913) 55-88-711.')

# ---------- 3. Неврология ----------
load('nevrologiya.html')
head_replace('nevrologiya.html',
    'Невролог в Красноярске — платный приём взрослых от 2 800 ₽ | ЦСМ',
    'Платный невролог в Красноярске для взрослых: головная боль и мигрень, остеохондроз, боли в спине и шее, головокружение. ЭЭГ, УЗИ сосудов, ботулинотерапия. Запись: +7 (913) 55-88-711.')

# ---------- 4. SVF/PRP ----------
p = 'svf-prp-terapiya.html'; load(p)
head_replace(p,
    'PRP-терапия и плазмолифтинг суставов в Красноярске, SVF — от 6 000 ₽ | ЦСМ',
    'PRP-терапия (плазмолифтинг, плазмотерапия) и SVF-терапия суставов стромально-васкулярной фракцией в Красноярске: колено, тазобедренный сустав. От 6 000 ₽. Запись: +7 (913) 55-88-711.')
faq_add(p, [
    ('Плазмолифтинг и PRP-терапия — это одно и то же?',
     'Да. Плазмолифтинг, плазмотерапия и PRP-терапия&nbsp;— разные названия одного метода: в сустав или околосуставные ткани вводят собственную плазму пациента, обогащённую тромбоцитами. Для суставов процедуру проводит травматолог-ортопед, стоимость&nbsp;— от 6&nbsp;000&nbsp;₽ за пробирку.',
     'одно и то же'),
    ('Что такое стромально-васкулярная фракция?',
     'Стромально-васкулярная фракция (SVF)&nbsp;— клетки, которые получают из небольшого объёма собственной жировой ткани пациента. При SVF-терапии их вводят в сустав вместе с плазмой. Подходит ли метод, травматолог-ортопед решает после осмотра и изучения снимков.',
     'Что такое стромально'),
])

# ---------- 5. Лазерная гинекология ----------
p = 'lazernaya-ginekologiya.html'; load(p)
head_replace(p,
    'Лазерная гинекология в Красноярске: интимное омоложение от 8 000 ₽ | ЦСМ',
    'Лазерная и регенеративная гинекология в Красноярске: лазерное омоложение влагалища, лечение вульвы, PRP-терапия, БОС-терапия мышц тазового дна. По показаниям, после консультации гинеколога. Запись: +7 (913) 55-88-711.')
h1k_add(p, 'Лазерная гинекология в Красноярске')

# ---------- 6. Регенеративные технологии ----------
p = 'regenerativnye-tekhnologii.html'; load(p)
head_replace(p,
    'Регенеративная медицина в Красноярске — PRP, SVF-терапия, лазер | ЦСМ',
    'Регенеративная медицина в Красноярске: PRP-терапия (плазмолифтинг) и SVF-терапия суставов, лазерная и регенеративная гинекология. Только по показаниям, после осмотра врача. От 6 000 ₽. Запись: +7 (913) 55-88-711.')
h1k_add(p, 'Регенеративная медицина в Красноярске')
REG_INTRO = '''<section class="sec" id="chto-eto"><div class="wrap g2">
<div class="rv"><h2 class="h2">Что такое <em>регенеративная медицина</em></h2><p class="muted">Методы современных регенеративных технологий применяют только по показаниям&nbsp;— после осмотра врача и обследования.</p></div>
<div class="prose rv" style="--d:100ms">
<p>Регенеративная медицина использует собственные ресурсы организма, чтобы помочь тканям восстанавливаться. В Центре современной медицины в Красноярске это несколько методов:</p>
<ul>
<li><b>PRP-терапия (плазмолифтинг)</b>&nbsp;— введение собственной плазмы, обогащённой тромбоцитами, в сустав, околосуставные ткани или ткани в гинекологии;</li>
<li><b>SVF-терапия суставов</b>&nbsp;— плазма вместе со стромально-васкулярной фракцией из небольшого объёма собственной жировой ткани, за один визит;</li>
<li><b>лазерная гинекология</b>&nbsp;— лазерное воздействие на слизистую влагалища и лечение вульвы, курсом от 3 до 5 процедур;</li>
<li><b>регенеративные препараты и БОС-терапия</b> в восстановлении мышц тазового дна.</li>
</ul>
<p>С болью в суставах начинают с приёма травматолога-ортопеда, с вопросами интимного здоровья&nbsp;— с консультации гинеколога. Врач оценит, подходит ли метод, и назовёт стоимость до начала лечения.</p>
</div>
</div></section>'''
insert_before_section(p, 'Методы <em>в центре</em>', REG_INTRO, 'Что такое <em>регенеративная медицина</em>')
REG_FAQ_Q = [
    ('Какие методы регенеративной медицины есть в центре?',
     'PRP-терапия и SVF-терапия суставов у травматолога-ортопеда, лазерная гинекология, PRP-терапия и регенеративные препараты в гинекологии. Подробно о каждом методе&nbsp;— на страницах <a href="svf-prp-terapiya" style="color:var(--acc)">«SVF- и PRP-терапия суставов»</a> и <a href="lazernaya-ginekologiya" style="color:var(--acc)">«Лазерная гинекология»</a>.'),
    ('К какому врачу записаться?',
     'При боли в суставах&nbsp;— к травматологу-ортопеду, по вопросам интимного здоровья&nbsp;— к гинекологу. Если не знаете, с чего начать, позвоните по номеру +7 (913) 55-88-711: администратор подскажет, к кому записаться.'),
    ('Сколько стоит PRP-терапия?',
     'PRP-терапия суставов стоит 6&nbsp;000&nbsp;₽ за одну пробирку. Сколько процедур понадобится, врач скажет после осмотра. Цены на другие процедуры&nbsp;— в разделе «Стоимость» на этой странице и в <a href="ceny" style="color:var(--acc)">прайсе</a>.'),
    ('Регенеративные методы подходят всем?',
     'Нет. Есть противопоказания: онкологические заболевания, заболевания крови и нарушения свёртываемости, острые инфекции, воспаление в зоне процедуры, беременность и грудное вскармливание, аутоиммунные заболевания в стадии обострения. Часть ограничений временные. Полный перечень врач уточнит на консультации.'),
]
faq_html = ''.join('<details><summary>%s<i></i></summary><div class="a"><p>%s</p></div></details>\n' % qa for qa in REG_FAQ_Q)
REG_FAQ = '''<section class="sec" id="voprosy"><div class="wrap g2">
<div class="rv side"><h2 class="h2">Частые <em>вопросы</em></h2><p class="muted">Не нашли ответ? Позвоните: <a href="tel:+79135588711" style="color:var(--acc);font-weight:600;white-space:nowrap">+7 (913) 55-88-711</a></p></div>
<div class="faq rv">
''' + faq_html + '''</div>
</div></section>'''
s = rd(p)
if 'FAQPage' not in s:
    insert_before_section(p, '<section id="booking"', REG_FAQ, 'Частые <em>вопросы</em>')
    s = rd(p)
    if 'Частые <em>вопросы</em>' in s:
        ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": ld_text(a)}} for q, a in REG_FAQ_Q]}
        s = s.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(ld, ensure_ascii=False), 1)
        wr(p, s); log.append('OK   faq-ld ' + p)
else:
    log.append('SAME faq ' + p)
# insert_before_section finds the last '<section' before the marker; for booking the marker IS the section start
# ---------- 7. Травматология ----------
p = 'travmatologiya-ortopediya.html'; load(p)
head_replace(p,
    'Травматолог-ортопед в Красноярске — лечение артроза, уколы в сустав | ЦСМ',
    'Травматолог-ортопед в Красноярске, приём 2 300 ₽: лечение артроза коленного сустава и коксартроза, уколы в сустав, пункция кисты Бейкера, PRP и SVF-терапия, УЗИ сустава. Запись: +7 (913) 55-88-711.')
TR_BLOCK = '''<section class="band anchor" id="artroz"><div class="wrap">
<div class="sh rv"><div><h2>Артроз и <em>киста Бейкера</em></h2></div><p>С этими жалобами к травматологу-ортопеду обращаются чаще всего. План лечения врач составляет после осмотра, снимков и УЗИ сустава.</p></div>
<div ''' + GRID + '''>
<article class="fc rv">''' + ICO + '''<h3>Артроз коленного сустава</h3><p>Боль при ходьбе и на лестнице, утренняя скованность, хруст, отёк&nbsp;— частые признаки артроза колена (гонартроза). Степень изменений врач оценивает по осмотру, рентгену и УЗИ. В зависимости от стадии план может включать лечебную физкультуру и подбор нагрузки, лекарства, уколы в сустав, PRP- или SVF-терапию. Цель&nbsp;— уменьшить боль и сохранить подвижность.</p></article>
<article class="fc r rv" style="--d:90ms">''' + ICO + '''<h3>Коксартроз&nbsp;— артроз тазобедренного сустава</h3><p>Обычно проявляется болью в паху и по передней поверхности бедра, иногда отдаёт в колено; становится трудно развести ноги или надеть обувь. На 1–2 степени чаще начинают с консервативного лечения: ЛФК, коррекция нагрузки, лекарства, по показаниям&nbsp;— инъекции. При выраженных изменениях врач объяснит, когда нужна консультация хирурга по эндопротезированию.</p></article>
<article class="fc rv" style="--d:180ms">''' + ICO + '''<h3>Киста Бейкера</h3><p>Эластичное выпячивание в подколенной ямке и чувство распирания при сгибании колена. Киста&nbsp;— скопление суставной жидкости, чаще на фоне артроза, повреждения мениска или синовита; диагноз подтверждают на УЗИ. Врач может выполнить пункцию и лечит причину в самом суставе. Резкая боль, отёк и покраснение голени&nbsp;— повод срочно обратиться к врачу.</p></article>
</div>
</div></section>'''
insert_before_section(p, 'Кому <em>подходит</em>', TR_BLOCK, 'id="artroz"')
faq_add(p, [
    ('Какой врач лечит артроз коленного и тазобедренного сустава?',
     'Артроз лечит травматолог-ортопед. В нашем центре приём ведёт Сауткин Алексей Сергеевич: он осмотрит сустав, при необходимости направит на УЗИ или рентген и составит план лечения. Стоимость приёма&nbsp;— 2&nbsp;300&nbsp;₽.',
     'Какой врач лечит артроз'),
    ('Сколько стоит укол в сустав?',
     'Внутрисуставное введение препарата&nbsp;— 2&nbsp;000&nbsp;₽ за один сустав без стоимости препарата, введение «Дипроспана»&nbsp;— 3&nbsp;000&nbsp;₽, PRP-терапия&nbsp;— 6&nbsp;000&nbsp;₽ за пробирку. Какой препарат нужен, врач решает после осмотра.',
     'Сколько стоит укол'),
])

# ---------- 8. noindex служебных страниц ----------
for p in ['cookie.html', 'politika.html', 'soglasie.html']:
    if not os.path.exists(p): log.append('SKIP missing ' + p); continue
    s = load(p)
    n = re.sub(r'<meta name="robots" content="[^"]*">', '<meta name="robots" content="noindex, follow">', s, count=1)
    if n == s: log.append('SAME/SKIP robots ' + p)
    else: wr(p, n); log.append('OK   noindex ' + p)

# ---------- 9. sitemap ----------
sm = 'sitemap.xml'
s = load(sm)
for slug in ['cookie', 'politika', 'soglasie']:
    n = re.sub(r'<url><loc>https://csm-ci\.ru/%s</loc>.*?</url>\n?' % slug, '', s)
    if n != s: log.append('OK   sitemap-remove ' + slug); s = n
changed = [p for p in files if files[p] != orig.get(p) and p.endswith('.html') and p not in ('cookie.html','politika.html','soglasie.html')]
content_pages = ['index.html','nevrologiya.html','svf-prp-terapiya.html','lazernaya-ginekologiya.html','regenerativnye-tekhnologii.html','travmatologiya-ortopediya.html']
for p in content_pages:
    loc = 'https://csm-ci.ru/' if p == 'index.html' else 'https://csm-ci.ru/' + p[:-5]
    n = re.sub(r'(<loc>%s</loc><lastmod>)[^<]*(</lastmod>)' % re.escape(loc), r'\g<1>%s\2' % TODAY, s)
    if n != s: s = n; log.append('OK   lastmod ' + loc)
wr(sm, s)

# ---------- запись ----------
ch = [p for p in files if files[p] != orig[p]]
print('\n'.join(log))
print('\nИзменится файлов: %d' % len(ch))
for p in ch:
    try:
        if p.endswith('.html'):
            assert files[p].count('<section') == files[p].count('</section>'), 'sections unbalanced'
        for mm in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', files[p], re.S):
            json.loads(mm.group(1))
    except Exception as e:
        print('CHECK FAIL', p, e); sys.exit(1)
if APPLY:
    os.makedirs(BK, exist_ok=True)
    for p in ch:
        shutil.copy2(p, os.path.join(BK, p))
        open(p, 'w', encoding='utf-8').write(files[p])
    print('APPLIED, backup in', BK)
else:
    print('DRY RUN (add --apply)')
