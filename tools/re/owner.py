import json,sys
idx=json.load(open(sys.argv[1]))["functions"]
for a in sys.argv[2:]:
    x=int(a,16); hit=[]
    for f in idx:
        for r in (f.get('body') or {}).get('ranges') or []:
            if int(r['start'],16)<=x<=int(r['end'],16): hit.append(f['address'])
    print(a, hit or 'none')
