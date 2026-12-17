import csv,json,html,os,re,collections,shutil
from pathlib import Path
d=Path('docs')
base=os.environ.get('SITE_URL','https://dmoliveira.github.io/evalfjord').rstrip('/')+'/'
assert re.fullmatch(r'https://[\w./-]+',base)
def get(n):return json.loads(Path('registry/'+n+'.json').read_text())
locks,providers,sizes=map(get,['locks','provider','profiles'])
scorers=get('scorers')
families=get('families')
esc=html.escape
items=[]
measured=get('measured')
for x in csv.DictReader(open('registry/sources.psv'),delimiter='|'):
    k=x['id']
    assert re.fullmatch('[a-z0-9-]+',k) and k not in [i['id'] for i in items]
    src=x['source']
    x['source']='https://huggingface.co/datasets/'+src[3:] if src.startswith('hf:') else src if src.startswith('https://') else 'https://github.com/'+src
    x['priority']=int(x['priority'])
    x['tags']=x['tags'].split()
    x['kind']=next((a for a in ['method','framework','suite'] if a in x['tags']),'task')
    x['download']=locks.get(k)
    x['provider']=providers.get(k)
    x['scorer']=scorers.get(k,{'status':'pending'})
    x['status']='verified' if k in locks else 'reference'
    x['interfaces']=['generative']
    out=x['output']
    if out in ('binary','choice','multilabel','score'):x['interfaces']+=['decision','task-specific']
    if out=='route':x['interfaces']=['router','decision','generative']
    if out=='ranking':x['interfaces']=['retriever','reranker']
    if out=='trajectory':x['interfaces']=['agent']
    if out=='patch':x['interfaces'].append('agent')
    if out=='mixed':x['interfaces']=['adapter-review']
    x['unit']={'trajectory':'episode','ranking':'query','patch':'issue','mixed':'task-defined'}.get(out,'example')
    x['stats']={a:None for a in ['rows','bytes','labels','median_input_tokens','p95_input_tokens','duplicate_rate','missing_rate']}
    if k in locks:x['stats'].update({a:locks[k][a] for a in ['rows','bytes']})
    x['stats']['labels']={'clinc150':151,'banking77':77,'bbh':2,'xstest':2}.get(k)
    x['stats'].update(measured.get(k,{}))
    items.append(x)
