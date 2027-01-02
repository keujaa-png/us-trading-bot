"""Calendrier des versements de dividendes (dates de paiement 2021-26 de stockanalysis.com, 90 gros payeurs), sans aucun prix."""
import re,html,pandas as pd,numpy as np
act={l.split()[0]:float(l.split()[1]) for l in open('actions.txt')}
L=[]
for t,n in act.items():
    x=re.sub(r'(?s)<(script|style).*?</\1>',' ',open(f'div/{t}.html',encoding='utf8',errors='ignore').read())
    x=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',x)))
    D=r'([A-Z][a-z]{2} \d{1,2}, \d{4})'
    for ex,m,rec,pay in re.findall(D+r' \$([\d.]+) '+D+' '+D,x):
        L.append((t,pd.Timestamp(ex),float(m),pd.Timestamp(pay),float(m)*n))
d=pd.DataFrame(L,columns=['t','ex','dps','pay','mds']).drop_duplicates(['t','pay'])
d.to_pickle('dividendes.pkl')
print(d.t.nunique(), len(d), d.pay.min().date(), d.pay.max().date(), set(act)-set(d.t))
y=d[(d.pay>='2022')&(d.pay<'2026-12')]; print('versés par an (Md$):', (y.groupby(y.pay.dt.year).mds.sum()).round(0).to_dict())
j=y.groupby('pay').mds.sum().sort_values(ascending=False); print(j.head(25))
# stabilité du jour de paiement dans le mois
y=y.assign(m=y.pay.dt.month,j=y.pay.dt.day); print('écart-type médian du jour de paiement à mois et titre fixés :', y.groupby(['t','m']).j.std().median())
