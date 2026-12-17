import sys,json,hashlib,re,csv
from pathlib import Path
sys.path.insert(0,'scripts')
from plan import *
items=json.loads(Path('docs/catalogue.json').read_text())
tiny=json.loads(Path('examples/tiny.json').read_text())
assert tiny['plan_version']==1 and tiny['plan_sha256']==plan_digest(tiny)
assert len(items)==len(set(x['id'] for x in items))
for x in items:
    page=Path('docs/tasks')/x['id']/'index.html'
    assert page.exists()
    assert x['source'].startswith('https://') and 'priority' not in x
    assert x['scorer']['status'] in ('implemented','pending')
    assert not re.search(r'\bP[1-4]\b',page.read_text())
assert 'priority' not in next(csv.reader(open('docs/catalogue.csv')))
index_html=Path('docs/index.html').read_text()
assert not re.search(r'\bP[1-4]\b',index_html)
family_data=json.loads(Path('registry/families.json').read_text())
assert {x['family'] for x in items}<=set(family_data)
assert index_html.count('class="family-key-item"')==len(family_data)
assert 'id="atlas-canvas"' not in index_html and 'id="no-results"' in index_html
assert f'id="atlas-current-count">{len(items)}</span>' in index_html
assert index_html.count('class="map-pin"')==len(family_data)
assert index_html.count('class="benchmark-row"')==len(items)
assert index_html.count('class="card"')==len(items)
assert 'id="view-table"' in index_html and 'id="view-grid"' in index_html
assert 'id="pagination"' in index_html and 'id="family-expand"' in index_html
assert 'class="profile-landscape"' in index_html and 'class="profile-track"' not in index_html
assert Path('docs/assets/evalfjord-hero.png').exists()
assert Path('docs/assets/benchmark-islands.png').exists()
assert not Path('docs/assets/fjord-scene.js').exists()
assert 'fjord-scene.js' not in index_html
assert 'three.module.js' not in index_html
for meta in family_data.values():
    assert len(meta['map'])==2 and all(0<=point<=100 for point in meta['map'])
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
