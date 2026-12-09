"""V5.5 병합 전 검토 (사용자 2026-12-10 "조립 가능한지, 체결 안 된 부분, 강도 약한 곳"):
  1) 체결 안 된 부품: 같은 바디 안에서 나사(몸통 Ø d+1.2 전 길이 + 머리 밑 자리)가 하나도 닿지 않는 부품 목록
  2) 공구 접근: 나사 머리에서 바깥(-n)으로 육각렌치 축 (반경 렌치/2+0.4, 길이 40) 이 같은 바디의 부품과 겹치는지 + 머리 위 빈 길이
     (L렌치 짧은 쪽 약 15~18 mm 이면 들어감. 다른 바디는 관절을 돌려 비킬 수 있어 뺌)
실행: python analysis/review_assembly.py [serial fivebar]"""
import json, os, sys
import numpy as np, trimesh
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
HEAD = {2.5: (4.5, 2.5), 3: (5.5, 3.0), 4: (7.0, 4.0), 5: (8.5, 5.0)}
KEY = {2.5: 2.0, 3: 2.5, 4: 3.0, 5: 4.0}


def cyl(p, n, r, a, b):
    p = np.array(p); n = np.array(n)
    return trimesh.creation.cylinder(radius=r, segment=[p + n * a, p + n * b], sections=20)


def inter(a, b):
    try:
        return float(trimesh.boolean.intersection([a, b], engine='manifold').volume)
    except Exception:
        return 0.0


def run(name):
    M = json.load(open(os.path.join(ROOT, 'out', name, 'bodies.json'), encoding='utf-8'))
    parts = []
    for bn, ps in M['bodies'].items():
        for p in ps:
            if p['name'].startswith('체결'):
                continue
            m = trimesh.load(os.path.join(ROOT, 'out', name, 'stl', p['file']))
            parts.append(dict(body=bn, name=p['name'], tag=p['tag'], m=m, bb=np.array(p['bbox'])))
    touched = set()
    access = []
    for f in M['fasteners']:
        d, L, p, n = f['d'], f['L'], np.array(f['p']), np.array(f['n'])
        hd, hh = HEAD[d]
        shank = cyl(p, n, d / 2 + 0.6, -0.5, L)
        lo = np.minimum(p - n * 45, p + n * L) - hd; hi = np.maximum(p - n * 45, p + n * L) + hd
        key = cyl(p, n, KEY[d] / 2 + 0.4, -hh - 40, -hh - 0.3)
        hit = []
        for i, q in enumerate(parts):
            if not (np.all(q['bb'][:3] <= hi) and np.all(q['bb'][3:] >= lo)):
                continue
            if q['body'] == f['body'] and inter(shank, q['m']) > 0.5:
                touched.add(i)
            if q['body'] != f['body']:
                continue                      # 다른 바디는 자세(관절 각·Z 높이)를 돌려 비킬 수 있음 -> 같은 바디만
            if (v := inter(key, q['m'])) > 1.0:
                free = next((a for a in np.arange(0.3, 40.3, 1.0) if inter(cyl(p, n, KEY[d] / 2 + 0.4, -hh - a - 1.0, -hh - a), q['m']) > 0.05), 40)
                hit.append((q['body'], q['name'][:45], f'{round(v)} mm3, 머리 위 빈 길이 {free:.0f} mm'))
        if hit:
            access.append((f['body'], f['label'], [round(x, 1) for x in p], hit))
    print(f'===== {name}')
    print('-- 1) 나사가 하나도 닿지 않는 부품 (압입·끼움·한 몸이면 정상, 아니면 체결 누락):')
    for i, q in enumerate(parts):
        if i not in touched:
            print(f'   [{q["body"]}] ({q["tag"]}) {q["name"][:90]}')
    print(f'-- 2) 렌치 축이 막히는 나사 {len(access)}개 (조립 순서상 나중에 다는 부품이면 정상):')
    for b, lab, p, hit in access:
        print(f'   [{b}] {lab[:70]} @ {p}: ' + '; '.join(f'{hb}:{hn} {v}' for hb, hn, v in hit))


if __name__ == '__main__':
    for nm in (sys.argv[1:] or ['serial', 'fivebar']):
        run(nm)
