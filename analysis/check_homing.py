"""원점 스위치/하드스톱 순서 점검: 관절 하나만 돌려 가며 '스위치 레버 접촉 각'과 '스토퍼 접촉 각'을 찾는다.
정상 = 작업에 필요한 각도 범위 밖에서, 스위치가 스토퍼보다 먼저 눌림. 실행: python analysis/check_homing.py"""
import json, math, os, sys
import numpy as np, trimesh
from build123d import Pos as _P
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

def Tz(x, y, z, a):
    c, s = math.cos(a), math.sin(a); T = np.eye(4); T[:2, :2] = [[c, -s], [s, c]]; T[:3, 3] = [x, y, z]; return T

def meshes(name, body, key):
    M = json.load(open(os.path.join(ROOT, 'out', name, 'bodies.json'), encoding='utf-8'))
    out = []
    for p in M['bodies'][body]:
        if key in p['name']:
            m = trimesh.load(os.path.join(ROOT, 'out', name, 'stl', p['file']))
            if m.is_watertight:
                out.append((p['name'], m))
            else:                                                     # V5.5: 전체 볼록 껍질 대신 조각별 (레버와 몸체 사이 빈 곳을 채우지 않게)
                for c in m.split(only_watertight=False):
                    try:
                        out.append((p['name'], c if c.is_watertight else c.convex_hull))
                    except Exception:
                        pass                                          # 납작한 조각 (부피 없음)
    return M, out

def vol(a, Ta, b, Tb):
    A = a.copy(); A.apply_transform(Ta); B = b.copy(); B.apply_transform(Tb)
    try:
        i = trimesh.boolean.intersection([A, B], engine='manifold'); return float(i.volume)
    except Exception:
        return 0.0

def sweep(name, body, origin, angles, finger_key, fixed_body, label, extra_T=None):
    M, mov = meshes(name, body, finger_key)
    _, sw = meshes(name, fixed_body, '원점 스위치')
    _, st = meshes(name, fixed_body, '스토퍼')
    first_sw = first_st = None
    for a in angles:
        T = Tz(origin[0], origin[1], 0, math.radians(a)) if extra_T is None else extra_T(a)
        for _, m in mov:
            if first_sw is None and any(vol(m, T, s, np.eye(4)) > 0.5 for _, s in sw): first_sw = a
            if first_st is None and any(vol(m, T, s, np.eye(4)) > 0.5 for _, s in st): first_st = a
        if first_sw is not None and first_st is not None: break
    print(f'{label}: 스위치 눌림 {first_sw}°, 스토퍼 접촉 {first_st}°')

