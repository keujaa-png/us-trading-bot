import sys; sys.path.insert(0, "/tmp/nuit/agents/options")
import io as _io, contextlib
with contextlib.redirect_stdout(_io.StringIO()):
    from vague1 import *
from controles import ligne
es = prix(["ES=F"])["ES=F"].pct_change(fill_method=None); es = es.where(es.abs() < .15)
for nom, r in (("couverture SPY (16h00)", X.SPY), ("couverture contrat ES (Yahoo)", es)):
    k_ = couverture(dF, n, r); y_ = (dF - k_.shift(1) * r) / F.shift(1); c_ = .0275 + k_.abs() * .3e-4
    for na, s_ in (("complet", s17), ("acheteur", s17.clip(lower=0))):
        for d in (0, 1): ligne(f"{nom} {na} retard {d}", poche_vx(y_, s_.shift(d).fillna(0), chg, F, 1, cout_pt=c_))
