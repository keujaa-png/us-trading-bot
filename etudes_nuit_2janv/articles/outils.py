import sys; sys.path.insert(0, "/tmp/nuit/kit"); sys.path.insert(0, "/tmp/nuit/agents/articles")
import warnings; warnings.filterwarnings("ignore")
from juge import *
from univers import *

COMP = []
def gain_poids(w, x, f=1, cout=1e-4, pret=0., cash=True):
    """w : poids décidés à la clôture de t (une colonne par titre). Gain en plus du cash, net de frais. Cash placé ou emprunté au taux du cash."""
    w = w.reindex(index=I, columns=x.columns).fillna(0)
    h = w.shift(1).fillna(0)
    g = (h * x.fillna(0)).sum(axis=1) - (h.sum(axis=1) * CASH if cash else 0)
    return g - w.diff().abs().sum(axis=1).fillna(0) * cout * f - h.clip(upper=0).abs().sum(axis=1) * pret / 252 * f

def mens(w):
    """Poids décidés en fin de mois, gardés ensuite."""
    return w.where(FIN, np.nan).ffill().fillna(0)

def stats(g, a=None, b=None):
    g = g[a:b]; g = g[g.ne(0).cumsum() > 0]
    if len(g) < 60: return "trop court"
    e = (1 + g + CASH.reindex(g.index)).cumprod()
    return f"gain/an {100*(e.iloc[-1]**(252/len(g))-1):5.1f} %, agitation {100*g.std()*252**.5:4.1f} %, Sharpe {sharpe(g) if len(g)>250 else g.mean()/g.std()*252**.5:+.2f}, perte {100*(e/e.cummax().clip(lower=1)-1).min():.0f} %  ({g.index[0]:%m/%Y}-{g.index[-1]:%m/%Y}, {len(g)} j)"

def comparer(nom, g, fin_article, annonce):
    """Série brute (non ramenée à 5 %), avant et après la fin des données de l'article."""
    fin_article = pd.Timestamp(fin_article)
    t = f"  [{nom}] annoncé : {annonce}\n     période de l'article : {stats(g, None, fin_article)}\n     APRÈS l'article      : {stats(g, fin_article + pd.Timedelta(days=1), None)}"
    print(t, flush=True); open("/tmp/nuit/agents/articles/comparaisons.txt", "a").write(t + "\n")
