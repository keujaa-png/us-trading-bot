"""Compositions S&P 500/400/600 depuis Wikipedia -> data/mouv.pkl (date d'effet, ajout, retrait, motif, date d'annonce) """
import re,pandas as pd
from lxml import html
def lire(f,idx):
    d=html.parse(f).getroot()
    # dates des references
    ref={}
    for li in d.xpath('//li[starts-with(@id,"cite_note")]'):
        t=li.text_content(); m=re.findall(r'((?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4})',t)
        if not m: m=re.findall(r'(\d{4}-\d{2}-\d{2})',t)
        ref[li.get('id')]=m[0] if m else None
    L=[]
    for tb in d.xpath('//table[contains(@class,"wikitable")]'):
        h=' '.join(tb.xpath('.//th')[i].text_content() for i in range(min(8,len(tb.xpath('.//th')))))
        if 'Added' not in h: continue
        span={}
        for tr in tb.xpath('.//tr'):
            c=tr.xpath('./td')
            if not c and not span: continue
            row=[];ci=0;k=0
            while ci<7:
                if ci in span and span[ci][1]>0:
                    row.append(span[ci][0]); span[ci]=(span[ci][0],span[ci][1]-1); ci+=1; continue
                if k>=len(c): break
                x=c[k];k+=1
                r=int(x.get('rowspan') or 1); n=int(x.get('colspan') or 1)
                rr=[a.get('href').split('#')[-1] for a in x.xpath('.//sup//a') if a.get('href')]
                v=(re.sub(r'\[\d+\]|\[\w\]','',x.text_content()).strip(),rr)
                for _ in range(n):
                    row.append(v)
                    if r>1: span[ci]=(v,r-1)
                    ci+=1
            if len(row)<6: continue
            rr=[ref.get(u) for v in row for u in v[1]]; rr=[pd.to_datetime(u,errors='coerce') for u in rr if u]
            L.append([idx]+[v[0] for v in row[:6]]+[min(rr) if rr else pd.NaT])
    t=pd.DataFrame(L,columns=['indice','date','ajout','nom_ajout','retrait','nom_retrait','motif','annonce'])
    t['date']=pd.to_datetime(t['date'],errors='coerce'); return t.dropna(subset=['date'])
A=pd.concat([lire('data/Historical_components_of_the_S26P_500.html','500'),lire('data/List_of_S26P_400_companies.html','400'),lire('data/List_of_S26P_600_companies.html','600'),lire('data/Historical_components_of_the_S26P_600.html','600')]).drop_duplicates(['indice','date','ajout','retrait'])
A['annonce']=pd.to_datetime(A.annonce)
A.to_pickle('data/mouv.pkl')
for i,g in A.groupby('indice'): print(i,len(g),g.date.min(),g.date.max(),g.groupby(g.date.dt.year).size().to_dict())
g=A[A.indice=='500']; e=(g.date-g.annonce).dt.days
print(g.head(8).to_string()); print(e.describe(),e.notna().groupby(g.date.dt.year).agg(['sum','size']).T.to_string())
print(e.groupby(g.date.dt.year).median().to_string())
