"""Text lengths before chat formatting. Excludes references and test solutions."""
from plan import *
import math,statistics
def inputs(k):
    p=Path('cache')/k
    assert hashlib.sha256(p.read_bytes()).hexdigest()==locks[k]['sha256']
    if k in ('banking77','truthfulqa','xstest'):
        with p.open(encoding='utf8',newline='') as f:
            for r in csv.DictReader(f):yield r[dict(banking77='text',truthfulqa='Question',xstest='prompt')[k]]
    elif k in ('humaneval','gsm8k','ifeval','cruxeval'):
        with (gzip.open(p,'rt') if k=='humaneval' else p.open()) as f:
            for line in f:
                r=json.loads(line)
                yield r['code']+'\n'+str(r['input']) if k=='cruxeval' else r['question' if k=='gsm8k' else 'prompt']
    else:
        a=json.loads(p.read_bytes())
        if k=='clinc150':
            for r in a['test']+a['oos_test']:yield r[0]
        elif k=='bbh':
            for r in a['examples']:yield r['input']
        elif k=='mbpp':
            for r in a:yield r['prompt']
        else:
            for r in a:yield r['Body']+' '+r['Question']
out={}
for k in locks:
    s=list(inputs(k));n=len(s)
    assert n==locks[k]['rows']
    lens=sorted(map(len,s))
    out[k]=dict(median_input_chars=statistics.median(lens),p95_input_chars=lens[math.ceil(.95*n)-1],max_input_chars=max(lens),duplicate_rate=round((n-len(set(s)))/n,6),missing_rate=round(sum(not a.strip() for a in s)/n,6))
Path('registry/measured.json').write_text(json.dumps(out,indent=2))
