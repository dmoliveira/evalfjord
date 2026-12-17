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
    return f'''<!doctype html><html lang="en-AU"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title><meta name="description" content="{esc(desc)}"><link rel="canonical" href="{base+path}"><meta property="og:image" content="{base}assets/evalfjord-hero.png"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:type" content="website"><meta property="og:url" content="{base+path}"><meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="{p}style.css"><body><main>'''
def options(key):
    return '<select aria-label="'+key+'" data-key="'+key+'"><option value="">All · '+key+'</option>'+''.join(f'<option>{esc(a)}</option>' for a in sorted({str(a) for i in items for a in (i[key] if isinstance(i[key],list) else [i[key]])}))+'</select>'
for value in families.values():
    assert re.fullmatch(r'#[0-9a-fA-F]{6}',value['color'])
    assert len(value['map'])==2 and all(isinstance(point,int) and 0<=point<=100 for point in value['map'])
def family_info(key):
    return families.get(key,{'label':key.title(),'mark':'◈','color':'#79e8d0','description':'Explore this benchmark family.'})
def family_symbol(key):
    value=family_info(key)
    return f'<span class="family-symbol" style="--family-color:{value["color"]}" aria-hidden="true">{esc(value["mark"])}</span>'
n=sum(l['rows'] for l in locks.values())
s=head('EvalFjord | The model evaluation atlas','A research field guide to 103 AI benchmarks across 14 families. Explore the landscape, compare tasks and plan reproducible evaluations.','')
family_counts=collections.Counter(i['family'] for i in public_items)
ranked_families=sorted(families.items(),key=lambda pair:(-family_counts.get(pair[0],0),pair[1]['label'].casefold()))
max_cases=max((v['cases'] or n) for v in sizes.values())
s+=f'''<header class="masthead"><div class="masthead-top"><a class="brand" href="./"><svg viewBox="0 0 48 32" aria-hidden="true"><path d="M2 27 16 7l8 12 6-9 16 17H2Z"/><path d="m5 24 10-2 5 2m11-8 5 3 5-1"/></svg><span>EvalFjord</span></a><nav class="hero-nav" aria-label="Main navigation"><a href="#atlas">Explore</a><a href="#catalogue">Catalogue</a><a href="https://github.com/dmoliveira/evalfjord#readme">Docs</a><a class="github-button" href="https://github.com/dmoliveira/evalfjord"><span aria-hidden="true">◉</span> GitHub</a></nav></div><div class="hero-copy"><p class="eyebrow">OPEN BENCHMARK ATLAS</p><h1>Map model<br><em>capabilities.</em></h1><p class="hero-summary">Discover benchmarks, choose a sample size and build your evaluation suite.</p><div class="hero-actions"><a class="hero-cta" href="#catalogue">Browse benchmarks <span aria-hidden="true">↘</span></a><a class="hero-docs-link" href="https://github.com/dmoliveira/evalfjord#readme">Read the docs <span aria-hidden="true">↗</span></a></div></div><div class="hero-bottom"><span class="hero-caption">FIELD NOTE 01 <i>—</i> THE EVALUATION LANDSCAPE</span><div class="hero-stats"><span><b>{len(items)}</b><small>benchmarks</small></span><i></i><span><b>{len(families)}</b><small>territories</small></span><i></i><span><b>{len(sizes)}</b><small>run sizes</small></span></div></div></header>
<section class="profiles" aria-labelledby="profiles-heading"><div class="section-heading section-heading-row"><div><p class="eyebrow">01 / CONFIGURE</p><h2 id="profiles-heading">Choose a run size</h2></div><a class="section-link" href="profiles.json">View sampling rules <span aria-hidden="true">↗</span></a></div><div class="profile-grid">'''
for k,v in sizes.items():
    cases=v['cases'] or n
    terrain_height=0.3+(cases/max_cases)**0.5*0.7
    s+=f'''<article class="profile-card" style="--terrain-height:{terrain_height:.2f}"><div class="profile-card-head"><span>{esc(k.upper())}</span><span>{cases:,} CASES</span></div><strong>{cases:,}</strong><span class="profile-purpose">{esc(v["purpose"])}</span><div class="profile-landscape" aria-hidden="true"></div></article>'''
