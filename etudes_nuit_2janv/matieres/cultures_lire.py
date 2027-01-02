import os,re,pandas as pd,numpy as np
D="/tmp/nuit/agents/matieres/data/cp/"; rows=[]
P={"CORN":r"^\W*Corn\W+Condition","SOYB":r"^\W*Soybeans?\W+Condition","WWHEAT":r"^\W*Winter Wheat\W+Condition","SWHEAT":r"^\W*Spring Wheat\W+Condition"}
for f in sorted(os.listdir(D)):
    if f<"2005": continue
    L=open(D+f,encoding="latin1").read().splitlines()
    for c,p in P.items():
        i=next((k for k,l in enumerate(L) if re.search(p,l,re.I)),None)
        if i is None: continue
        for l in L[i:i+75]:
            m=re.search(r"^\s*(\d+)\s+(?:Sts|States?)\b(.*)",l,re.I)
            if m:
                v=[0. if a=="-" else float(a) for a in re.findall(r"(?<!\S)(\d+|-)(?!\S)",m[2].replace(":"," "))]
                if len(v)>=5: rows.append((f[:10],c,*v[:5])); break
r=pd.DataFrame(rows,columns="date c vp p f g e".split()); r["ge"]=r.g+r.e; r["tot"]=r[["vp","p","f","g","e"]].sum(axis=1)
r.to_csv("/tmp/nuit/agents/matieres/data/cultures.csv",index=False)
print(r.groupby("c").size(), r.tot.describe()); print(r[(r.tot-100).abs()>2])
t=r.copy(); t["an"]=t.date.str[:4]; print(t.pivot_table(index="an",columns="c",values="ge",aggfunc=["size","min","max"]))
