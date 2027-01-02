from vague1 import *
V={}
K3=jours(HC,HL,HN); o=R_(G,a(K3,"18:05",NY,-1,1),a(K3,"15:30",CN)); w_=R_(G,a(K3,"08:00",LO,0,1),a(K3,"13:30",NY)); x=o-w_; V["S1 or, Orient moins Occident"]=regle(K3,un(K3),x,x,2*COUT[G],1)
pv3=CNJ-pd.offsets.BDay(1); ve=mar(G).r(a(pv3,"08:00",LO),a(pv3,"16:55",NY)); x=R_(G,a(CNJ,"18:05",NY,-1,1),a(CNJ,"15:30",CN)); V["S2 or, l'Asie achète les baisses"]=regle(CNJ,np.where(ve<0,1,0),x,x,COUT[G],.47)
oc=np.zeros(len(CNJ))
for y in range(2009,2027): k=CNJ.searchsorted(pd.Timestamp(y,10,1)); oc[k-10:k]=1
x=R_(G,a(CNJ,"09:00",CN,0,1),a(CNJ,"15:30",CN)); V["S3 or, avant les congés chinois d'octobre"]=regle(CNJ,oc,x,x,COUT[G],.04)
x=R_(A_,a(CNJ,"09:00",CN,0,1),a(CNJ,"15:30",CN)); V["S4 argent, avant le Nouvel An chinois"]=regle(CNJ,cny,x,x,COUT[A_],.04)
y=R_(A_,L("12:10",1),L("13:10")); V["S5 argent, rebond après vente forcée au fixing de midi"]=regle(LOJ,np.where(seuil(R_(A_,L("11:00"),L("12:10")))<0,1,0),y,y,COUT[A_],.15)
c_=dict(EURUSD=1e-4,USDJPY=1e-4,GBPUSD=1.4e-4,AUDUSD=1.4e-4); NF=NYJ[NYJ>="2012-01-09"]; n6=lambda h,plus=0: a(NF,h,NY,0,plus); fs=[]
for p in c_: y=mar(p).r(n6("15:00",1),n6("16:55")); fs.append(regle(NF,-seuil(mar(p).r(n6("14:00"),n6("15:00"))),y,y,c_[p],.3))
s6=lambda k: sum(f(k) for f in fs)/4
s6.t=pd.concat([f.t for f in fs]).sort_index(); s6.cout=1.2e-4; V["S6 devises, retour après le règlement CME de 15h"]=s6
y=R_(T,N("14:30",1),N("15:00")); V["S7 WTI, retour après les minutes du règlement"]=regle(NYJ,-seuil(R_(T,N("14:20"),N("14:30"))),y,y,COUT[T],.3)
if __name__=="__main__":
    for k,f in V.items(): go(k,f)
    pickle.dump(RES,open("/tmp/nuit/agents/fixings/res2.pkl","wb"))
