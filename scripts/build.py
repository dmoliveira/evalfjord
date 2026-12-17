import csv,json,html,os,re,collections,shutil
from pathlib import Path
from site_icons import icon
from resources import KINDS, resources_for
d=Path('docs')
base=os.environ.get('SITE_URL','https://dmoliveira.github.io/evalfjord').rstrip('/')+'/'
assert re.fullmatch(r'https://[\w./-]+',base)
def get(n):return json.loads(Path('registry/'+n+'.json').read_text())
locks,providers,sizes=map(get,['locks','provider','profiles'])
scorers=get('scorers')
families=get('families')
resources,publications=map(get,['resources','publications'])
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
    x['resources']=resources_for(x,resources[k],publications)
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
assert set(resources)=={i['id'] for i in items}
items.sort(key=lambda x:(x['status']!='verified',x['priority'],x['family'],x['id']))
public_items=[{k:v for k,v in x.items() if k!='priority'} for x in items]
public_items.sort(key=lambda x:(families.get(x['family'],{}).get('label',x['family']),x['name'].casefold(),x['id']))
(d/'catalogue.json').write_text(json.dumps(public_items,indent=2,ensure_ascii=False))
shutil.copy('registry/profiles.json',d)
with open(d/'catalogue.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n');w.writerow(public_items[0].keys())
    for x in public_items:w.writerow([json.dumps(a,ensure_ascii=False) if isinstance(a,(list,dict)) else a for a in x.values()])

repo = 'https://github.com/dmoliveira/evalfjord'
n = sum(l['rows'] for l in locks.values())
family_counts = collections.Counter(i['family'] for i in public_items)
landmarks = ['code', 'reasoning', 'language', 'maths']
index_keys = ['code', 'reasoning', 'maths', 'language', 'knowledge', 'decision']
index_keys += sorted(set(families) - set(index_keys))
assert set(family_counts) == set(families)
for value in families.values():
    assert re.fullmatch(r'#[0-9a-fA-F]{6}', value['color'])
    assert len(value['map']) == 2 and all(isinstance(p, int) and 0 <= p <= 100 for p in value['map'])


def head(title, desc, path=''):
    prefix = '../../' if path else ''
    home = '../../index.html' if path else ''
    return f'''<!doctype html>
<html lang="en-AU">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{base+path}">
<meta property="og:image" content="{base}assets/observatory.jpg">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{base+path}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#002827">
<link rel="icon" href="{prefix}assets/fjord.svg" type="image/svg+xml">
<link rel="preload" href="{prefix}assets/observatory.jpg" as="image" fetchpriority="high">
<link rel="stylesheet" href="{prefix}style.css">
<script defer src="{prefix}assets/site.js"></script>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<header class="cover{' detail-cover' if path else ''}">
  <div class="bar">
    <div class="wrap bar-inner">
      <a class="brand" href="{home or './'}"><img src="{prefix}assets/fjord.svg" width="54" height="30" alt="">EvalFjord</a>
      <button class="menu-button" type="button" aria-label="Navigation" aria-controls="navigation" aria-expanded="false">{icon('menu')}{icon('close')}</button>
      <nav id="navigation" aria-label="Main">
        <a href="{home}#atlas">Explore</a>
        <a href="{home}#catalogue">Catalogue</a>
        <a href="{repo}#readme">Docs</a>
      </nav>
      <a class="github" href="{repo}">
        <svg viewBox="0 0 24 24" width="19" height="19" fill="currentColor" aria-hidden="true"><path d="M12 .297c-6.63 0-12 5.373-12 12 0 5.303 3.438 9.8 8.205 11.385.6.113.82-.258.82-.577 0-.285-.01-1.04-.015-2.04-3.338.724-4.043-1.61-4.043-1.61-.546-1.387-1.333-1.756-1.333-1.756-1.09-.745.082-.73.082-.73 1.205.084 1.838 1.236 1.838 1.236 1.07 1.835 2.809 1.305 3.495.998.108-.776.417-1.305.76-1.605-2.665-.305-5.466-1.332-5.466-5.93 0-1.31.467-2.38 1.235-3.22-.135-.303-.54-1.523.105-3.176 0 0 1.005-.322 3.3 1.23a11.5 11.5 0 0 1 6 0c2.28-1.552 3.285-1.23 3.285-1.23.66 1.653.255 2.873.12 3.176.765.84 1.23 1.91 1.23 3.22 0 4.61-2.805 5.62-5.475 5.92.42.36.81 1.096.81 2.22 0 1.606-.015 2.896-.015 3.286 0 .315.21.69.825.57C20.565 22.092 24 17.592 24 12.297c0-6.627-5.373-12-12-12Z"/></svg>GitHub
      </a>
    </div>
  </div>
'''


