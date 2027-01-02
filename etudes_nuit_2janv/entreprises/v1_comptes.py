from outils import *
F=pd.read_parquet(B+'comptes.parquet'); F=F[F.cik.isin(c2k)]; SICs=SOC.set_index('cik').sic
fin_=np.zeros(K,bool)
for c,k in c2k.items():
    s=str(SICs.get(c,'')); fin_[k]= s.isdigit() and 6000<=int(s)<6800
def matrice(L,duree=400):
    """L : (k, séance, valeur) -> dernier score connu"""
    Z=np.full(A.shape,np.nan,np.float32)
    for k,s,v in sorted(L,key=lambda x:x[1]):
        if s<N: Z[s:min(s+int(duree*252/365),N),k]=v
    return Z
def quint(Z,U,sens=1,part=.2):
    """sens=1 : achat du haut"""
    Z=np.where(U,Z,np.nan); S=np.zeros(A.shape,bool); Sn=S.copy(); nb=[]
    for i,t in enumerate(FINs):
        b=FINs[i+1] if i+1<len(FINs) else N
        z=Z[t]; v=np.isfinite(z); n=v.sum()
        if n<50: continue
        nb.append(n); r=pd.Series(z).rank(pct=True,method='first').to_numpy(); h,l=(r>1-part),(r<=part)
        S[t:b]=(h if sens>0 else l)&U[t:b]; Sn[t:b]=(l if sens>0 else h)&U[t:b]
    print('   titres notés (moyenne)',round(np.mean(nb))); return S,Sn
if __name__=='__main__':
    dv=pd.read_parquet(B+'divid.parquet'); dv=dv[dv.type=='S']; dv['j']=pd.to_datetime(dv.date,unit='s')
    sp={}
    for t,g in dv.groupby('t'): sp[col[t]]=list(zip(g.j,g.val))
    L=[]
    for tag in('EntityCommonStockSharesOutstanding','WeightedAverageNumberOfDilutedSharesOutstanding'):
        x=F[(F.tag==tag)&(F.val>0)]
        if tag[0]=='W': x=x[(x.fin-x.debut).dt.days.between(80,100)&~x.cik.isin({k2c[l[0]] for l in L})]
        x=x.sort_values('filed').drop_duplicates(['cik','fin'])
        for c,g in x.groupby('cik'):
            k=c2k[c]; g=g.sort_values('fin'); e=g.fin.to_numpy(); v=g.val.to_numpy(float); fl=g.filed.to_numpy()
            for i in range(len(g)):
                dd=(e[i]-e[:i]).astype('timedelta64[D]').astype(int) if i else np.array([]); o=np.flatnonzero((dd>=330)&(dd<=400))
                if not len(o): continue
                j=o[np.abs(dd[o]-365).argmin()]; m=1.
                for d,r in sp.get(k,[]):
                    if e[j]<np.datetime64(d)<=e[i]: m*=r
                q=v[i]/(v[j]*m)
                if .5<q<2: L.append((k,I.searchsorted(fl[i])+1,np.log(q)))
    Z=matrice(L,200); np.save(B+'Z_emis.npy',Z)
    print('C1'); S,Sn=quint(Z,U1,-1); essai('C1 rachats contre émissions, vraie date de dépôt',lambda f:pf(S,Sn,base=B1,f=f)[0])
    def annuel(tag):
        x=F[(F.tag==tag)&F.form.isin(['10-K','10-K/A','10-KT'])]
        if x.debut.notna().any(): x=x[(x.fin-x.debut).dt.days.between(350,380)]
        return x.sort_values('filed').drop_duplicates(['cik','fin']).set_index(['cik','fin'])[['val','filed']]
    a,ni,pl=annuel('Assets'),annuel('NetIncomeLoss'),annuel('ProfitLoss'); cf=annuel('NetCashProvidedByUsedInOperatingActivities').combine_first(annuel('NetCashProvidedByUsedInOperatingActivitiesContinuingOperations'))
    ni=ni.combine_first(pl); q=ni.join(cf,lsuffix='_n',rsuffix='_c',how='inner').join(a,how='inner'); q['d']=q[['filed_n','filed_c','filed']].max(axis=1); q=q[q.val>0]; q['x']=(q.val_n-q.val_c)/q.val
    L=[(c2k[c],I.searchsorted(d)+1,x) for (c,_),d,x in zip(q.index,q.d,q.x)]; Z=matrice(L); np.save(B+'Z_accr.npy',Z); U=U1&~fin_
    print('C2'); S,Sn=quint(Z,U,-1); essai('C2 accruals bas contre hauts',lambda f:pf(S,Sn,base=B1,f=f)[0])
    gp=annuel('GrossProfit'); rv=annuel('Revenues').combine_first(annuel('RevenueFromContractWithCustomerExcludingAssessedTax')).combine_first(annuel('SalesRevenueNet')); co=annuel('CostOfRevenue').combine_first(annuel('CostOfGoodsAndServicesSold')).combine_first(annuel('CostOfGoodsSold'))
    h=rv.join(co,lsuffix='_r',rsuffix='_c',how='inner'); h=pd.DataFrame({'val':h.val_r-h.val_c,'filed':h[['filed_r','filed_c']].max(axis=1)}); gp=gp.combine_first(h)
    q=gp.join(a,lsuffix='_g',how='inner',rsuffix='_a'); q=q[q.val_a>0]; L=[(c2k[c],I.searchsorted(max(x,y))+1,g/v) for (c,_),g,x,v,y in zip(q.index,q.val_g,q.filed_g,q.val_a,q.filed_a)]
    Z=matrice(L); np.save(B+'Z_gp.npy',Z); print('C3'); S,Sn=quint(Z,U,1); essai('C3 marge brute sur actif, haut contre bas',lambda f:pf(S,Sn,base=B1,f=f)[0])
