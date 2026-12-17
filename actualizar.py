import csv, datetime, html, pathlib, urllib.parse
root = pathlib.Path(__file__).resolve().parent
page = root / 'index.html'
start, end = '<!-- prensa:start -->', '<!-- prensa:end -->'
before, rest = page.read_text(encoding='utf8').split(start)
_, after = rest.split(end)
cards, seen = [], set()
with (root/'prensa.csv').open(encoding='utf-8-sig', newline='') as f:
    rows = sorted(csv.DictReader(f), key=lambda r:r['fecha'], reverse=True)
for row in rows:
    if row['estado'] != 'publicar': continue
    url = row['url'].strip()
    u = urllib.parse.urlsplit(url)
    if u.scheme != 'https' or not u.hostname or u.username or any(c.isspace() for c in url):
        raise ValueError(url)
    if url in seen: continue
    seen.add(url)
    d = datetime.date.fromisoformat(row['fecha'])
    date = d.strftime('%d/%m/%Y')
    title, country, paper, lang, link = [html.escape(x) for x in (row['titulo'],row['pais'],row['medio'],row['idioma'],url)]
    author = html.escape(row['autor'])
    summary = html.escape(row['resumen'])
    access = ' · Texto completo para suscriptores' if row['acceso']=='suscripción' else ''
    cards.append(f'''<article class="lectura">
    <strong>{country} · {paper}</strong> · <time datetime="{d}">{date}</time>
    <h3>{title}</h3>
    <p>{summary}</p>
    <div>Por {author}{access}</div>
    <a href="{link}" target="_blank" rel="noopener noreferrer">Ver original en {lang} ↗</a>
    </article>''')
blocks = []
for i in range(0,len(cards),10):
    group = '\n'.join(cards[i:i+10])
    blocks.append(group if not i else f'<details><summary>Lecturas {i+1}–{min(i+10,len(cards))}</summary>{group}</details>')
page.write_text(before+start+'\n'+'\n'.join(blocks)+'\n'+end+after, encoding='utf8')