def footer(prefix=''):
    return f'''</main>
<footer class="wrap footer">
  <a class="brand" href="{prefix or './'}"><img src="{prefix}assets/fjord.svg" width="32" height="25" alt="">EvalFjord</a>
  <nav aria-label="Data and project">
    <a href="{prefix}catalogue.json">JSON</a><a href="{prefix}catalogue.csv">CSV</a>
    <a href="{prefix}profiles.json">Run profiles</a><a href="{repo}">GitHub {icon('external')}</a>
  </nav>
</footer>
</body></html>
'''


def family_icon(key):
    return f'<span class="family-icon" style="--tint:{families[key]["color"]}">{icon(key)}</span>'


def family_label(key):
    return {'maths': 'Mathematics', 'qa': 'Q&A'}.get(key, families[key]['label'])


def run_sizes():
    cards = []
    for index, (key, profile) in enumerate(sizes.items()):
        label = 'XL' if key == 'xlarge' else key.capitalize()
        cases = profile['cases'] or n
        cards.append(f'''<label class="profile-card" style="--ridge:{index*20}%" title="{esc(profile['purpose'])}">
          <input type="radio" name="size" value="{esc(key)}" data-purpose="{esc(profile['purpose'])}" aria-label="{esc(label)}, {cases:,} cases" {'checked' if key=='medium' else ''}>
          <span class="radio">{icon('check')}</span>
          <span class="profile-name">{esc(label)}</span>
          <span class="profile-count">{cases:,}</span>
        </label>''')
    return f'''<section id="run-sizes" aria-labelledby="sizes-title">
    <div class="section-heading">
      <div><p class="step">01 / Configure</p><h2 id="sizes-title">Choose a run size</h2></div>
      <button id="sampling-help" class="text-link" type="button" aria-haspopup="dialog">View plan &amp; sampling rules {icon('external')}</button>
    </div>
    <div class="profiles" role="radiogroup" aria-labelledby="sizes-title">{''.join(cards)}</div>
    <dialog id="sampling" aria-labelledby="sampling-title">
      <form method="dialog"><button aria-label="Close">{icon('close')}</button></form>
      <h2 id="sampling-title">How sampling works</h2>
      <p id="purpose"></p>
      <div class="command">{icon('terminal')}<code id="plan">python3 scripts/plan.py medium</code>
        <button type="button" id="copy" aria-label="Copy plan command" title="Copy plan command">{icon('copy')}</button>
        <span role="status" id="copy-status"></span>
      </div>
      <p>The run size sets a limit across all selected datasets. The default plan samples from {len(locks)} pinned datasets. Full uses all {n:,} cases.</p>
      <p>After <code>fjord get all</code>, run the command from the project root. To choose datasets, add <code>--ids gsm8k,humaneval</code>. Catalogue filters only affect browsing.</p>
      <p>The planner alternates between datasets. Keep the same datasets and seed to reproduce a sample or extend it with a larger run. Planning makes no model calls.</p>
      <a class="text-link" href="{repo}#readme">Setup and examples {icon('external')}</a>
    </dialog>
  </section>
'''


