"""AMR(Pro Rev17f) + SCARA V4 넘어짐 / 뒤 캐스터 들림 검토.
python analysis/amr_tipover.py
AMR 데이터 출처: C:\\AI_Work\\amr_project (cad/layout.json, design_state.md, cad-output/drive_sim.json, 2026-11-21)
가정 표시: [가정]"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cad'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kinematics as K
import mass_props as MP
from params import COMMON as C, SERIAL4 as S, FIVEBAR4 as F
g = 9.81

AMR = dict(
    m=35.0,             # layout.json suspension.design_mass_without_arm_kg (설계값, 실측 아님)
    cg=(0.0, 0.0, 220.0),   # [가정] Y=0: 정지 하중 앞/뒤 캐스터 81.1/82.1 N에서 거의 가운데. 높이 220: drive_sim은 팔 포함 55 kg에서 250 가정 -> 팔 없으면 낮게
    front_y=193.0,      # 앞 캐스터 접지: 스위블 Y215 - 트레일 22 (전진 중, 바퀴가 뒤로 끌림). 후진 뒤면 237
    rear_y=-215.0, drive_y=0.0, drive_x=211.0, caster_x=138.0,
    rear_pair_N_55kg=82.1,   # drive_sim.json static_loads_N.rear_caster_pair (55 kg)
    lift_a_ref=1.5,          # design_state.md: Pro 뒤 캐스터 들림 시작 1.5~1.75 m/s2 (55 kg, 무게중심 250)
    estop_limit=1.4,         # design_state.md: E-stop 감속은 1.4 m/s2 이하 권장
    deck_top=286.0,
)
BASE_Z = AMR['deck_top'] + C['base_t']        # 로봇 원점 z (베이스판 윗면) 의 바닥 높이
MOUNT = C['mount_y']


_CACHE = {}


def robot_points(robot, x, y, zc, pay, with_cw=True):
    """로봇 각 바디 질량점을 AMR 좌표 (Y 앞, Z 바닥 기준)로. with_cw=False: CAD의 뒤 균형추를 뺌"""
    key = (robot, with_cw)
    if key not in _CACHE:
        _CACHE[key] = MP.bodies(robot, None if with_cw else '균형추')
    B, meta = _CACHE[key]
    T = {}
    if robot == 'serial':
        st = K.serial_ik(x, y, S['L1'], S['L2'])
        q1, q12 = math.radians(st['q1']), math.radians(st['q1'] + st['q2'])
        T = {'base': (0, 0, 0, 0), 'carriage': (0, 0, zc, 0), 'link1': (0, 0, zc, q1), 'link2': (*st['E'], zc, q12)}
    else:
        st = K.fivebar_ik(x, y, F['d'], F['L1'], F['L2'])
        T = {'base': (0, 0, 0, 0), 'carriage': (0, 0, zc, 0),
             'proxA': (-F['d'] / 2, 0, zc, math.radians(st['qA'])), 'proxB': (F['d'] / 2, 0, zc, math.radians(st['qB'])),
             'distL': (*st['EA'], zc, math.radians(st['phiL'])), 'distR': (*st['EB'], zc, math.radians(st['phiR']))}
    for k in ('tool', 'jawL', 'jawR'):
        T[k] = (x, y, zc, 0)
    pts = []
    for b, v in B.items():
        tx, ty, tz, a = T[b]; cx, cy, cz = v['c']
        X = tx + cx * math.cos(a) - cy * math.sin(a); Y = ty + cx * math.sin(a) + cy * math.cos(a); Z = tz + cz
        pts.append((b, v['m'], X, Y + MOUNT, Z + BASE_Z, b not in ('base',)))
    tip_z = meta['info']['tip_z']
    pts.append(('payload', pay, x, y + MOUNT, zc + tip_z + 15 + BASE_Z, True))
    return pts


def analyse(robot, x, y, zc, pay, a_arm=1.0, ped=0.0, cw=0.0, with_cw=True):
    pts = robot_points(robot, x, y, zc, pay, with_cw)
    pts = [(n, m, X, Y, Z + ped, mv) for n, m, X, Y, Z, mv in pts]
    if cw > 0:       # 뒤쪽 균형추 (Kobra 베드 알루판·PSU 등 분해품), AMR 상판 뒤 끝 Y-250
        pts.append(('counterweight', cw, 0, -250.0, AMR['deck_top'] + 20, False))
    if ped > 0:      # 받침대 (PETG 프린트, 높이 ped, 단면 270x360 가정 질량 1 kg/100mm)
        pts.append(('pedestal', 0.01 * ped, 0, -125 + MOUNT, AMR['deck_top'] + ped / 2, False))
    A = AMR
    all_ = [('AMR', A['m'], *A['cg'], False)] + pts
    M = sum(p[1] for p in all_)
    cgY = sum(p[1] * p[3] for p in all_) / M; cgZ = sum(p[1] * p[4] for p in all_) / M; cgX = sum(p[1] * p[2] for p in all_) / M
    # 1) 앞 캐스터 선 기준 전도: 감속 a 에서 sum m(g(Yf - Y) - a Z) = 0
    resist = sum(m * g * (A['front_y'] - Y) for _, m, X, Y, Z, mv in all_)
    over_z = sum(m * Z for _, m, X, Y, Z, mv in all_) / 1000
    arm_m = sum(m for _, m, X, Y, Z, mv in all_ if mv)
    a_tip = resist / 1000 / over_z
    # 2) 뒤 캐스터 들림 (AMR 시뮬레이션 결과로 보정한 근사): R = R0 - dM / lever
    R0 = A['rear_pair_N_55kg'] * M / 55.0                       # [가정] 무게에 비례 (스프링 심은 55 kg 기준으로 맞춤)
    lever = A['rear_pair_N_55kg'] / (55.0 * A['lift_a_ref'] * 0.250)   # 1/m (55 kg, 1.5 m/s2, 무게중심 0.25 m 에서 R=0)
    dM_static = sum(m * g * Y for _, m, X, Y, Z, mv in pts) / 1000 + (0 if ped == 0 else 0)
    R_static = R0 - dM_static * lever
    a_lift = (R0 / lever - dM_static) / (sum(m * Z for _, m, X, Y, Z, mv in all_) / 1000)
    # 팔 가속 반력 (팔이 앞으로 가속/감속, a_arm) 포함한 들림 감속
    a_lift_arm = (R0 / lever - dM_static - arm_m * a_arm * (sum(m * Z for _, m, X, Y, Z, mv in all_ if mv) / max(arm_m, 1e-9)) / 1000) / (sum(m * Z for _, m, X, Y, Z, mv in all_) / 1000)
    # 3) 옆 전도: 구동륜(±211, 0) - 앞 캐스터(±138, 193) 선까지 거리
    def line_d(px, py, ax, ay, bx, by):
        return abs((bx - ax) * (ay - py) - (ax - px) * (by - ay)) / math.hypot(bx - ax, by - ay)
    side = line_d(abs(cgX), cgY, A['drive_x'], 0, A['caster_x'], A['front_y'])
    a_side = g * side / cgZ
    # 2b) 보기 피벗(Y60) + 뒤 캐스터 2선 지지로 본 정적 모델 (스프링 무시): 뒤 하중 = sum m g (60 - Y) / 275 - 감속 항
    piv = 60.0
    R2 = sum(m * g * (piv - Y) for _, m, X, Y, Z, mv in all_) / (piv - A['rear_y'])
    a_lift2 = sum(m * g * (piv - Y) for _, m, X, Y, Z, mv in all_) / 1000 / (sum(m * Z for _, m, X, Y, Z, mv in all_) / 1000)
    return dict(R2=R2, a_lift2=a_lift2, M=M, cgX=cgX, cgY=cgY, cgZ=cgZ, front_margin=A['front_y'] - cgY, a_tip=a_tip, R0=R0, R_static=R_static,
                a_lift=a_lift, a_lift_arm=a_lift_arm, side=side, a_side=a_side, robot_m=sum(p[1] for p in pts))


if __name__ == '__main__':
    print('AMR Pro Rev17f: 35 kg (설계값), 무게중심 (0, 0, 220) [가정], 앞 캐스터 접지 Y193, 뒤 Y-215, 구동륜 Y0 X±211')
    print('로봇 질량은 STL 부피 x 밀도 추정 (analysis/mass_props.py). 받침대 없음 = 베이스판이 AMR 상판에 바로.')
    print('아래 첫 표는 균형추 없이 (최악). 뒤 캐스터 들림 감속은 [AMR 시뮬레이션으로 보정한 모델 / 보기 피벗 2선 정적 모델] 두 가지.\n')
    for robot in ('serial', 'fivebar'):
        A = S if robot == 'serial' else F
        zc_max = (117 if robot == 'serial' else 144) + 100
        for (x, y, lab) in ((0, 280, '정면 최대로 뻗음 (범퍼 밖 142 mm)'), (150, 280, '오른쪽 앞 모서리'), (-150, 110, '왼쪽 안쪽')):
            for pay in (0.5, 1.0):
                r = analyse(robot, x, y, zc_max, pay, with_cw=False)
                print(f'[{robot} {lab}, Z 최고, 물건 {pay*1000:.0f} g] 전체 {r["M"]:.1f} kg (로봇 {r["robot_m"]:.1f}) 무게중심 Y {r["cgY"]:.0f} Z {r["cgZ"]:.0f} | '
                      f'앞 캐스터선까지 {r["front_margin"]:.0f} mm -> 앞으로 넘어지는 감속 {r["a_tip"]:.1f} m/s2 | '
                      f'뒤 캐스터 하중 {r["R0"]:.0f} -> {r["R_static"]:.0f} N, 들림 감속 {r["a_lift"]:.2f} (팔 1 m/s2 반력 포함 {r["a_lift_arm"]:.2f}) m/s2, 2선 모델 {r["R2"]:.0f} N / {r["a_lift2"]:.2f} m/s2 | '
                      f'옆 여유 {r["side"]:.0f} mm, 옆 가속 {r["a_side"]:.1f} m/s2')
    print('\n받침대 높이 영향 (직렬 + 균형추, 정면 최대, 물건 1 kg):')
    for ped in (0, 50, 100, 150, 200):
        r = analyse('serial', 0, 280, 217, 1.0, ped=ped, with_cw=True)
        print(f'  받침 {ped:3d} mm: 집는 높이 바닥 {299 + ped}~{399 + ped} mm, 무게중심 Z {r["cgZ"]:.0f}, 앞 전도 감속 {r["a_tip"]:.1f}, 뒤 캐스터 들림 감속 {r["a_lift"]:.2f} m/s2')

    print('\n대책 비교 (직렬, 정면 최대, Z 최고, 물건 1 kg) — 뒤 캐스터 들림 감속 [보정 모델 / 2선 모델]:')
    for lab, kw, pose in (('대책 없음', dict(with_cw=False), (0, 280, 217)),
                          ('이동 자세 (팔 접어 상판 오른쪽 위, Z 최저)', dict(with_cw=False), (180, 10, 117)),
                          ('뒤 균형추 3 kg (CAD 반영, Kobra 베드판)', {}, (0, 280, 217)),
                          ('균형추 3 kg + 이동 자세', {}, (180, 10, 117)),
                          ('균형추 + PSU 2개 추가 (약 5 kg)', dict(cw=2.0), (0, 280, 217))):
        r = analyse('serial', *pose[:2], pose[2], 1.0, **kw)
        print(f'  {lab:28s}: 무게중심 Y {r["cgY"]:.0f}, 뒤 캐스터 {r["R_static"]:.0f} N / {r["R2"]:.0f} N, 들림 감속 {r["a_lift"]:.2f} / {r["a_lift2"]:.2f} m/s2, 앞 전도 {r["a_tip"]:.1f} m/s2')
    r = analyse('fivebar', 0, 280, 244, 1.0)
    print(f'  5절 + 균형추 3 kg (정면 최대): 들림 감속 {r["a_lift"]:.2f} / {r["a_lift2"]:.2f} m/s2, 앞 전도 {r["a_tip"]:.1f}')
    r = analyse('fivebar', 0, 110, 144, 1.0)
    print(f'  5절 + 균형추 3 kg + 이동 자세 (팔 안쪽, Z 최저): 들림 감속 {r["a_lift"]:.2f} / {r["a_lift2"]:.2f} m/s2')
    print('\n참고: AMR 자체(로봇 없이 35 kg) 2선 모델 들림 감속 =', round(g * 60 / AMR['cg'][2], 2), 'm/s2')
