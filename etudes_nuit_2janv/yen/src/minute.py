# où sortir, à la minute près ? (descriptif)
from outils import *
U=prix_m("USDJPY"); G=jours_gotobi(); an=JP.year; A,B=bornes(); F=np.nan_to_num(finance(A,B))
print("gotobi, sortie à la fin de la minute ... (financement NON compris), pb par période")
for h in ("09:30","09:45","09:50","09:52","09:53","09:54","09:55","09:56","09:57","09:58","10:00","10:05","10:15","10:30","11:00","11:55","13:00","15:00"):
    x=U.r(A,a(JP,h,TK)); perpb(h,np.where(G,x,np.nan),an)
tw=np.nanmean([U.r(A,a(JP,h,TK)) for h in ("09:51","09:52","09:53","09:54","09:55")],axis=0); perpb("moyenne des 5 minutes 9h50-9h55",np.where(G,tw,np.nan),an); perpb("  idem, financement compris",np.where(G,tw+F,np.nan),an)