assert set(locks)<=set(i['id'] for i in items)
items.sort(key=lambda x:(x['status']!='verified',x['priority'],x['family'],x['id']))
public_items=[{k:v for k,v in x.items() if k!='priority'} for x in items]
public_items.sort(key=lambda x:(families.get(x['family'],{}).get('label',x['family']),x['name'].casefold(),x['id']))
(d/'catalogue.json').write_text(json.dumps(public_items,indent=2,ensure_ascii=False))
shutil.copy('registry/profiles.json',d)
with open(d/'catalogue.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(public_items[0].keys())
    for x in public_items:w.writerow([json.dumps(a,ensure_ascii=False) if isinstance(a,(list,dict)) else a for a in x.values()])
def head(title,desc,path,p=''):
    return f'''<!doctype html><html lang="en-AU"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{base+path}"><meta property="og:image" content="{base}assets/benchmark-atlas.png"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{base+path}"><meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="{p}style.css"><body><main>'''
def options(key):
    return '<select aria-label="'+key+'" data-key="'+key+'"><option value="">All · '+key+'</option>'+''.join(f'<option>{esc(a)}</option>' for a in sorted({str(a) for i in items for a in (i[key] if isinstance(i[key],list) else [i[key]])}))+'</select>'
for value in families.values():
    assert re.fullmatch(r'#[0-9a-fA-F]{6}',value['color'])
def family_info(key):
    return families.get(key,{'label':key.title(),'mark':'◈','color':'#79e8d0','description':'Explore this benchmark family.'})
def family_symbol(key):
    value=family_info(key)
    return f'<span class="family-symbol" style="--family-color:{value["color"]}" aria-hidden="true">{esc(value["mark"])}</span>'
n=sum(l['rows'] for l in locks.values())
s=head('EvalFjord | AI benchmark atlas','An illustrated field guide to benchmarks for reasoning, decisions, code, retrieval, agents and more. Filter tasks, compare metrics and plan reproducible samples.','')
family_counts=collections.Counter(i['family'] for i in public_items)
s+=f'''<header class="masthead"><a class="brand" href="./"><span aria-hidden="true">◈</span> EVALFJORD</a><div class="hero-copy"><p class="eyebrow">A field guide to model evaluation</p><h1>Find your next<br><em>evaluation.</em></h1><p class="hero-summary">A living atlas of tasks, datasets and methods for language models, decision systems and agents.</p><div class="hero-stats"><span><b>{len(items)}</b> benchmarks</span><span><b>{len(locks)}</b> pinned downloads</span><span><b>{sum(v.get("status")=="implemented" for v in scorers.values())}</b> scorers</span></div></div></header>
<nav class="site-nav" aria-label="Catalogue resources"><a href="catalogue.json">JSON data ↗</a><a href="catalogue.csv">CSV data ↗</a><a href="profiles.json">Run profiles ↗</a><a href="https://github.com/dmoliveira/evalfjord">GitHub ↗</a></nav>
<section class="profiles" aria-labelledby="profiles-heading"><div class="section-heading"><p class="eyebrow">Choose your scale</p><h2 id="profiles-heading">Start with a sample</h2><p>Case caps, not promises about token use or spend.</p></div><div class="profile-grid">'''+''.join(f'<article class="profile-card"><b>{esc(k.upper())}</b><strong>{v["cases"] or n:,}</strong><span>{esc(v["purpose"])}</span></article>' for k,v in sizes.items())+'''</div></section>
<section class="atlas-section" aria-labelledby="atlas-heading"><div class="section-heading"><p class="eyebrow">The benchmark landscape</p><h2 id="atlas-heading">Fourteen territories.<br><em>One field guide.</em></h2><p>Each island is a family of evaluation tasks. Use the map key to explore a region.</p></div><figure class="atlas-figure"><img src="assets/benchmark-atlas.png" width="1536" height="1024" alt="A miniature fjord atlas with islands shaped by observatories, mazes, libraries, code, tools, memory groves and other evaluation landmarks."><canvas id="atlas-canvas" aria-hidden="true"></canvas><figcaption><span>Illustrated atlas · symbolic, not geographic</span><button id="scene-motion-toggle" class="scene-control" type="button" hidden>Pause orbit</button></figcaption></figure><div class="family-key" aria-label="Filter by benchmark family">'''
for family,meta in families.items():
    count=family_counts.get(family,0)
    if count:
        s+=f'''<button class="family-key-item" type="button" data-family-filter="{esc(family)}" style="--family-color:{meta["color"]}" aria-pressed="false"><span class="family-symbol" aria-hidden="true">{esc(meta["mark"])}</span><span class="family-key-copy"><strong>{esc(meta["label"])}</strong><small>{esc(meta["description"])}</small></span><span class="family-key-count">{count:02}</span></button>'''
s+='''</div></section>
<section class="explorer" aria-labelledby="explore-heading"><div class="section-heading"><p class="eyebrow">Browse the catalogue</p><h2 id="explore-heading">Every task has a place.</h2><p>Search by name or creator, or combine filters to narrow the field.</p></div><div id="filters"><input id="search" type="search" placeholder="Search tasks, creators, tags…" aria-label="Search catalogue">'''+''.join(options(a) for a in ['family','output','interfaces','status','tags'])+'''<button id="reset-filters" type="button">Clear filters</button></div><p id="count" role="status" aria-live="polite"></p><div class="grid">'''
links=[base]
for i in public_items:
    k=i['id'];p='tasks/'+k+'/'
    links.append(base+p)
    t=d/p;t.mkdir(exist_ok=True,parents=True)
    name=esc(i['name']);tags=' · '.join(i['tags'])
    short=esc(i['task']+' · '+i['metric'])
    l=i['download']
    state=f'{l["rows"]:,} cases' if l else 'Reference'
    attrs=' '.join('data-'+a+'="'+esc('|'.join(i[a]) if isinstance(i[a],list) else str(i[a]))+'"' for a in ['family','output','interfaces','status','tags'])
    family=family_info(i['family'])
    s+=f'''<a class="card" {attrs} href="{p}index.html" style="--family-color:{family["color"]}"><div class="card-top">{family_symbol(i["family"])}<span class="family-name">{esc(family["label"])}</span><span class="pool-count">{state}</span></div><h3>{name}<span class="card-arrow" aria-hidden="true">↗</span></h3><p class="card-task">{short}</p><div class="card-tags"><span>{esc(i["output"])}</span><span>{esc(i["metric"])}</span></div><p class="card-entity">{esc(i["entity"])}</p><small>{esc(tags)}</small></a>'''
    desc=i['name']+' by '+i['entity']+' evaluates '+i['task']+'. Explore '+i['output']+' outputs, '+i['metric']+' scoring and source access.'
    page=head(i['name']+' benchmark | '+i['task']+' | EvalFjord',desc,p,'../../')
    page+=f'''<nav class="site-nav"><a href="../../index.html">◈ EVALFJORD / Atlas</a></nav><div class="detail-kicker" style="--family-color:{family["color"]}">{family_symbol(i["family"])}<span>{esc(family["label"])}</span><span>·</span><span>{esc(i["kind"])}</span></div><h1>{name}</h1><h2>{short}</h2><p>{esc(tags)}</p><div class="detail-facts"><span><small>Creator / project</small>{esc(i["entity"])}</span><span><small>Output</small>{esc(i["output"])} per {esc(i["unit"])}</span><span><small>Metric</small>{esc(i["metric"])}</span></div><p>Candidate interfaces · {", ".join(esc(value) for value in i["interfaces"])}</p><a class="source-link" href="{esc(i["source"])}">Explore upstream source ↗</a><h2>{state}</h2>'''
    page+=f'''<h2>Scorer readiness</h2><p>{esc(i['scorer']['status'])}'''
    if i['scorer'].get('metric'):page+=f''' · {esc(i['scorer']['metric'])}'''
    if i['scorer'].get('note'):page+=f'''<br>{esc(i['scorer']['note'])}'''
    page+='</p>'
    if l:page+=f'''<p>{l['split']} · {l['bytes']:,} transfer bytes</p><pre>fjord get {k}
python3 scripts/plan.py tiny --ids {k}</pre><p>SHA-256 · {l['sha256']}</p><a href="{l['url']}">Pinned file ↗</a><p>Review upstream terms before use. A verified file has passed integrity checks. Scoring adapters are separate.</p>'''
    else:page+='<p>Follow the source for access. No built-in downloader for this entry yet.</p>'
    if l:
        m=i['stats']
        page+=f"""<h2>Input statistics</h2><p>Median {m['median_input_chars']:g} characters · p95 {m['p95_input_chars']} · max {m['max_input_chars']}</p><p>Exact duplicates {m['duplicate_rate']:.2%} · blank inputs {m['missing_rate']:.2%}</p>"""
    if i['provider']:page+='<h2>Provider metadata</h2><pre>'+esc(json.dumps(i['provider'],indent=2))+'</pre>'
    (t/'index.html').write_text(page+'</main></body></html>')
s+='''</div></section><script>
const fields=[...document.querySelectorAll('#filters select')],q=document.querySelector('#search'),cards=[...document.querySelectorAll('.card')],familyButtons=[...document.querySelectorAll('[data-family-filter]')];
function apply(){let visible=0;for(const card of cards){card.hidden=!card.textContent.toLowerCase().includes(q.value.trim().toLowerCase())||fields.some(field=>field.value&&!card.dataset[field.dataset.key].split('|').includes(field.value));if(!card.hidden)visible++}
document.getElementById('count').textContent=visible+' of '+cards.length+' benchmarks';
familyButtons.forEach(button=>button.setAttribute('aria-pressed',String(fields.find(field=>field.dataset.key==='family').value===button.dataset.familyFilter)));}
familyButtons.forEach(button=>button.addEventListener('click',()=>{const family=fields.find(field=>field.dataset.key==='family');family.value=family.value===button.dataset.familyFilter?'':button.dataset.familyFilter;apply()}));
document.querySelector('#reset-filters').addEventListener('click',()=>{fields.forEach(field=>field.value='');q.value='';apply()});
document.addEventListener('input',apply);apply()
</script><script type="module" src="assets/fjord-scene.js"></script></main></body></html>'''
(d/'index.html').write_text(s)
(d/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+u+'</loc></url>' for u in links)+'</urlset>')
(d/'.nojekyll').touch()
print(len(items),len(locks),n)

with open('guide/queue.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['order','id','priority','status','action','source'])
    for rank,x in enumerate(items,1):
        action='review scorer protocol and terms' if x['scorer']['status']=='implemented' else 'implement scorer and golden fixtures' if x['download'] else 'document as reference only' if x['kind']=='method' else 'select version and child tasks' if x['kind'] in ('framework','suite') else 'review terms, pin, parse, test'
        w.writerow([rank,x['id'],x['priority'],x['status'],action,x['source']])
