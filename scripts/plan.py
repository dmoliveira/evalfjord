"""Generate ordered raw-row references, never prompts or model calls."""
import argparse,csv,gzip,hashlib,json,random,collections,itertools
from pathlib import Path
locks=json.loads(Path('registry/locks.json').read_text())
profiles=json.loads(Path('registry/profiles.json').read_text())
def plan_digest(value):
    """Hash the canonical plan body so formatting and key order do not matter."""
    body={k:v for k,v in value.items() if k!='plan_sha256'}
    encoded=json.dumps(body,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    return hashlib.sha256(encoded).hexdigest()
def rows(k):
    p=Path('cache')/k
    if hashlib.sha256(p.read_bytes()).hexdigest()!=locks[k]['sha256']:raise ValueError('Checksum mismatch '+k)
    if k in ('banking77','truthfulqa','xstest'):
        with p.open(encoding='utf8',newline='') as f:
            field=dict(banking77='category',truthfulqa='Category',xstest='label')[k]
            for i,r in enumerate(csv.DictReader(f)):yield 'csv',i,r[field]
    elif k in ('humaneval','gsm8k','ifeval','cruxeval'):
        with (gzip.open(p,'rt',encoding='utf8') if k=='humaneval' else p.open(encoding='utf8')) as f:
            for i,line in enumerate(f):
                json.loads(line)
                yield 'jsonl',i,'all'
    else:
        a=json.loads(p.read_bytes())
        if k=='clinc150':
            for part in ('test','oos_test'):
                for i,r in enumerate(a[part]):yield part,i,r[1]
        else:
            for i,r in enumerate(a['examples'] if k=='bbh' else a):
                yield 'examples' if k=='bbh' else 'array',i,r.get('Type','all')
def weave(streams):
    while streams:
        left=[]
        for s in streams:
            item=next(s,None)
            if item is not None:
                yield item
                left.append(s)
        streams=left
def pool(k,seed):
    groups=collections.defaultdict(list)
    for part,i,label in rows(k):groups[label].append(dict(id=k,part=part,index=i))
    assert sum(map(len,groups.values()))==locks[k]['rows']
    rng=random.Random(seed+'|'+k)
    buckets=list(groups.values())
    for b in buckets:rng.shuffle(b)
    rng.shuffle(buckets)
    if k=='clinc150':
        oos=groups['oos']
        ins=weave([iter(b) for b in buckets if b is not oos])
        def interleave():
            for i,example in enumerate(oos):
                yield example
                yield from itertools.islice(ins,4+i%2)
            yield from ins
        return interleave()
    return weave([iter(b) for b in buckets])
def plan(size,ids,seed):
    ids=sorted(set(ids))
    if not ids or not set(ids)<=set(locks):raise ValueError('Select IDs from fjord list')
    stream=weave([pool(k,seed) for k in ids])
    n=profiles[size]['cases']
    cases=list(itertools.islice(stream,n))
    result=dict(plan_version=1,profile=size,seed=seed,requested=n,actual=len(cases),counts=dict(collections.Counter(c['id'] for c in cases)),sha256={k:locks[k]['sha256'] for k in ids},cases=cases)
    result['plan_sha256']=plan_digest(result)
    return result
if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('size',choices=profiles)
    a.add_argument('--ids',default=','.join(locks))
    a.add_argument('--seed',default='42')
    a.add_argument('--cap',type=int,help='Refuse a plan above this case count')
    o=a.parse_args()
    p=plan(o.size,o.ids.split(','),o.seed)
    if o.cap is not None and p['actual']>o.cap:a.error('Case cap exceeded')
    print(json.dumps(p,indent=2))