s+=f'''</div></section>
<section class="atlas-section" id="atlas" aria-labelledby="atlas-heading"><div class="section-heading section-heading-row"><div><p class="eyebrow">02 / EXPLORE</p><h2 id="atlas-heading">Capability map</h2></div><span class="territory-total"><em>{len(families)} territories</em></span></div><div class="atlas-layout"><figure class="atlas-figure"><img src="assets/benchmark-islands.png" width="1536" height="1024" alt="An isometric research archipelago with miniature islands representing AI benchmark families." loading="lazy"><div class="map-pins" role="group" aria-label="Map territory filters">'''
for family,meta in sorted(families.items(),key=lambda pair:(pair[1]['map'][1],pair[1]['map'][0])):
    count=family_counts.get(family,0)
    x,y=meta['map']
    label={'qa':'Q&A'}.get(family,meta['label'])
    s+=f'''<button class="map-pin" type="button" data-family-filter="{esc(family)}" data-family-label="{esc(meta["label"])}" data-family-description="{esc(meta["description"])}" data-family-color="{meta["color"]}" data-family-mark="{esc(meta["mark"])}" data-family-count="{count}" style="--family-color:{meta["color"]};--pin-x:{x}%;--pin-y:{y}%" aria-pressed="false" aria-label="Filter by {esc(meta["label"])} ({count} benchmarks)" title="{esc(meta["label"])} · {count} benchmarks"><span class="map-pin-mark">{esc(meta["mark"])}</span><span class="map-pin-label">{esc(label)}</span></button>'''
s+=f'''</div><div class="atlas-overlay"><span>FIELD MAP <i>·</i> {len(families)} TERRITORIES</span><span>MODEL EVALUATION / 2026</span></div><figcaption><span>ISOMETRIC RESEARCH ARCHIPELAGO</span><span>SELECT AN ISLAND OR TERRITORY</span></figcaption></figure><aside class="atlas-sidebar" aria-label="Benchmark family index"><div class="atlas-sidebar-heading"><h3>Territories</h3><span>{len(families)} / {len(families)}</span></div><div class="atlas-current" id="atlas-current" data-territory-count="{len(families)}" style="--family-color:#9be5c8"><span class="atlas-current-mark">◈</span><div><small>EXPLORE THE LANDSCAPE</small><strong id="atlas-current-title">{len(families)} research territories</strong><p id="atlas-current-description">Choose a family from the index to filter the catalogue.</p></div><span class="atlas-current-count" id="atlas-current-count">{len(public_items)}</span></div><div class="family-key" aria-label="Filter by benchmark family">'''
for rank,(family,meta) in enumerate(ranked_families):
    count=family_counts.get(family,0)
    if count:
        extra=' hidden data-extra="true"' if rank>=6 else ''
        s+=f'''<button class="family-key-item" type="button" data-family-filter="{esc(family)}" data-family-label="{esc(meta["label"])}" data-family-description="{esc(meta["description"])}" data-family-color="{meta["color"]}" data-family-mark="{esc(meta["mark"])}" data-family-count="{count}" style="--family-color:{meta["color"]}" aria-pressed="false"{extra}><span class="family-symbol" aria-hidden="true">{esc(meta["mark"])}</span><span class="family-key-copy"><strong>{esc(meta["label"])}</strong><small>{count} benchmarks</small></span><span class="family-key-arrow" aria-hidden="true">→</span></button>'''
