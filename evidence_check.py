from candidates import *
import sys
for i,x in enumerate(read('data/lookup.json',[])):
    r=read('data/website-leads.json',{})[x['ein']]
    h=host(r['candidate'])
    a=read('data/identity/'+h+'.json',{}).get('pages',[])
    if a and (len(sys.argv)==1 or str(i) in sys.argv):
        print(i,x['name'][:21],h,a[0]['title'][:85],[(k,v[:140]) for p in a for k,v in p['hits'].items() if k in ('call','route','limited')][:1])
