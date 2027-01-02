"""companyfacts -> data/comptes.parquet (cik, tag, fin, debut, val, form, accn, filed) pour quelques postes"""
import zipfile,json,pandas as pd,time
S=pd.read_pickle('data/societes.pkl'); z=zipfile.ZipFile('sec/companyfacts.zip'); t0=time.time()
G=['Assets','NetIncomeLoss','ProfitLoss','NetCashProvidedByUsedInOperatingActivities','NetCashProvidedByUsedInOperatingActivitiesContinuingOperations','GrossProfit','Revenues','RevenueFromContractWithCustomerExcludingAssessedTax','SalesRevenueNet','CostOfRevenue','CostOfGoodsAndServicesSold','CostOfGoodsSold','CommonStockSharesOutstanding','WeightedAverageNumberOfDilutedSharesOutstanding','PaymentsForRepurchaseOfCommonStock','ResearchAndDevelopmentExpense']
L=[]
for c in S.cik:
    try: j=json.loads(z.read(f'CIK{c:010d}.json'))['facts']
    except KeyError: continue
    for ns,tags in (('us-gaap',G),('dei',['EntityCommonStockSharesOutstanding'])):
        for t in tags:
            u=j.get(ns,{}).get(t)
            if not u: continue
            for un,v in u['units'].items():
                if un not in('USD','shares'): continue
                for x in v:
                    if x.get('form') in('10-K','10-Q','10-K/A','10-KT','10-Q/A'): L.append((c,t,x['end'],x.get('start'),x['val'],x['form'],x['accn'],x['filed']))
X=pd.DataFrame(L,columns=['cik','tag','fin','debut','val','form','accn','filed'])
for k in('fin','debut','filed'): X[k]=pd.to_datetime(X[k],errors='coerce')
X.to_parquet('data/comptes.parquet'); print(len(X),X.cik.nunique(),round(time.time()-t0)); print(X.groupby(X.filed.dt.year).cik.nunique().to_dict()); print(X.tag.value_counts().to_string())
