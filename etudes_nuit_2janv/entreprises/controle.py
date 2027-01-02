from outils import *
import glob,re
# contrôle du moteur : oracle (signe du lendemain) très positif, même signal décalé d'un jour nul
ex=R-B1[:,None]; S=np.zeros(A.shape,bool); S[:-1]=ex[1:]>.02; S&=U1; g=pf(S,base=B1,f=0)[0]['2011':]; S2=np.zeros(A.shape,bool); S2[1:]=S[:-1]; S2&=U1; h=pf(S2,base=B1,f=0)[0]['2011':]
print('oracle %.0f %%/an ; décalé d\'un jour %.1f %%/an'%(252*100*g.mean(),252*100*h.mean()))
# E2 et E1 sans frais (information, mêmes règles)
X=pd.read_pickle(B+'X.pkl')
S=np.zeros(A.shape,bool)
for k,p in zip(X.k,X.P): S[max(p-3,0):min(p+2,N),k]=True
S&=U1; g=pf(S,base=B1,f=0)[0]; print('E2 sans frais',{a+'-'+b[2:]:round(252*100*g[a:b].mean(),1) for a,b in (('2005','2010'),('2011','2018'),('2019','2026'))})
print('absents U1 2011-26 : %.0f %% ; 2011-18 : %.0f %% ; 2019-26 : %.0f %%'%tuple(100*(1-PART1[(I.year>=a)&(I.year<=b)].mean()) for a,b in((2011,2026),(2011,2018),(2019,2026))))
L=[]
for f in sorted(glob.glob('sec/idx/*.txt')):
    for l in open(f,encoding='latin1'):
        m=re.search(r'\s(\d+)\s+(\d{4})-(\d{2})-\d{2}\s+edgar/',l)
        if m: L.append((re.split(r'\s{2,}',l)[0].strip(),int(m.group(1)),int(m.group(2))))
J=pd.DataFrame(L,columns=['form','cik','an']); J=J[J.an>=2011]
for n,fs in (('scissions 10-12B',['10-12B']),('NT 10-K/Q',['NT 10-K','NT 10-Q']),('S-4',['S-4'])):
    u=J[J.form.isin(fs)].cik; print(n,'sociétés SEC',u.nunique(),'dont dans la liste avec prix',u[u.isin(c2k)].nunique())
