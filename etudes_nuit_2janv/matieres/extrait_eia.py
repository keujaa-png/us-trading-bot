import zipfile, json, sys, pickle
out={}
for z in ("PET","NG"):
    with zipfile.ZipFile(f"/tmp/nuit/agents/matieres/data/{z}.zip") as zz:
        with zz.open(zz.namelist()[0]) as f:
            for l in f:
                if b'"f":"W"' in l or b'"f":"4"' in l:
                    d=json.loads(l)
                    if 'series_id' in d: out[d['series_id']]=(d['name'],d.get('units'),d['data'])
pickle.dump(out,open("/tmp/nuit/agents/matieres/data/hebdo.pkl","wb"))
print(len(out))
for k,(n,u,x) in out.items():
    if ('U.S.' in n or 'Cushing' in n or 'Storage' in n or 'Lower 48' in n) : print(k,'|',n,'|',x[0],x[-1][0])
