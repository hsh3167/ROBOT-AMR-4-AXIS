"""V5.2 체결 검사: cad/fasten.put 으로 넣은 모든 나사에 대해
  1) 구멍 없음  : 몸통 심(지름 0.6d)이 같은 바디의 다른 부품과 겹치면 = 그 부품에 구멍이 없음
  2) 머리 간섭  : 머리·너트가 다른 부품과 겹침 = 머리/너트 자리 없음
  3) 안 잡힘    : 끝 3 mm 둘레(지름 d+4)에 아무 부품이 없음 = 허공에 떠 있는 나사 (너트 체결은 제외)
실행: python analysis/check_fasteners.py [serial fivebar]   (먼저 python cad/build_v5.py)"""
import json, os, sys
import numpy as np, trimesh
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'cad'))
HEAD = {2: (3.8, 2.0), 2.5: (4.5, 2.5), 3: (5.5, 3.0), 4: (7.0, 4.0), 5: (8.5, 5.0), 6: (10.0, 6.0)}
PAN = {2: (4.0, 1.6), 2.5: (5.0, 1.8), 3: (5.6, 2.1)}


def cylinder(p, n, r, a, b):
    """p + n*a .. p + n*b 구간, 반지름 r"""
    p = np.array(p); n = np.array(n)
    c = trimesh.creation.cylinder(radius=r, segment=[p + n * a, p + n * b], sections=24)
    return c


def inter(a, b):
    try:
        return float(trimesh.boolean.intersection([a, b], engine='manifold').volume)
    except Exception:
        return 0.0


def check(name):
    M = json.load(open(os.path.join(ROOT, 'out', name, 'bodies.json'), encoding='utf-8'))
    parts = {}
    for bn, ps in M['bodies'].items():
        L = []
        for p in ps:
            if p['name'].startswith('체결'):
                continue
            m = trimesh.load(os.path.join(ROOT, 'out', name, 'stl', p['file']))
            if not m.is_watertight:
                trimesh.repair.fill_holes(m)
            L.append((p['name'], m, np.array(p['bbox'])))
        parts[bn] = L
    bad = []
    for f in M['fasteners']:
        d, Lf, p, n = f['d'], f['L'], np.array(f['p']), np.array(f['n'])
        hd, hh = (HEAD if f['head'] == 'sh' else PAN)[d]
        core = cylinder(p, n, 0.3 * d, 0.3, Lf - 0.3)
        head = cylinder(p, n, hd / 2 - 0.15, -hh + 0.1, -0.15)
        tip = cylinder(p, n, d / 2 + 2.0, Lf - 3.0, Lf - 0.2)
        lo = np.minimum(p - n * hh, p + n * Lf) - hd; hi = np.maximum(p - n * hh, p + n * Lf) + hd
        near = [(nm, m) for nm, m, bb in parts[f['body']] if np.all(bb[:3] <= hi) and np.all(bb[3:] >= lo)]
        miss = [(nm, v) for nm, m in near if (v := inter(core, m)) > 0.3]
        clash = [(nm, v) for nm, m in near if (v := inter(head, m)) > 0.5]
        if f.get('nut_h'):
            nut = cylinder(p, n, f['nut_s'] / 2 - 0.15, f['nut_d'] + 0.1, f['nut_d'] + f['nut_h'] - 0.1)
            clash += [('너트 vs ' + nm, v) for nm, m in near if (v := inter(nut, m)) > 0.5]
        grip = sum(inter(tip, m) for nm, m in near)
        msg = []
        if miss: msg.append('구멍 없음: ' + ', '.join(f'{nm[:40]} ({v:.1f} mm3)' for nm, v in miss))
        if clash: msg.append('머리 간섭: ' + ', '.join(f'{nm[:40]} ({v:.1f} mm3)' for nm, v in clash))
        if not f['nut'] and grip < 0.25 * tip.volume: msg.append(f'끝이 안 잡힘 (둘레 재료 {grip / tip.volume * 100:.0f}%)')
        if msg:
            bad.append((f['body'], f['label'], [round(v, 1) for v in p], msg))
    print(f'== {name}: 체결 나사 {len(M["fasteners"])}개 검사, 문제 {len(bad)}개')
    for b, lab, p, msg in bad:
        print(f'  [{b}] {lab} @ {p}: ' + ' / '.join(msg))
    return bad


if __name__ == '__main__':
    tot = 0
    for nm in (sys.argv[1:] or ['serial', 'fivebar']):
        tot += len(check(nm))
    sys.exit(1 if tot else 0)
