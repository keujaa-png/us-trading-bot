import os,re,pandas as pd,numpy as np,warnings; warnings.filterwarnings("ignore")
D="/tmp/nuit/agents/matieres/data/wasde/"; rows=[]
num=lambda s:[float(v.replace(",","")) if v!="NA" else np.nan for v in re.findall(r"(?<![\w/.])(?:NA|\d[\d,]*\.?\d*)(?![\w/])",s)]
def lignes(f):
    if f.endswith("txt"): return open(D+f,encoding="latin1").read().splitlines()
    x=pd.ExcelFile(D+f); L=[]
    for s in x.sheet_names:
        d=x.parse(s,header=None)
        for r in d.values: 
            v=[str(a).strip().replace("\n"," ") for a in r if str(a)!="nan"]
            if v: L.append("  ".join(v))
    return L
dates=sorted({f[:10] for f in os.listdir(D)})
for d in dates:
    f=d+".txt" if os.path.exists(D+d+".txt") else d+".xls"
    if not os.path.exists(D+f): continue
    try: L=lignes(f)
    except Exception as e: print(f,e); continue
    for c,pat,nth in (("WEAT",r"U\.?S\.? Wheat Supply and Use",1),("CORN",r"U\.?S\.? Feed Grain and Corn Supply and Use",2),("SOYB",r"U\.?S\.? Soybeans and Products Supply and Use",1)):
        i=next((k for k,l in enumerate(L) if re.search(pat,l,re.I)),None)
        if i is None: rows.append((d,c,np.nan,np.nan,np.nan,np.nan,"absent")); continue
        u=[k for k in range(i,min(i+110,len(L))) if re.search(r"^\W*Use,? *Total",L[k],re.I)]
        e=[k for k in range(i,min(i+110,len(L))) if re.search(r"^\W*Ending stocks",L[k],re.I)]
        if len(u)<nth or len(e)<nth: rows.append((d,c,np.nan,np.nan,np.nan,np.nan,"court")); continue
        uu,ee=num(re.sub(r"^\D*","",L[u[nth-1]])),num(re.sub(r"^[^\dN]*","",L[e[nth-1]]))
        if len(uu)<2 or len(ee)<2: rows.append((d,c,np.nan,np.nan,np.nan,np.nan,"colonnes")); continue
        rows.append((d,c,ee[-1],uu[-1],ee[-2],uu[-2],len(ee)))
w=pd.DataFrame(rows,columns="date c stock use stock_av use_av n".split()); w.to_csv("/tmp/nuit/agents/matieres/data/wasde.csv",index=False)
print(w.n.value_counts()); print(w[w.n.isin(["absent","court","colonnes"])].to_string()[:1500])
for c in ("CORN","SOYB","WEAT"):
    x=w[w.c==c].set_index("date"); print(c, x[x.index>="2009"].iloc[::9][["stock","use","stock_av","use_av","n"]].to_string())