def atlas():
    pins, entries = [], []
    numbered = landmarks + [key for key in index_keys if key not in landmarks]
    for key in index_keys:
        meta = families[key]
        count = family_counts[key]
        x, y = meta['map']
        label = esc(family_label(key))
        attrs = f'type="button" data-family-filter="{key}" aria-pressed="false" aria-controls="catalogue"'
        flag = 'data-landmark' if key in landmarks else ''
        pins.append(f'''<button class="map-pin" {attrs} {flag} style="left:{x}%;top:{y}%"
            aria-label="{label}, {count} benchmarks"><span><b>{numbered.index(key)+1:02}</b><em>{label}</em></span></button>''')
        entries.append(f'''<button class="family-key-item" {attrs} title="{esc(meta['description'])}" aria-label="{label}, {count} benchmarks">
            {icon(key)}<span>{label}</span><b>{count}</b>{icon('arrow')}</button>''')
    return f'''<section id="atlas" aria-labelledby="atlas-title">
    <div class="section-heading">
      <div><p class="step">02 / Explore</p><h2 id="atlas-title">Capability map</h2></div>
      <em>{len(families)} territories</em>
    </div>
    <div class="atlas-layout">
      <div class="map">
        <div class="map-window" role="group" aria-label="Choose a territory to filter the catalogue">
          <div class="terrain">
            <img src="assets/archipelago.webp" alt="" width="1800" height="900" loading="lazy" draggable="false">
            <svg viewBox="0 0 1000 500" preserveAspectRatio="none" aria-hidden="true">
              <path d="M140 360 Q50 197 160 210 T360 320 C490 359 326 150 490 115 S787 79 890 110 Q932 171 870 210 T770 305 C665 393 600 162 415 265"/>
            </svg>
            {''.join(pins)}
          </div>
        </div>
        <img class="compass" src="assets/compass.svg" alt="">
        <span id="map-caption" aria-hidden="true"></span>
        <div class="zoom"><button type="button" aria-label="Zoom in">{icon('plus')}</button><button type="button" aria-label="Zoom out" disabled>{icon('minus')}</button></div>
      </div>
      <div class="territories">
        <div class="territory-heading">
          <h3>Territories</h3>
          <button id="clear-family" class="text-link" type="button" hidden>{icon('close')} Clear</button>
        </div>
        <div class="family-key">{''.join(entries[:6])}</div>
        <div class="map-summary">
          <button type="button" id="family-expand" class="text-link" aria-expanded="false" aria-controls="all-territories"><span>View all {len(families)}</span> {icon('external')}</button>
          <a class="text-link" id="show-matches" href="#catalogue" hidden><span></span> {icon('down')}</a>
        </div>
      </div>
    </div>
    <div id="all-territories" hidden>{''.join(entries[6:])}</div>
  </section>
'''


def options(key, label, title=''):
    values = {value for item in public_items for value in
              (item[key] if isinstance(item[key], list) else [item[key]])}
    def text(value):
        if key == 'family':
            return family_label(value)
        if value == 'json':
            return 'JSON'
        return value[:1].upper() + value[1:]
    choices = ''.join(f'<option value="{esc(v)}">{esc(text(v))}</option>'
                      for v in sorted(values, key=text))
    return f'''<label class="select">{title}<select aria-label="{label}" data-key="{key}">
        <option value="">All {label}</option>{choices}</select>{icon('chevron')}</label>'''


def resource_list(item, hidden=False):
    """The catalogue dialog and the permanent task page offer the same links."""
    attrs = f' id="links-{item["id"]}" hidden' if hidden else ''
    links = []
    for link in item['resources']:
        kind = link['kind']
        links.append(f'''<li><a class="resource" data-kind="{kind}" href="{esc(link['url'])}" target="_blank" rel="noopener noreferrer">
          {icon(kind)}<span>{esc(link['label'])}<small>{esc(link['detail'])}</small></span>{icon('external')}</a></li>''')
    return f'<ul class="resource-list"{attrs}>' + ''.join(links) + '</ul>'


examples = {
    'humaneval': 'Generate Python functions from docstrings.',
    'swebench': 'Resolve real-world issues in GitHub repositories.',
    'mmlupro': 'Answer advanced multiple-choice questions across disciplines.',
    'gsm8k': 'Solve grade-school maths word problems.',
}


def row(item):
    key, family = item['id'], item['family']
    attrs = ' '.join(f'data-{a}="{esc("|".join(item[a]) if isinstance(item[a], list) else item[a])}"'
                     for a in ['family', 'output', 'interfaces', 'status', 'tags', 'task', 'metric'])
    count = f'{item["download"]["rows"]:,}' if item['download'] else 'Reference'
    tags = ''.join(f'<span>{esc(tag.replace("-", " "))}</span>' for tag in item['tags'][:2])
    label = family_label(family)
    kinds = '|'.join(link['kind'] for link in item['resources'])
    total = len(item['resources'])
    description = f"{total} resources for {esc(item['name'])}"
    return f'''<tr class="benchmark-row" data-id="{key}" {attrs} data-resource="{kinds}" style="--tint:{families[family]['color']}">
        <th scope="row">
          <div class="row-name">{family_icon(family)}
            <div><a class="benchmark" href="tasks/{key}/index.html">{esc(item['name'])}</a>
              <small>{esc(examples.get(key, item['task']))}</small></div>
          </div>
        </th>
        <td class="territory"><span>{esc(label)}</span></td>
        <td class="task"><div>{tags}</div></td>
        <td class="origin"><a class="source" href="{esc(item['source'])}">{esc(item['entity'])}&nbsp;{icon('external')}</a></td>
        <td class="metric">{esc(item['metric'])} · {count}{' cases' if item['download'] else ''}</td>
        <td class="links"><a class="link-count" href="tasks/{key}/index.html#resources" aria-label="{description}" title="{description}" aria-haspopup="dialog">{icon('links')}<span>{total}<span class="link-unit"> links</span></span></a></td>
        <td class="save"><button type="button" aria-label="Bookmark {esc(item['name'])}" aria-pressed="false">{icon('bookmark')}</button></td>
      </tr>
'''


