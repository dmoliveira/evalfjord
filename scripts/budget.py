"""Scenario estimate only. No API calls."""
import argparse,json
a=argparse.ArgumentParser()
a.add_argument('plan')
for k in ('input','output','input-price','output-price'):
    a.add_argument('--'+k,type=float,required=True)
a.add_argument('--models',type=int,default=1)
a.add_argument('--repeats',type=int,default=1)
o=a.parse_args()
if min(o.input,o.output,o.input_price,o.output_price)<0 or min(o.models,o.repeats)<1:a.error('Check prices and counts')
n=len(json.load(open(o.plan))['cases'])*o.models*o.repeats
print(json.dumps(dict(requests=n,estimated_cost=round(n*(o.input*o.input_price+o.output*o.output_price)/1e6,6))))
