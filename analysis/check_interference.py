"""V2 설계 검증: 부품 간 간섭 전수 점검 (out/<robot>/stl + bodies.json).
1) 같은 바디 안 부품끼리 (고정 조립 상태)
2) 서로 움직이는 바디끼리: 작업영역 격자 x Z 3단 x 손목 yaw x 그리퍼 열림 전체 자세
충돌 후보(fcl) -> 실제 겹침 부피(manifold boolean) 계산. 겹침 부피 > TH mm^3 만 보고.
의도된 끼워맞춤(축-구멍, 베어링-구멍)은 STL 근사 오차로 아주 작은 부피가 나오므로 TH 로 거른다.
실행: python analysis/check_interference.py
"""
import json, math, os, sys, itertools
import numpy as np, trimesh
from trimesh.collision import CollisionManager
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, os.path.join(ROOT, 'cad'))
TH = 20.0        # mm^3

def Tz(x, y, z, a=0.0):
    c, s = math.cos(a), math.sin(a)
    T = np.eye(4); T[:2, :2] = [[c, -s], [s, c]]; T[:3, 3] = [x, y, z]; return T

def load(name):
    M = json.load(open(os.path.join(ROOT, 'out', name, 'bodies.json'), encoding='utf-8'))
    parts = []
    for b, ps in M['bodies'].items():
        for p in ps:
            m = trimesh.load(os.path.join(ROOT, 'out', name, 'stl', p['file']))
            if not m.is_watertight:          # STEP 원본 메쉬(스토퍼 등)가 닫혀 있지 않으면 볼록 껍질로 대체 (보수적)
                m = m.convex_hull
            parts.append(dict(body=b, name=p['name'], file=p['file'], mesh=m))
    return M, parts

def poses_fivebar(M, x, y, zc, yaw, grip):
    A = M['arm']; d, L1, L2 = A['d'], A['L1'], A['L2']; o = {}
    for k, bx, sg in (('A', -d / 2, 1), ('B', d / 2, -1)):
        vx, vy = x - bx, y; r = math.hypot(vx, vy); c = (r * r + L1 * L1 - L2 * L2) / (2 * L1 * r)
        if abs(c) > 1: return None
        q = math.atan2(vy, vx) + sg * math.acos(c); o['q' + k] = q; o['E' + k] = (bx + L1 * math.cos(q), L1 * math.sin(q))
    pL = math.atan2(y - o['EA'][1], x - o['EA'][0]); pR = math.atan2(y - o['EB'][1], x - o['EB'][0])
    qa = math.degrees(o['qA']); qb = (math.degrees(o['qB']) + 180) % 360 - 180
    if not (A['lim_A'][0] <= qa <= A['lim_A'][1] and A['lim_B'][0] <= qb <= A['lim_B'][1]): return None
    T = {'base': np.eye(4), 'carriage': Tz(0, 0, zc), 'proxA': Tz(-d / 2, 0, zc, o['qA']), 'proxB': Tz(d / 2, 0, zc, o['qB']),
         'distL': Tz(*o['EA'], zc, pL), 'distR': Tz(*o['EB'], zc, pR)}
    return T

def poses_serial(M, x, y, zc, yaw, grip):
    A = M['arm']; L1, L2 = A['L1'], A['L2']
    c2 = (x * x + y * y - L1 * L1 - L2 * L2) / (2 * L1 * L2)
    if abs(c2) > 1: return None
    q2 = -math.acos(c2); q1 = math.atan2(y, x) - math.atan2(L2 * math.sin(q2), L1 + L2 * math.cos(q2))
    a = math.degrees(q1); a = a + 360 if a < -180 else a; a = a - 360 if a > 270 else a
    if not (A['lim_1'][0] <= a <= A['lim_1'][1]): return None
    E = (L1 * math.cos(q1), L1 * math.sin(q1))
    return {'base': np.eye(4), 'carriage': Tz(0, 0, zc), 'link1': Tz(0, 0, zc, q1), 'link2': Tz(*E, zc, q1 + q2)}

def full_pose(T, x, y, zc, yaw, grip):
    t = Tz(x, y, zc, math.radians(yaw)); T = dict(T); T['tool'] = t
    T['jawL'] = t @ Tz(-grip, 0, 0); T['jawR'] = t @ Tz(grip, 0, 0); return T

def overlap(m1, T1, m2, T2):
    a = m1.copy(); a.apply_transform(T1); b = m2.copy(); b.apply_transform(T2)
    try:
        i = trimesh.boolean.intersection([a, b], engine='manifold')
        return float(i.volume) if i is not None and len(i.faces) else 0.0
    except Exception as e:
        return -1.0