def catalogue():
    # Both layouts use the same accessible set of results and task links.
    by_id = {item['id']: item for item in public_items}
    ordered = [by_id[k] for k in examples if k in by_id]
    ordered += sorted((i for i in public_items if i['id'] not in examples), key=lambda i: i['name'].casefold())
    kinds = ''.join(f'<option value="{key}">{name}</option>' for key, name in KINDS.items())
    return f'''<section id="catalogue" aria-labelledby="catalogue-title">
    <div class="section-heading">
      <div><p class="step">03 / Library</p><h2 id="catalogue-title">Benchmark catalogue <span class="badge">{len(public_items)}</span></h2></div>
      <div class="views" role="group" aria-label="Catalogue view">
        <button type="button" id="view-table" aria-pressed="true" aria-label="Table">{icon('table')}<span>Table</span></button>
        <button type="button" id="view-grid" aria-pressed="false" aria-label="Grid">{icon('grid')}<span>Grid</span></button>
      </div>
    </div>
    <form id="filters" role="search">
      <label class="search">{icon('search')}<input id="search" type="search" placeholder="Search benchmarks…" aria-label="Search benchmarks"></label>
      {options('family', 'territories', 'Territory')}{options('task', 'tasks', 'Task')}
      <button type="button" id="more-filters" aria-controls="extra-filters" aria-expanded="false" aria-label="More filters" title="More filters">{icon('sliders')}</button>
      <div id="extra-filters" hidden>
        <label class="select"><select aria-label="Resource type" data-key="resource"><option value="">All resources</option>{kinds}</select>{icon('chevron')}</label>
        {options('output', 'outputs')}{options('interfaces', 'interfaces')}{options('status', 'statuses')}
        <label class="select"><select id="page-size" aria-label="Results per page">
          <option value="">4 per page</option><option value="12">12 per page</option>
          <option value="24">24 per page</option><option value="all">Show all</option>
        </select>{icon('chevron')}</label>
      </div>
      <button type="reset" id="reset-filters" hidden>{icon('reset')} Reset filters</button>
    </form>
    <div class="results" data-view="table">
      <table aria-label="Benchmarks">
        <thead><tr><th scope="col" aria-sort="none"><button type="button" id="sort">Benchmark {icon('sort')}</button></th>
          <th scope="col">Territory</th><th scope="col">Task</th><th class="origin" scope="col">Source</th><th class="metric" scope="col">Metric and data</th>
          <th scope="col" class="links">Links</th>
          <th scope="col" class="save"><button type="button" id="saved-only" aria-label="Show bookmarked benchmarks" title="Show bookmarked benchmarks" aria-pressed="false">{icon('bookmark')}</button></th></tr></thead>
        <tbody>
        {''.join(row(i) for i in ordered)}
        </tbody>
      </table>
      <p id="no-results" hidden>No benchmarks match these filters. <button type="reset" form="filters" class="text-link">Clear filters</button></p>
    </div>
    <div class="page-tools">
      <span id="count" role="status"></span>
      <nav id="pagination" aria-label="Catalogue pages">
        <button type="button" id="previous" aria-label="Previous page">{icon('arrow')}</button>
        <span id="pages"></span>
        <button type="button" id="next" aria-label="Next page">{icon('arrow')}</button>
      </nav>
    </div>
    <dialog id="resource-dialog" aria-labelledby="resource-label resource-title" closedby="any">
      <form method="dialog"><button aria-label="Close resources">{icon('close')}</button></form>
      <p class="step" id="resource-label">Resources for</p>
      <h2 id="resource-title"></h2>
      {''.join(resource_list(i, hidden=True) for i in ordered)}
      <a class="text-link" id="view-benchmark">View benchmark {icon('arrow')}</a>
    </dialog>
  </section>
'''


