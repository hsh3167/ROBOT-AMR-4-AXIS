"""단독형 (책상 위) V4 넘어짐 검토. python analysis/stability_standalone.py
- 로봇 질량/무게중심: analysis/mass_props.py (STL 부피 x 밀도, 구매·분해품 가정 질량). Kobra PSU 약 1.0 kg (Anycubic 부품 사양 1025 g, 포장 포함일 수 있음)
- 지지 다각형 = 바닥판(Kobra 베드 430x430) 모서리 Kobra 발 4개 (x ±195, 앞/뒤 끝 -20)
- 관절 범위 전체를 훑어 (직렬: J1 lim_1 x J2 ±150, 5절: 도달 가능한 모든 점) Z 최고 + 물건 1 kg 최악 자세를 찾음
- a_tip = 그 방향으로 팔(움직이는 질량)이 가속/감속할 때 넘어지기 시작하는 가속도 = g * M * d / sum(m_arm * h)
  d = 무게중심에서 발 선까지 거리, h = 책상 위 높이"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cad'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kinematics as K
import mass_props as MP
from params import SERIAL4 as S, FIVEBAR4 as F
g = 9.81


def transforms(robot, x, y, zc, st):
    if robot == 'serial':
        q1, q12 = math.radians(st['q1']), math.radians(st['q1'] + st['q2'])
        T = {'base': (0, 0, 0, 0), 'carriage': (0, 0, zc, 0), 'link1': (0, 0, zc, q1), 'link2': (*st['E'], zc, q12)}
    else:
        T = {'base': (0, 0, 0, 0), 'carriage': (0, 0, zc, 0),
             'proxA': (-F['d'] / 2, 0, zc, math.radians(st['qA'])), 'proxB': (F['d'] / 2, 0, zc, math.radians(st['qB'])),
             'distL': (*st['EA'], zc, math.radians(st['phiL'])), 'distR': (*st['EB'], zc, math.radians(st['phiR']))}
    for k in ('tool', 'jawL', 'jawR'):
        T[k] = (x, y, zc, 0)
    return T


def points(robot, B, meta, x, y, zc, pay, st, skip_bodies=()):
    T = transforms(robot, x, y, zc, st); dz = -meta['common']['desk_z']      # 책상 기준 높이
    out = []
    for b, v in B.items():
        if b in skip_bodies: continue
        tx, ty, tz, a = T[b]; cx, cy, cz = v['c']
        out.append((v['m'], tx + cx * math.cos(a) - cy * math.sin(a), ty + cx * math.sin(a) + cy * math.cos(a), tz + cz + dz, b != 'base'))
    out.append((pay, x, y, zc + meta['info']['tip_z'] + 15 + dz, True))
    return out


def samples(robot):
    res = []
    if robot == 'serial':
        for q1 in np.arange(S['lim_1'][0], S['lim_1'][1] + 0.1, 4):
            for q2 in np.arange(-150, 151, 6):
                E = (S['L1'] * math.cos(math.radians(q1)), S['L1'] * math.sin(math.radians(q1)))
                x = E[0] + S['L2'] * math.cos(math.radians(q1 + q2)); y = E[1] + S['L2'] * math.sin(math.radians(q1 + q2))
                res.append((x, y, dict(q1=q1, q2=q2, E=E)))
    else:
        for x in range(-420, 421, 10):
            for y in range(-150, 421, 10):
                try:
                    st = K.fivebar_ik(x, y, F['d'], F['L1'], F['L2'])
                except (ValueError, ZeroDivisionError):
                    continue
                if F['lim_A'][0] - 4 <= st['qA'] % 360 <= F['lim_A'][1] + 4 and F['lim_B'][0] - 4 <= ((st['qB'] + 180) % 360) - 180 <= F['lim_B'][1] + 4:
                    res.append((x, y, st))
    return res


def analyse(robot, pay=1.0, skip=None, edges=None):
    B, meta = MP.bodies(robot, skip)
    P = meta['common']
    if edges is None:
        gy0, gy1 = P['gplate_y']; edges = (-195.0, 195.0, gy0 + 20, gy1 - 20)
    x0, x1, y0, y1 = edges
    zc = meta['info']['zc_max']
    worst = None; M = None
    for x, y, st in samples(robot):
        p = points(robot, B, meta, x, y, zc, pay, st)
        M = sum(q[0] for q in p); cx = sum(q[0] * q[1] for q in p) / M; cy = sum(q[0] * q[2] for q in p) / M
        hm = sum(q[0] * q[3] for q in p if q[4]) / 1000
        for nm, d in (('앞', y1 - cy), ('뒤', cy - y0), ('오른쪽', x1 - cx), ('왼쪽', cx - x0)):
            a = g * M * d / 1000 / hm
            if worst is None or a < worst['a']:
                worst = dict(a=a, edge=nm, d=d, x=x, y=y, cx=cx, cy=cy)
    return M, worst, edges


if __name__ == '__main__':
    print(__doc__.split('\n')[0])
    for robot in ('serial', 'fivebar'):
        nm = '직렬' if robot == 'serial' else '5절'
        M, w, e = analyse(robot)
        print(f'\n[{nm}] 전체 {M - 1:.1f} kg + 물건 1 kg, 발 선 x {e[0]:.0f}~{e[1]:.0f} y {e[2]:.0f}~{e[3]:.0f}')
        print(f'  최악: 끝단 ({w["x"]:.0f}, {w["y"]:.0f}), Z 최고 -> 무게중심 ({w["cx"]:.0f}, {w["cy"]:.0f}), {w["edge"]} 발 선까지 {w["d"]:.0f} mm, '
              f'팔 가속 {w["a"]:.1f} m/s2 이상에서 넘어지기 시작')
        Bm, meta = MP.bodies(robot)
        P = meta['common']; bx0, bx1 = P['base_x']; by0, by1 = P['base_y']
        M3, w3, _ = analyse(robot, skip='바닥판|PSU|AC 인렛|PSU 고정|PSU 단자|미끄럼', edges=(bx0, bx1, by0, by1))
        print(f'  참고 - 바닥판·PSU 없이 베이스판(x {bx0:.0f}~{bx1:.0f}, y {by0:.0f}~{by1:.0f})만: 최악 {w3["edge"]} 여유 {w3["d"]:.0f} mm, '
              f'{w3["a"]:.1f} m/s2 (끝단 {w3["x"]:.0f}, {w3["y"]:.0f})')
    print('\n판단: 바닥판(Kobra 베드 알루판) + PSU 뒤쪽 배치로 책상 고정 없이도 넘어지지 않음 (팔 최대 가속은 0.3~0.7 m/s2 수준).'
          '\n      바닥판 없이 베이스판만이면 팔을 옆/앞으로 끝까지 뻗을 때 여유가 작아 위험 -> 바닥판 필수.')