def run(name, posef, grid, extra):
    M, parts = load(name); info = M['info']
    print(f'\n===== {name}: {len(parts)} parts, zc {info["zc_min"]}..{info["zc_max"]}, tip_z {info["tip_z"]}')
    cm = CollisionManager()
    for i, p in enumerate(parts): cm.add_object(str(i), p['mesh'])
    found = {}; evals = {}
    def check(T, tag, same_body):
        for i, p in enumerate(parts): cm.set_transform(str(i), T[p['body']])
        hit, pairs = cm.in_collision_internal(return_names=True)
        for a, b in pairs:
            i, j = sorted((int(a), int(b))); pi, pj = parts[i], parts[j]
            if (pi['body'] == pj['body']) != same_body: continue
            if not same_body and tag.endswith('grip0') is False and {'피니언', '랙'} <= {pi['name'][:3].strip(), pj['name'][:3].strip()} | {pi['name'].split()[0], pj['name'].split()[0]}:
                continue                                    # V5: 기어 맞물림 (시뮬레이션은 피니언을 돌리지 않음) -> 닫힘(grip0)에서만 검사
            key = (pi['name'], pj['name'], pi['body'], pj['body'])
            if key in found and found[key][2] >= 3: continue
            if key not in found and evals.get(key, 0) >= 8: continue     # 동심 끼워맞춤 등 반복 후보는 8회 검사 후 생략
            evals[key] = evals.get(key, 0) + 1
            v = overlap(pi['mesh'], T[pi['body']], pj['mesh'], T[pj['body']])
            if v > TH or v < 0:
                f = found.setdefault(key, [v, tag, 0]); f[2] += 1
                if v > f[0]: f[0], f[1] = v, tag
    # 1) 같은 바디 (기준 자세)
    x0, y0 = extra[0]
    T = full_pose(posef(M, x0, y0, info['zc_min'] + 50, 0, 0), x0, y0, info['zc_min'] + 50, 0, 0)
    check(T, f'home', True)
    print('-- 같은 바디 안 겹침 (부피 > %.0f mm3):' % TH)
    for (a, b, ba, bb), (v, tag, n) in sorted(found.items(), key=lambda kv: -kv[1][0]):
        print(f'   [{ba}] {a}  <->  {b} : {v:.0f} mm3')
    found.clear(); evals.clear()
    # 2) 움직이는 바디 사이
    n = 0
    for (x, y) in list(grid) + list(extra):
        for zc in (info['zc_min'], info['zc_min'] + 50, info['zc_max']):
            for yaw in (-90, 0, 90, 180):
                base = posef(M, x, y, zc, yaw, 0)
                if base is None: continue
                for grip in (0, 6, 12):         # V5: 집게 한쪽 이동 0..12 mm
                    check(full_pose(base, x, y, zc, yaw, grip), f'x{x} y{y} zc{zc} yaw{yaw} grip{grip}', False); n += 1
    print(f'-- 서로 다른 바디 겹침 ({n} 자세 검사):')
    act = []
    for (a, b, ba, bb), (v, tag, cnt) in sorted(found.items(), key=lambda kv: -kv[1][0]):
        if ('원점 스위치' in a or '원점 스위치' in b) and 0 <= v <= 90:     # 레버(14x4x1.5=84 mm3)만 눌리는 접촉 = 정상 작동
            act.append(f'   (스위치 작동) [{ba}] {a} <-> [{bb}] {b} : 최대 {v:.0f} mm3 @ {tag}'); continue
        print(f'   [{ba}] {a}  <->  [{bb}] {b} : 최대 {v:.0f} mm3 @ {tag} (자세 {cnt}+)')
    print('\n'.join(act) if act else '   (스위치 작동 접촉 없음)')
    return found

if __name__ == '__main__':
    from params import FIVEBAR as F, SERIAL as S
    which = sys.argv[1:] or ['fivebar', 'serial']
    for name in which:
        A = F if name == 'fivebar' else S
        xs = np.arange(A['ws_x'][0], A['ws_x'][1] + 1, 20); ys = np.arange(A['ws_y'][0], A['ws_y'][1] + 1, 20)
        grid = [(float(x), float(y)) for x in xs for y in ys]
        if 'tray' in A:                                  # 직렬: 로봇 오른쪽 옆 내려놓는 자리 (바닥판 위)
            tx0, tx1, ty0, ty1 = A['tray']
            grid += [(float(x), float(y)) for x in np.arange(tx0, tx1 + 1, 20) for y in np.arange(ty0, ty1 + 1, 20)]
        extra = [(0.0, 170.0)] if name == 'fivebar' else [(0.0, 190.0)]
        run(name, poses_fivebar if name == 'fivebar' else poses_serial, grid, extra)
