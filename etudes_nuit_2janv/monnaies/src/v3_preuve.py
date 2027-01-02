from vague2 import *
# 1. données jamais regardées : cours de midi New York de la Fed, 1994-2010
f=X+"data/DEXMXUS.csv"
if not os.path.exists(f): open(f,"w").write(subprocess.run(["curl","-s","-m","60","https://fred.stlouisfed.org/graph/fredgraph.csv?id=DEXMXUS"],capture_output=True,text=True).stdout)
s=pd.to_numeric(pd.read_csv(f,index_col=0,parse_dates=True).iloc[:,0],errors="coerce").dropna(); J=ouvres("MX","1994-01-03","2027-12-31")
def fx_daily(s,deb,fin,lag=(0,2)):
    AA=[(y,m) for y in range(deb,fin+1) for m in range(1,13)]; 
    JJ=pd.DatetimeIndex([d for d in pd.date_range("1994-01-03","2026-12-31") if d.dayofweek<5 and d in s.index]); l=np.log(s.reindex(JJ).to_numpy()); r=np.full(len(JJ),np.nan); r[:-2]=l[2:]-l[:-2]
    D=[JJ[min(JJ.searchsorted(pd.Timestamp(y,m,17)),len(JJ)-1)] for y,m in AA if pd.Timestamp(y,m,17)<=JJ[-1]]; g=JJ.isin(D); k=(JJ.year>=deb)&(JJ.year<=fin); return r[g&k],r[k&~g],r[k],np.flatnonzero(k),JJ,l
for deb,fin in((1996,2010),(1996,2002),(2003,2010),(2011,2026)):
    a1,b1,_,_,JJ,l=fx_daily(s,deb,fin); print(f"cours de midi Fed {deb}-{fin} : D a D+2, USDMXN {tpb(a1)[0]:+.1f} pb (t {tpb(a1)[1]:+.1f}, n {len(a1)}) ; autres {tpb(b1)[0]:+.1f} ; écart %+.1f (t %+.1f)"%welch(a1,b1))
for deb,fin in((1996,2010),(2011,2026)):
    o=[]
    for h in range(-5,7):
        r1=np.r_[np.nan,np.diff(l)]; AA=[pd.Timestamp(y,m,17) for y in range(deb,fin+1) for m in range(1,13)]; i=np.array([JJ.searchsorted(x) for x in AA])+h; i=i[i<len(JJ)]; kk=(JJ.year>=deb)&(JJ.year<=fin); mt=tpb(r1[i]-np.nanmean(r1[kk])); o.append("%+d:%+.0f(%+.1f)"%(h,mt[0],mt[1]))
    print(" profil quotidien",deb,fin,"jour relatif, midi a midi :"," ".join(o))
# 2. où se fait le mouvement sur 2011-26 : par tranche horaire, D a D+3 (minute, biais achat possible la nuit)
J,g=jours("D01"); J=J[:]; i=np.flatnonzero(g&(J>="2010-12-01")); m=mm("USDMXN"); hs=["00:00","03:00","06:00","08:00","10:00","12:00","14:00","16:50"]
print("USDMXN par tranche (heure de Mexico), pb moyens, entre parenthèses la moyenne des autres jours")
q=(J>="2010-12-01")
for h in range(-1,4):
    o=[]
    for h1,h2 in zip(hs[:-1],hs[1:]):
        r=m.r(a(J,h1,TZ["MX"]),a(J,h2,TZ["MX"])); z=i+h; z=z[z<len(J)]; ot=q.copy(); ot[np.concatenate([i+k for k in range(-1,4)]).clip(0,len(J)-1)]=False; o.append(f"{h1[:2]}-{h2[:2]} {1e4*np.nanmean(r[z]):+.1f} ({1e4*np.nanmean(r[ot]):+.1f})")
    print(f"  D{h:+d} "," | ".join(o))
