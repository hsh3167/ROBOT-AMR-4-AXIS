"""링크 정적 처짐 추정 (알루 6061 E=69 GPa, G=26 GPa / PETG E=2 GPa 비교). 보 이론 + 관절 기울기 가정.
실행: python analysis/deflection.py"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cad'))
from params import FIVEBAR as F, SERIAL as S
g = 9.81
def I_rect(b, h): return b * h ** 3 / 12
def I_channel(w, h, skin, wall):     # 아래가 열린 ㄷ자: 윗판 w x skin + 옆벽 2 x wall x (h-skin)
    parts = [(w, skin, h - skin / 2), (wall, h - skin, (h - skin) / 2), (wall, h - skin, (h - skin) / 2)]
    A = sum(b * t for b, t, _ in parts); yc = sum(b * t * y for b, t, y in parts) / A
    return sum(b * t ** 3 / 12 + b * t * (y - yc) ** 2 for b, t, y in parts)
def J_rect(b, t):                     # 직사각 비틀림 상수 (b>=t)
    b, t = max(b, t), min(b, t); return b * t ** 3 * (1 / 3 - 0.21 * t / b * (1 - t ** 4 / (12 * b ** 4)))
def J_open(w, h, skin, wall): return J_rect(w, skin) + 2 * J_rect(h - skin, wall)

def cantilever(P, M, L, EI):          # 끝 하중 P(N), 끝 모멘트 M(N mm): 끝 처짐, 끝 기울기
    return P * L ** 3 / (3 * EI) + M * L ** 2 / (2 * EI), P * L ** 2 / (2 * EI) + M * L / EI

def report(E, G, tag):
    print(f'\n[{tag}] E={E/1000:.0f} GPa  (직렬 L1 {S["L1"]:.0f} / L2 {S["L2"]:.0f}, 5절 근위 {F["L1"]:.0f} / 원위 {F["L2"]:.0f})')
    pay = 0.2
    tip = 0.309 + 0.065 + 0.12 + pay                  # 손목모터 + 서보 + 그리퍼 + 페이로드
    # 직렬: 링크2 ㄷ자 32x15 (윗판4, 옆벽6), 링크1 통판 34x16
    L1, L2 = S['L1'], S['L2']; m2 = 0.10 * L2 / 150; elbow = 0.44; m1 = 0.22 * L1 / 150
    EI2 = E * I_channel(32, 15, 4, 6); EI1 = E * I_rect(34, 16)
    d2, _ = cantilever(tip * g, 0, L2, EI2); d2 += m2 * g * L2 ** 3 / (8 * EI2)
    P1 = (elbow + m2 + tip) * g; M1 = (m2 * g * L2 / 2 + tip * g * L2)     # 링크2가 일직선일 때 (최악 굽힘)
    d1, th1 = cantilever(P1, M1, L1, EI1)
    T = (m2 * g * L2 / 2 + tip * g * L2)               # 링크2가 옆으로 90도일 때 링크1 비틀림
    tw_solid = T * L1 / (G * J_rect(34, 16)); tw_open = T * L1 / (G * J_open(34, 16, 4, 6))
    print(f'  직렬 끝 처짐 (일직선): 링크1 {d1:.3f} + 링크1 기울기x L2 {th1*L2:.3f} + 링크2 {d2:.3f} = {d1 + th1*L2 + d2:.3f} mm')
    print(f'  직렬 링크1 비틀림 (링크2 옆 90도) -> 끝 처짐: 통판 {tw_solid*L2:.3f} mm / ㄷ자였다면 {tw_open*L2:.3f} mm')
    # 5절: 끝 하중을 두 원위 링크가 나눠 받음 (보수적으로 원위 L 하나가 전부) -> 원위 10x24 통판, 근위 ㄷ자 26x16
    Ld, Lp = F['L2'], F['L1']
    EId = E * I_rect(24, 10); EIp = E * I_channel(26, 16, 4, 6)
    dd, _ = cantilever(tip * g, 0, Ld, EId); dp, thp = cantilever((tip + 0.06) * g, 0, Lp, EIp)
    print(f'  5절 끝 처짐 (보수적: 원위 L 하나가 끝 하중 전부): 원위 {dd:.3f} + 근위 {dp:.3f} = {dd + dp:.3f} mm'
          f'  (실제로는 두 팔이 나눠 받아 대략 절반)')

report(69000, 26000, '알루 6061')
report(2000, 750, 'PETG 3D프린트 참고')
print('\n관절/컬럼 기울기 (가정): 6001 레이디얼 틈새 5 um, 베어링 간격 20 mm -> 0.25 mrad -> 반경 350~400 mm 에서 약 0.09~0.1 mm/관절')
print('Ø20 무급유 부시 틈새 20~40 um, 부시 간격 54 mm -> 0.4~0.7 mrad -> 컬럼에서 끝단까지 최대 약 420 mm(5절) / 365 mm(직렬) 에서 0.15~0.3 mm (가장 큼)')
