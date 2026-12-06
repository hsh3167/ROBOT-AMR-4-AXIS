"""V3 작업영역 확장 파라미터 검토: 관절 범위, 특이점 여유 (mm, deg). 로봇 좌표 (원점 = 5절 모터 중간 / 직렬 J1)."""
import math, sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/cad')
import kinematics as K

def grid(zones, step=10):
    for (x0, x1, y0, y1) in zones:
        for x in np.arange(x0, x1 + 0.1, step):
            for y in np.arange(y0, y1 + 0.1, step):
                yield x, y

def serial(L1, L2, zones):
    q1s, q2s, bad = [], [], 0
    for x, y in grid(zones):
        try: s = K.serial_ik(x, y, L1, L2)
        except ValueError: bad += 1; continue
        q1 = s['q1'] % 360
        if q1 > 300: q1 -= 360
        q1s.append(q1); q2s.append(s['q2'])
    r = [math.hypot(x, y) for x, y in grid(zones)]
    return dict(q1=(round(min(q1s), 1), round(max(q1s), 1)), q2=(round(min(q2s), 1), round(max(q2s), 1)), unreach=bad,
                rmax_ratio=round(max(r) / (L1 + L2), 3))

def fivebar(d, L1, L2, zones):
    qa, qb, bad, worst = [], [], 0, 9
    for x, y in grid(zones):
        try: s = K.fivebar_ik(x, y, d, L1, L2)
        except ValueError: bad += 1; continue
        a = s['qA'] % 360; b = s['qB'] % 360
        if b > 200: b -= 360
        qa.append(a); qb.append(b)
        # 특이점 여유: 원위 링크 사이 각 (끝단에서), 근위-원위 사이 각
        ang = abs(((s['phiL'] - s['phiR']) + 180) % 360 - 180)
        tA = abs(((s['phiL'] - s['qA']) + 180) % 360 - 180); tB = abs(((s['phiR'] - s['qB']) + 180) % 360 - 180)
        worst = min(worst, math.sin(math.radians(ang)), math.sin(math.radians(tA)), math.sin(math.radians(tB)))
    return dict(qA=(round(min(qa), 1), round(max(qa), 1)), qB=(round(min(qb), 1), round(max(qb), 1)), unreach=bad, min_sin=round(worst, 2))

if __name__ == '__main__':
    M = 200  # 로봇 원점의 AMR 좌표 y (앞으로 이동)
    front = [(-150, 150, 90, 280)]           # AMR y 290..480 (앞 범퍼 338 밖 142 mm)
    sides = [(150, 210, -40, 60), (-210, -150, -40, 60)]  # AMR 상판 옆 (내려놓는 곳)
    print('V2 serial', serial(150, 150, [(-140, 140, 100, 240)]))
    for L1, L2 in [(170, 170), (180, 160), (175, 175), (190, 160)]:
        print('serial', L1, L2, 'front', serial(L1, L2, front), 'all', serial(L1, L2, front + sides))
    print('V2 5bar', fivebar(100, 120, 200, [(-120, 120, 90, 250)]))
    for d, L1, L2 in [(100, 150, 240), (100, 140, 250), (100, 160, 240), (100, 150, 260), (120, 150, 250)]:
        print('5bar', d, L1, L2, fivebar(d, L1, L2, [(-150, 150, 70, 280)]))