title = 'EvalFjord | AI benchmark atlas'
desc = f'Explore {len(public_items)} AI benchmarks across {len(families)} capabilities, compare evaluation methods and plan reproducible experiments.'
s = head(title, desc) + f'''  <div class="wrap hero">
    <p class="eyebrow">Open benchmark atlas</p>
    <h1>Map model<br><em>capabilities.</em></h1>
    <p class="intro">Discover benchmarks, choose a sample size and build your evaluation suite.</p>
    <div class="actions">
      <a class="button primary" href="#catalogue">Browse benchmarks {icon('down')}</a>
      <a class="button secondary" href="{repo}#readme"><span>Read the docs</span> {icon('external')}</a>
    </div>
    <div class="stats">
      <span><b>{len(public_items)}</b> Benchmarks</span>
      <span><b>{len(families)}</b> Territories</span>
      <span><b>{len(sizes)}</b> Run sizes</span>
    </div>
  </div>
</header>
<main id="content" class="wrap">
'''
(d/'index.html').write_text(s + run_sizes() + atlas() + catalogue() + footer())


def task_page(i, path):
    k, family, scorer = i['id'], i['family'], i['scorer']
    desc = i['name']+' by '+i['entity']+' evaluates '+i['task']+'. Explore '+i['output']+' outputs, '+i['metric']+' scoring and source access.'
    page = head(i['name']+' benchmark | '+i['task']+' | EvalFjord', desc, path)
    page += f'''  <div class="wrap task-hero">
    <nav aria-label="Breadcrumb"><a href="../../index.html#catalogue">Catalogue</a>{icon('chevron')}
      <a href="../../index.html?family={family}#catalogue">{esc(family_label(family))}</a>
    </nav>
    <h1>{esc(i['name'])}</h1>
    <p>{esc(i['entity'])}</p>
  </div>
</header>
<main id="content" class="wrap detail">
  <section>
    <h2>{family_icon(family)} Evaluation</h2>
    <dl>
      <dt>Task</dt><dd>{esc(i['task'])}</dd>
      <dt>Type</dt><dd>{esc(i['kind'])}</dd>
      <dt>Output</dt><dd>{esc(i['output'])} per {esc(i['unit'])}</dd>
      <dt>Metric</dt><dd>{esc(i['metric'])}</dd>
      <dt>Interfaces</dt><dd>{esc(', '.join(i['interfaces']))}</dd>
      <dt>Tags</dt><dd>{esc(' · '.join(i['tags']))}</dd>
    </dl>
    <h3>Scorer readiness</h3>
    <p>{esc(scorer['status'].capitalize())}'''
    if scorer.get('metric'):
        page += f' · {esc(scorer["metric"])}'
    if scorer.get('note'):
        page += f'<br>{esc(scorer["note"])}'
    page += f'''</p>
  </section>
  <section id="resources" aria-labelledby="resource-title">
    <h2 id="resource-title">Resources <span class="badge">{len(i['resources'])}</span></h2>
    {resource_list(i)}'''
    if i['provider']:
        page += f'<details><summary>Provider metadata</summary><pre>{esc(json.dumps(i["provider"], indent=2))}</pre></details>'
    page += '\n  </section>\n'
    lock = i['download']
    if lock:
        stats = i['stats']
        page += f'''  <section class="pinned-data">
    <div>
      <h2>Verified download</h2>
      <p>{lock['rows']:,} cases · {esc(lock['split'])} · {lock['bytes']:,} transfer bytes</p>
      <pre><code>fjord get {k}
python3 scripts/plan.py tiny --ids {k}</code></pre>
      <details><summary>SHA-256 checksum</summary><code>{lock['sha256']}</code></details>
    </div>
    <div>
      <h2>Input statistics</h2>
      <p>Median {stats['median_input_chars']:g} characters · p95 {stats['p95_input_chars']} · max {stats['max_input_chars']}<br>
        Exact duplicates {stats['duplicate_rate']:.2%} · blank inputs {stats['missing_rate']:.2%}</p>
      <p>Verification covers file integrity. Review upstream terms before use. Scoring adapters are separate.</p>
    </div>
  </section>
'''
    return page + footer('../../')


links = [base]
for item in public_items:
    path = 'tasks/'+item['id']+'/'
    links.append(base+path)
    folder = d/path
    folder.mkdir(exist_ok=True, parents=True)
    (folder/'index.html').write_text(task_page(item, path))
(d/'sitemap.xml').write_text('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+u+'</loc></url>' for u in links)+'</urlset>')
(d/'.nojekyll').touch()
print(len(items),len(locks),n)

with open('guide/queue.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['order','id','priority','status','action','source'])
    for rank,x in enumerate(items,1):
        action='review scorer protocol and terms' if x['scorer']['status']=='implemented' else 'implement scorer and golden fixtures' if x['download'] else 'document as reference only' if x['kind']=='method' else 'select version and child tasks' if x['kind'] in ('framework','suite') else 'review terms, pin, parse, test'
        w.writerow([rank,x['id'],x['priority'],x['status'],action,x['source']])
