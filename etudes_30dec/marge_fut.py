import sys,io as _io
_o=sys.stdout; sys.stdout=_io.StringIO()
from egal2 import *
sys.stdout=_o
mg=bon[1].reindex(I)['2011':]; w=VX.reindex(I)['2011':]; z=df_.ez['2011':]
for t in (.06,.08,.10,.15): need=mg+.5*w+z*t; print(f"marge futures {t:.0%} du nominal : dépasse 100 % du compte {(need>1).mean():.1%} des jours, moyenne {need.mean():.0%}, max {need.max():.0%}")