s+=f'''</div><div class="territory-actions"><button id="family-expand" type="button" aria-expanded="false">View all {len(families)} <span aria-hidden="true">↗</span></button><button class="clear-family" id="clear-family" type="button">Clear filter <span aria-hidden="true">×</span></button></div></aside></div></section>
<section class="explorer" id="catalogue" aria-labelledby="explore-heading"><div class="catalogue-heading"><div><p class="eyebrow">03 / LIBRARY</p><h2 id="explore-heading">Benchmark catalogue <span class="catalogue-total">{len(public_items)}</span></h2></div><div class="catalogue-view" role="group" aria-label="Catalogue view"><button id="view-table" type="button" aria-pressed="true">☷ Table</button><button id="view-grid" type="button" aria-pressed="false">▦ Grid</button></div></div><div id="filters"><input id="search" type="search" placeholder="Search benchmarks…" aria-label="Search catalogue">'''+''.join(options(a) for a in ['family','output','interfaces','status'])+'''<button id="reset-filters" type="button" aria-label="Clear filters">☷</button></div><p id="count" role="status" aria-live="polite"></p><p id="no-results" class="no-results" hidden>No benchmarks match those filters. Try a wider search.</p><div class="table-wrap" id="table-view"><table class="benchmark-table"><thead><tr><th scope="col">Benchmark</th><th scope="col">Territory</th><th scope="col">Task</th><th scope="col">Metric</th><th scope="col">Source</th></tr></thead><tbody>'''
links=[base]
cards_html=[]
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
    table_tags=' · '.join(i['tags'][:3])
    s+=f'''<tr class="benchmark-row" {attrs} data-id="{esc(k)}"><td><a class="table-benchmark" href="{p}index.html">{name}</a><small>{esc(i["task"])}</small></td><td><span class="table-family" style="--family-color:{family["color"]}">{family_symbol(i["family"])}{esc(family["label"])}</span></td><td><span class="table-task">{esc(i["task"])}</span><small>{esc(table_tags)}</small></td><td><span class="metric-badge">{esc(i["metric"])}</span></td><td><a class="table-source" href="{esc(i["source"])}">{esc(i["entity"])} <span aria-hidden="true">↗</span></a></td></tr>'''
    cards_html.append(f'''<a class="card" {attrs} data-id="{esc(k)}" href="{p}index.html" style="--family-color:{family["color"]}"><div class="card-top">{family_symbol(i["family"])}<span class="family-name">{esc(family["label"])}</span><span class="pool-count">{state}</span></div><h3>{name}<span class="card-arrow" aria-hidden="true">↗</span></h3><p class="card-task">{short}</p><div class="card-tags"><span>{esc(i["output"])}</span><span>{esc(i["metric"])}</span></div><p class="card-entity">{esc(i["entity"])}</p><small>{esc(tags)}</small></a>''')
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
s+='''</tbody></table></div><div class="grid" id="grid-view" hidden>'''+''.join(cards_html)+'''</div><nav class="pagination" id="pagination" aria-label="Catalogue pages"></nav></section><footer class="site-footer"><a class="footer-brand" href="./">◈ EVALFJORD</a><span>Independent field guide to model evaluation · 2026</span><nav aria-label="Data and project links"><a href="catalogue.json">JSON data</a><a href="catalogue.csv">CSV data</a><a href="profiles.json">Run profiles</a><a href="https://github.com/dmoliveira/evalfjord">GitHub</a></nav></footer><script>
 const fields=[...document.querySelectorAll('#filters select')],familyField=fields.find(field=>field.dataset.key==='family'),q=document.querySelector('#search'),rows=[...document.querySelectorAll('.benchmark-row')],cards=[...document.querySelectorAll('.card')],familyButtons=[...document.querySelectorAll('[data-family-filter]')],spotlight=document.querySelector('#atlas-current'),tableView=document.querySelector('#table-view'),gridView=document.querySelector('#grid-view'),pagination=document.querySelector('#pagination');
 const pageSize=8;let currentPage=1,matchingRows=rows.slice();
  function showFamily(button){if(!button)return;spotlight.style.setProperty('--family-color',button.dataset.familyColor);spotlight.querySelector('.atlas-current-mark').textContent=button.dataset.familyMark;document.querySelector('#atlas-current-title').textContent=button.dataset.familyLabel;document.querySelector('#atlas-current-description').textContent=button.dataset.familyDescription;document.querySelector('#atlas-current-count').textContent=button.dataset.familyCount;familyButtons.forEach(item=>item.classList.toggle('map-hover',item.dataset.familyFilter===button.dataset.familyFilter));}
  function clearSpotlight(){spotlight.style.setProperty('--family-color','#9be5c8');spotlight.querySelector('.atlas-current-mark').textContent='◈';document.querySelector('#atlas-current-title').textContent=spotlight.dataset.territoryCount+' research territories';document.querySelector('#atlas-current-description').textContent='Choose a family from the index to filter the catalogue.';document.querySelector('#atlas-current-count').textContent=rows.length;familyButtons.forEach(item=>item.classList.remove('map-hover'));}
 function renderPage(){const pageCount=Math.max(1,Math.ceil(matchingRows.length/pageSize));currentPage=Math.min(currentPage,pageCount);const start=(currentPage-1)*pageSize;const pageRows=new Set(matchingRows.slice(start,start+pageSize));const matchIds=new Set(matchingRows.map(row=>row.dataset.id));rows.forEach(row=>row.hidden=tableView.hidden||!pageRows.has(row));cards.forEach(card=>card.hidden=gridView.hidden||!matchIds.has(card.dataset.id));const end=Math.min(start+pageSize,matchingRows.length);document.querySelector('#count').textContent=matchingRows.length===0?'0 benchmarks':tableView.hidden?matchingRows.length+' benchmarks':`Showing ${start+1}–${end} of ${matchingRows.length} benchmarks`;document.querySelector('#no-results').hidden=matchingRows.length!==0;pagination.hidden=tableView.hidden||matchingRows.length<=pageSize;pagination.innerHTML='<button type="button" data-page="'+Math.max(1,currentPage-1)+'" aria-label="Previous page">‹</button>'+Array.from({length:pageCount},(_,index)=>index+1).map(page=>'<button type="button" data-page="'+page+'"'+(page===currentPage?' aria-current="page"':'')+'>'+page+'</button>').join('')+'<button type="button" data-page="'+Math.min(pageCount,currentPage+1)+'" aria-label="Next page">›</button>';}
 function apply(){const query=q.value.trim().toLowerCase();matchingRows=rows.filter(row=>(row.textContent+' '+Object.values(row.dataset).join(' ')).toLowerCase().includes(query)&&fields.every(field=>!field.value||row.dataset[field.dataset.key].split('|').includes(field.value)));currentPage=1;familyButtons.forEach(button=>button.setAttribute('aria-pressed',String(familyField.value===button.dataset.familyFilter)));if(familyField.value)showFamily(familyButtons.find(button=>button.dataset.familyFilter===familyField.value));else clearSpotlight();renderPage();}
 function setView(table){tableView.hidden=!table;gridView.hidden=table;document.querySelector('#view-table').setAttribute('aria-pressed',String(table));document.querySelector('#view-grid').setAttribute('aria-pressed',String(!table));renderPage();}
 familyButtons.forEach(button=>{button.addEventListener('click',()=>{familyField.value=familyField.value===button.dataset.familyFilter?'':button.dataset.familyFilter;apply()});button.addEventListener('mouseenter',()=>showFamily(button));button.addEventListener('mouseleave',()=>familyField.value?showFamily(familyButtons.find(item=>item.dataset.familyFilter===familyField.value)):clearSpotlight());button.addEventListener('focus',()=>showFamily(button));button.addEventListener('blur',()=>familyField.value?showFamily(familyButtons.find(item=>item.dataset.familyFilter===familyField.value)):clearSpotlight())});
  document.querySelector('#family-expand').addEventListener('click',event=>{const expanded=event.currentTarget.getAttribute('aria-expanded')==='true';document.querySelectorAll('[data-extra]').forEach(button=>button.hidden=expanded);event.currentTarget.setAttribute('aria-expanded',String(!expanded));event.currentTarget.innerHTML=expanded?'View all '+spotlight.dataset.territoryCount+' <span aria-hidden="true">↗</span>':'Show fewer <span aria-hidden="true">↑</span>'});
 document.querySelector('#clear-family').addEventListener('click',()=>{familyField.value='';apply()});
 document.querySelector('#reset-filters').addEventListener('click',()=>{fields.forEach(field=>field.value='');q.value='';apply()});
 document.querySelector('#view-table').addEventListener('click',()=>setView(true));document.querySelector('#view-grid').addEventListener('click',()=>setView(false));
 pagination.addEventListener('click',event=>{const button=event.target.closest('[data-page]');if(button){currentPage=Number(button.dataset.page);renderPage()}});
 document.addEventListener('input',apply);document.addEventListener('change',apply);apply()
</script></main></body></html>'''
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
