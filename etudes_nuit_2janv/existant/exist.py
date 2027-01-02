import sys; sys.path.insert(0,"/tmp/nuit/kit"); from juge import *
C=[c for c in ROBOT if c not in("robot","cash")]; K=ROBOT[C].fillna(0); print((K["2011":].sum()-0).round(2).to_dict()); print('écart',(K.sum(axis=1)-Z)["2011":].abs().mean())
A=Z.index.year
def app(M):
    M=M.reindex(I).ffill().fillna(1.)
    return lambda f: ((M.shift(1).fillna(1)-1)*K).sum(axis=1)-M.diff().abs().sum(axis=1).fillna(0)*.5*1e-4*f
def an(fun,mini=750):
    M=pd.DataFrame(1.,index=I,columns=C)
    for y in range(2003,2027):
        p=K[(A<y)&(A>=2000)]
        if len(p)<mini: continue
        M.loc[A==y,C]=np.tile(pd.Series(fun(p))[C].to_numpy(),((A==y).sum(),1))
    return M
def norme(w,p): 
    return w*((p.sum(axis=1)).std()/(p*w).sum(axis=1).std())
def mv(p,r,a,b):
    S=p.cov().to_numpy()*252; S=S+np.diag(np.diag(S))*.5; m=p.mean().to_numpy()*252; vide=np.diag(S)<1e-9; S=S+np.diag(np.where(vide,1.,0)); w=np.linalg.solve(S,m).clip(0); w=pd.Series(w,C); w[vide]=w[~vide].mean(); w=norme(w,p); w=(1-r)+r*w; w=w.clip(a,b); return norme(w,p).clip(a,b)
def rp(p):
    v=p[-756:].std().replace(0,np.nan); w=(v.mean()/v).fillna(1).clip(.5,1.5); return norme(w,p).clip(.5,1.5)
def ke(p):
    q=p[-1260:]; k=(q.mean()/q.var().replace(0,np.nan)).fillna(0); w=(k/k.median()).clip(.5,1.5); return norme(w,p).clip(.5,1.5)
juger("R1 poids moyenne-variance prudents",app(an(lambda p:mv(p,.5,.5,1.5))))
juger("R2 parité des risques",app(an(rp)))
juger("R3 élan des stratégies",app(mensuel_df:=pd.DataFrame({c:mensuel((K[c].rolling(252).sum()>0).astype(float)*.5+.75).replace(0,1) for c in C})))
v=Z.rolling(63).std(); m=(v.expanding(500).median()/v).clip(.67,1.5).fillna(1); juger("R4 agitation constante",app(pd.DataFrame({c:m for c in C})))
def cm(): 
    c=K.replace(0,np.nan).fillna(0).rolling(63).corr(); n=len(C); s=c.groupby(level=0).sum().sum(axis=1); return ((s-n)/(n*(n-1))).reindex(I)
cc=cm(); q=cc.expanding(500).quantile(.8); juger("R5 moins gros quand tout bouge ensemble",app(pd.DataFrame({c:pd.Series(np.where(cc>q,.7,1.1),I) for c in C})))
e=(1+Z).cumprod(); dd=e/e.cummax()-1; s=np.ones(len(I)); on=False
for t,x in enumerate(dd): 
    on = True if x<-.05 else (False if x>=0 else on); s[t]=1.25 if on else 1
juger("R6 plus gros après un recul de 5 %",app(pd.DataFrame({c:pd.Series(s,I) for c in C})))
juger("R7 Kelly prudent",app(an(ke))); juger("R8 moyenne-variance libre",app(an(lambda p:mv(p,1,0,2))))
M=an(lambda p:mv(p,.5,.5,1.5)); print(M.groupby(A).first().loc[[2011,2016,2021,2026]].round(2).to_string())
for k in(1.1,1.25): juger(f"Témoin : robot x{k}",lambda f:(k-1)*(Z-CASH))
