import sys,json,hashlib,re,csv
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
sys.path.insert(0,'scripts')
from plan import *
items=json.loads(Path('docs/catalogue.json').read_text())
tiny=json.loads(Path('examples/tiny.json').read_text())
assert tiny['plan_version']==1 and tiny['plan_sha256']==plan_digest(tiny)
assert len(items)==len(set(x['id'] for x in items))
with open('docs/catalogue.csv', newline='') as f:
    reader=csv.DictReader(f)
    assert 'priority' not in reader.fieldnames
    csv_resources={row['id']:json.loads(row['resources']) for row in reader}
assert csv_resources=={x['id']:x['resources'] for x in items}
index_html=Path('docs/index.html').read_text()
assert not re.search(r'\bP[1-4]\b',index_html)
family_data=json.loads(Path('registry/families.json').read_text())
assert {x['family'] for x in items}<=set(family_data)

class Catalogue(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements=[]
    def handle_starttag(self, tag, attrs):
        self.elements.append(dict(attrs))
    def values(self, attribute, **filters):
        return sorted(e[attribute] for e in self.elements if attribute in e and
                      all(e.get(k)==v for k,v in filters.items()))

for x in items:
    key=x['id']
    text=(Path('docs/tasks')/key/'index.html').read_text()
    assert 'priority' not in x and not re.search(r'\bP[1-4]\b',text)
    assert x['scorer']['status'] in ('implemented','pending')
    links=x['resources']
    urls={link['url'] for link in links}
    assert len(urls)==len(links) and x['source'] in urls, key
    assert all(urlsplit(url).scheme=='https' and urlsplit(url).hostname for url in urls), key
    assert x['download']==locks.get(key)
    if key in locks:
        assert links[0]['kind']=='download' and links[0]['url']==locks[key]['url'], key
    if (x['provider'] or {}).get('gated') or links[0]['kind']=='access':
        assert links[0]['kind']=='access' and not any(l['kind'] in ('download','files') for l in links), key
    task=Catalogue()
    task.feed(text)
    task.close()
    assert 'resources' in task.values('id')
    assert task.values('href',**{'class':'resource'})==sorted(urls), key

page=Catalogue()
page.feed(index_html)
page.close()
for key in ('map-pin','family-key-item'):
    assert page.values('data-family-filter',**{'class':key})==sorted(family_data)
assert page.values('data-id')==sorted(i['id'] for i in items)
assert page.values('href',**{'class':'benchmark'})==sorted(f"tasks/{i['id']}/index.html" for i in items)
assert page.values('href',**{'class':'link-count'})==sorted(f"tasks/{i['id']}/index.html#resources" for i in items)
assert page.values('href',**{'class':'resource'})==sorted(l['url'] for i in items for l in i['resources'])
assert page.values('value',name='size')==sorted(profiles)
assert {'view-table','view-grid','pagination','no-results'}<=set(page.values('id'))
assert all(link[1:] in page.values('id') for link in page.values('href') if link.startswith('#'))
assets=page.values('src')+page.values('href')+re.findall(r'url\("([^"]+)"\)',Path('docs/style.css').read_text())
for asset in assets:
    if not asset.startswith(('#','https://')):
        assert (Path('docs')/urlsplit(asset).path).exists(),asset
assert 'atlas-canvas' not in index_html and 'fjord-scene.js' not in index_html
assert len({tuple(meta['map']) for meta in family_data.values()})==len(family_data)
for k,l in locks.items():
    assert re.fullmatch('[a-f0-9]{64}',l['sha256']) and l['revision'] in l['url']
if '--data' in sys.argv:
    prev=[]
    for size,v in profiles.items():
        r=plan(size,locks,'42')
        assert r['plan_version']==1
        assert r['plan_sha256']==plan_digest(r)
        assert r['actual']==min(v['cases'] or 10**12,sum(x['rows'] for x in locks.values()))
        assert r['cases'][:len(prev)]==prev
        prev=r['cases']
        assert len(set(tuple(x.values()) for x in prev))==len(prev)
        assert all(x['part'] in ('test','oos_test') for x in prev if x['id']=='clinc150')
        print(size,r['actual'])
    assert plan('medium',['humaneval'],'42')['actual']==164
    assert plan('tiny',['gsm8k'],'43')['cases']!=plan('tiny',['gsm8k'],'42')['cases']
