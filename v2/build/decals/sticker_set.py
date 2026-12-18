"""Turn flattened livery/window patches into individual stickers (ids, colours, cut contours)."""
import json, numpy as np
from shapely.geometry import shape, box, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
import os
S = os.environ['DECAL_BASE']           # work dir holding liv/stickers.json and liv/windows.json
NAVY, BLUE, WIN = (8, 32, 56), (48, 96, 120), (39, 63, 75)
BLACK = (16, 16, 16)                           # bow strip, matte black (#101010)
MARGIN = 0.3   # mm clear film around artwork

def parts(g):
    return [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if not p.is_empty and p.area > 0.002]

def build():
    st = json.load(open(f'{S}/liv/stickers.json')); win = json.load(open(f'{S}/liv/windows.json'))
    out = []
    for s in st:
        layers = {'navy': shape(s['navy']), 'blue': shape(s['blue'])}
        ink = unary_union(list(layers.values()))
        # cluster ink islands (letters stay together, separated pieces split)
        clusters = parts(ink.buffer(0.35))
        if s['tex'].startswith(('engine', 'float')): clusters = [ink.envelope.buffer(2.0)]   # V2: one sticker each
        if s['tex'].startswith('body') and s['group'].startswith('c') and ink.bounds[2] - ink.bounds[0] > 60:
            # long cheatline: split at the gap behind the wing root (min ink height in the middle 30-70 %)
            x0, y0, x1, y1 = ink.bounds; xs = np.linspace(x0 + 0.3 * (x1 - x0), x0 + 0.7 * (x1 - x0), 200)
            h = [ink.intersection(box(x - 0.05, y0 - 1, x + 0.05, y1 + 1)).area for x in xs]
            xc = xs[int(np.argmin(h))]
            clusters = [box(x0 - 2, y0 - 5, xc, y1 + 5), box(xc, y0 - 5, x1 + 2, y1 + 5)]
            s['split_x'] = float(xc)
        for c in clusters:
            L = {k: v.intersection(c) for k, v in layers.items()}
            u = unary_union(list(L.values()))
            if u.area < 0.05: continue
            out.append(dict(src=s, side=s['side'], tex=s['tex'], layers=L, ink=u))
    for w in win:
        p = shape(w['win']); out.append(dict(src=w, side=w['side'], tex='win:' + w['kind'], layers={'black' if w['kind'] == 'bow strip' else 'win': p}, ink=p))
    # naming
    def name(o):
        t = o['tex']; b = o['ink'].bounds; cx = (b[0] + b[2]) / 2
        if t.startswith('body'):
            g = o['src']['group']
            if g == 'letters': return 'registration N8421B', 3
            w_, h_ = b[2] - b[0], b[3] - b[1]
            if w_ > 30:
                if 'split_x' in o['src']:
                    front = (cx < o['src']['split_x']) if o['side'] == 'L' else (cx > o['src']['split_x'])
                else:                                   # V2: pieces already separate (wing root); front = ahead of the step
                    front = o['src']['anchor3d'][0] < 55
                return ('cheatline front + RENEGADE' if front else 'cheatline rear'), (1 if front else 2)
            a = o['src']['anchor3d']
            if 90 < a[0] < 115 and 15 < a[2] < 23 and h_ < 6: return 'registration N8421B', 3   # V2: rear fuselage below the fin
            if w_ < 8 and h_ < 3: return 'cheatline end tab', 2.5
            return ('fin stripe upper' if b[3] > np.mean([q['ink'].bounds[3] for q in out if q['tex'] == t and q['src']['group'] == g and q['ink'].bounds[2]-q['ink'].bounds[0] < 30]) - 0.01 else 'fin stripe lower'), 4
        if t.startswith('engine'): return 'nacelle Lake 250', 5
        if t.startswith('float'): return 'wing float stripe', 6
        k = t.split(':')[1]; return k, {'windshield': 7, 'side window': 8, 'aft window': 9, 'bow strip': 0.5}[k]
    for o in out:
        o['label'], o['order'] = name(o)
    # fin upper/lower by vertical position among fin pieces
    for side in 'LR':
        fins = [o for o in out if o['side'] == side and o['label'].startswith('fin stripe')]
        kick = [o for o in fins if o['src']['anchor3d'][2] < 20]     # V2: short hull strip (lower cheatline behind the wheel)
        has_rear = any(o['side'] == side and o['label'] == 'cheatline rear' for o in out)
        for o in kick: o['label'] = 'cheatline lower rear' if has_rear else 'cheatline rear'; o['order'] = 2.5 if has_rear else 2
        fins = [o for o in fins if o not in kick]
        fins.sort(key=lambda o: -o['ink'].bounds[3])
        for i, o in enumerate(fins): o['label'] = 'fin stripe upper' if i == 0 else 'fin stripe lower'; o['order'] = 4 + 0.1 * i
    # registration letters: one sticker (several cut pieces, applied together on transfer tape)
    for side in 'LR':
        reg = [o for o in out if o['side'] == side and o['label'] == 'registration N8421B']
        if len(reg) > 1 and all(o['src'] is reg[0]['src'] for o in reg):
            r0 = reg[0]
            r0['layers'] = {k: unary_union([o['layers'][k] for o in reg if k in o['layers']]) for k in r0['layers']}
            r0['ink'] = unary_union([o['ink'] for o in reg])
            out = [o for o in out if o not in reg[1:]]
        reg = [o for o in out if o['side'] == side and o['label'] == 'registration N8421B']
        if len(reg) > 1:                                # letters unrolled on different surface patches: numbered parts
            reg.sort(key=lambda o: o['src']['anchor3d'][0] * (1 if side == 'L' else -1))
            for i, o in enumerate(reg): o['label'] = f'registration N8421B ({i + 1}/{len(reg)})'; o['order'] = 3 + 0.01 * i
    out.sort(key=lambda o: (o['side'], o['order']))
    for side in 'LR':
        k = 1
        for o in [q for q in out if q['side'] == side]:
            o['id'] = f'{side}{k}'; k += 1
    for o in out:
        cut = unary_union([o['ink'].buffer(MARGIN, join_style=1)])
        if o['tex'].startswith(('engine', 'float')): cut = cut.buffer(0.8, join_style=1).buffer(-0.8, join_style=1)   # bridge small gaps: one cut
        cut = unary_union([Polygon(p.exterior) for p in parts(cut)])
        o['cut'] = cut.simplify(0.01)
        # move to origin
        if 'fo' in o['src']:
            q = o['ink'].representative_point()          # V2: a point on the artwork (guide dot sits on the sticker)
            fo = np.array(o['src']['fo']); i = np.argmin(((fo - [q.x, q.y]) ** 2).sum(1))
            o['pos3d'] = o['src']['p3'][i]
        else:
            o['pos3d'] = o['src']['anchor3d']
        b = o['cut'].bounds
        o['off'] = (b[0], b[1])
        f = lambda g: affinity.translate(g, -b[0], -b[1])
        o['cut'] = f(o['cut']); o['layers'] = {k: f(v).simplify(0.008) for k, v in o['layers'].items()}; o['ink'] = f(o['ink'])
        o['w'], o['h'] = b[2] - b[0], b[3] - b[1]
    return out

if __name__ == '__main__':
    for o in build():
        s = o['src']
        print(f"{o['id']:4s} {o['label']:28s} {o['w']:6.2f} x {o['h']:5.2f} mm  pieces(cut) {len(parts(o['cut']))}  stretch p95 {s['strain_p95']*100:.2f}%")