if __name__ == '__main__':
    sys.path.insert(0, os.path.join(ROOT, 'cad'))
    from params import FIVEBAR as F, SERIAL as S
    d = F['d']
    sweep('fivebar', 'proxA', (-d / 2, 0), np.arange(F['lim_A'][1], F['lim_A'][1] + 40, 0.5), '근위', 'carriage', f"5절 J1(qA) 위쪽 (작업 최대 {F['lim_A'][1]}°)")
    sweep('fivebar', 'proxA', (-d / 2, 0), np.arange(F['lim_A'][0], F['lim_A'][0] - 40, -0.5), '근위', 'carriage', f"5절 J1(qA) 아래쪽 (작업 최소 {F['lim_A'][0]}°)")
    sweep('fivebar', 'proxB', (d / 2, 0), np.arange(F['lim_B'][0], F['lim_B'][0] - 40, -0.5), '근위', 'carriage', f"5절 J2(qB) 아래쪽 (작업 최소 {F['lim_B'][0]}°)")
    sweep('fivebar', 'proxB', (d / 2, 0), np.arange(F['lim_B'][1], F['lim_B'][1] + 40, 0.5), '근위', 'carriage', f"5절 J2(qB) 위쪽 (작업 최대 {F['lim_B'][1]}°)")
    sweep('serial', 'link1', (0, 0), np.arange(S['lim_1'][1], S['lim_1'][1] + 40, 0.5), '링크1', 'carriage', f"직렬 J1 위쪽 (작업 최대 {S['lim_1'][1]}°)")
    sweep('serial', 'link1', (0, 0), np.arange(S['lim_1'][0], S['lim_1'][0] - 40, -0.5), '링크1', 'carriage', f"직렬 J1 아래쪽 (작업 최소 {S['lim_1'][0]}°)")
    # 직렬 J2: 링크2를 링크1 프레임에서 회전 (팔꿈치 x=L1), 링크1 의 스위치/J2 하드스톱 스토퍼(V5.4, 범퍼 대체)와 비교
    L1 = S['L1']
    M, mov = meshes('serial', 'link2', '링크2')
    _, sw = meshes('serial', 'link1', '원점 스위치'); _, bp = meshes('serial', 'link1', 'J2 하드스톱'); _, arm1 = meshes('serial', 'link1', '링크1')
    _, wm = meshes('serial', 'link2', '손목 모터')
    r = {}
    for a in np.arange(-130, -185, -0.5):
        T = Tz(L1, 0, 0, math.radians(a))
        if 'sw' not in r and any(vol(m, T, s, np.eye(4)) > 0.5 for _, m in mov for _, s in sw): r['sw'] = a
        if 'bp' not in r and any(vol(m, T, s, np.eye(4)) > 0.5 for _, m in mov for _, s in bp): r['bp'] = a
        if 'wm' not in r and any(vol(m, T, s, np.eye(4)) > 0.5 for _, m in wm for _, s in arm1): r['wm'] = a
        if len(r) == 3: break
    import kinematics as K
    zs = [(*S['ws_x'], *S['ws_y'])] + ([S['tray']] if 'tray' in S else [])
    need = min(K.serial_ik(x, y)['q2'] for (x0, x1, y0, y1) in zs for x in np.arange(x0, x1 + 1, 10) for y in np.arange(y0, y1 + 1, 10))
    print(f"직렬 J2 (작업 최소 {need:.1f}°): 스위치 눌림 {r.get('sw')}°, 하드스톱 스토퍼 접촉 {r.get('bp')}°, 손목모터-링크1 충돌 {r.get('wm')}°")

    # Z: 캐리지를 zc_max 부터 위로 올리며 도그 기둥 -> Z 원점 스위치(레버), 휠 판 -> 위 스토퍼, 그리고 스토퍼까지 가는 동안 캐리지 전체가 스위치 몸체/캡에 닿는지
    for name in ('serial', 'fivebar'):
        info = json.load(open(os.path.join(ROOT, 'out', name, 'bodies.json'), encoding='utf-8'))['info']
        _, dog = meshes(name, 'carriage', 'Z 원점 도그'); _, plate = meshes(name, 'carriage', 'Z 휠 판')
        _, allc = meshes(name, 'carriage', '')
        _, zsw = meshes(name, 'base', 'Z 원점 스위치'); _, zst = meshes(name, 'base', 'Z 상단'); _, cap = meshes(name, 'base', '컬럼 윗캡')
        r = {}
        for dz in np.arange(0, 6.01, 0.25):
            T = Tz(0, 0, info['zc_max'] + dz, 0)
            if 'sw' not in r and any(vol(m, T, s, np.eye(4)) > 0.05 for _, m in dog for _, s in zsw): r['sw'] = dz
            if 'st' not in r and any(vol(m, T, s, np.eye(4)) > 0.5 for _, m in plate for _, s in zst): r['st'] = dz
            if 'st' in r: break
        T = Tz(0, 0, info['zc_max'] + r.get('st', 4), 0)
        bad = [(n1, n2) for n1, m in allc if 'Z 원점 도그' not in n1 for n2, s in zsw + cap if vol(m, T, s, np.eye(4)) > 0.5]
        # 도그가 레버를 얼마나 미는지: 스토퍼 접촉 자세에서 도그-스위치 겹침 (레버만이어야 함)
        print(f"{'직렬' if name == 'serial' else '5절'} Z 위쪽 (작업 최대 zc {info['zc_max']}): 레버 접촉 +{r.get('sw')} mm, 스토퍼 접촉 +{r.get('st')} mm, 스토퍼 위치에서 다른 캐리지 부품-스위치/캡 접촉 {bad or '없음'}")
