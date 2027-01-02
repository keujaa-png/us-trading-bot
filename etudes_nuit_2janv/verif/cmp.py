import sys; exec(open('/tmp/nuit/verif/g3.py').read().split("def l(n,x)")[0])
q=r+car; t=pd.read_csv('/tmp/nuit/wt/recherche/suivi_trades.csv',parse_dates=['jour']); y=t[t.idee=='yen'].set_index('jour').brut
print(pd.DataFrame({'6J':y,'comptant+int':(1e4*q).round(1).reindex(y.index),'comptant':(1e4*r).round(1).reindex(y.index)}).T.to_string())
x=1e4*q[g&~lun]; print('12 dernières opérations, moyenne glissante la pire depuis 2011 :',x['2011':].rolling(12).mean().min().round(1),'| part des fenêtres de 12 sous -7.8 : %.1f%%'%(100*(x['2011':].rolling(12).mean().dropna()<-7.8).mean())); print(x['2026':].round(0).tolist())
