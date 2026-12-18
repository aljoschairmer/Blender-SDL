import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G, details as D
out = sys.argv[1]; os.makedirs(out, exist_ok=True); t = time.time()
P = G.assemble()
P['hull'] = G.diff(P['hull'], D.hull_cutters(P['hull'])); print('hull', P['hull'].is_watertight, round(time.time() - t, 1))
P['nacelle'] = G.diff(P['nacelle'], D.nacelle_cutters()); print('nacelle', P['nacelle'].is_watertight)
P['fin'] = G.diff(P['fin'], D.fin_cutters(P['fin'])); print('fin', P['fin'].is_watertight)
P['stab'] = G.diff(P['stab'], D.stab_cutters(P['stab'])); print('stab', P['stab'].is_watertight)
for s, k in ((1, 'wing_L'), (-1, 'wing_R')):
    P[k] = G.diff(P[k], D.wing_cutters(P[k], s)); print(k, P[k].is_watertight)
for k, m in P.items(): m.export(os.path.join(out, k + '.ply'))
print('done', round(time.time() - t, 1))
