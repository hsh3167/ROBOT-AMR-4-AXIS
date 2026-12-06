"""V4 저가형 직렬 (PETG 프린트 박스 링크) 정적 처짐 추정. 보 이론 + 관절 기울기 가정.
실행: python analysis/deflection_v4.py"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cad'))
from params import SERIAL4 as S
g = 9.81
def I_box(w, h, t): return (w * h ** 3 - (w - 2 * t) * (h - 2 * t) ** 3) / 12
def J_box(w, h, t): A = (w - t) * (h - t); return 4 * A * A * t / (2 * ((w - t) + (h - t)))
def cant(P, M, L, EI): return P * L ** 3 / (3 * EI) + M * L ** 2 / (2 * EI), P * L ** 2 / (2 * EI) + M * L / EI

def run(E, G, tag, pay=0.2):
    L1, L2 = S['L1'], S['L2']
    h1 = S['l1_z'][1] - S['l1_z'][0]; h2 = S['l2_z'][1] - S['l2_z'][0]
    EI1 = E * I_box(S['l1_w'], h1, S['l1_wall']); EI2 = E * I_box(S['l2_w'], h2, S['l2_wall'])
    GJ1 = G * J_box(S['l1_w'], h1, S['l1_wall'])
    tip = 0.309 + 0.04 + 0.065 + 0.12 + pay           # 손목모터 + U브래킷 + 서보 + 그리퍼 + 페이로드
    m2, elbow = 0.12, 0.309 + 0.072 + 0.04 + 0.01 + 0.04
    d2, _ = cant(tip * g, 0, L2, EI2); d2 += m2 * g * L2 ** 3 / (8 * EI2)
    P1 = (elbow + m2 + tip) * g; M1 = m2 * g * L2 / 2 + tip * g * L2
    d1, th1 = cant(P1, M1, L1, EI1)
    T = m2 * g * L2 / 2 + tip * g * L2
    tw = T * L1 / GJ1 * L2
    print(f'[{tag}] E={E} MPa, 페이로드 {pay*1000:.0f} g')
    print(f'  링크1 {S["l1_w"]:.0f}x{h1:.0f} 벽{S["l1_wall"]:.0f}, 링크2 {S["l2_w"]:.0f}x{h2:.0f} 벽{S["l2_wall"]:.0f}')
    print(f'  끝 처짐 (팔 일직선): 링크1 {d1:.2f} + 링크1 기울기 x L2 {th1 * L2:.2f} + 링크2 {d2:.2f} = {d1 + th1 * L2 + d2:.2f} mm')
    print(f'  링크1 비틀림 (링크2 옆 90도) -> 끝 처짐 {tw:.2f} mm')
    M_j1 = (elbow * L1 + m2 * (L1 + L2 / 2) + tip * (L1 + L2) + 0.17 * L1 / 2) * g / 1000
    print(f'  J1 숄더볼트 굽힘 모멘트 최대 약 {M_j1:.2f} Nm -> Ø12 강 응력 {M_j1 * 1000 / (math.pi * 12 ** 3 / 32):.0f} MPa (여유 큼)')
    print(f'  6001 간격 15 mm -> 베어링 반력 약 {M_j1 * 1000 / 15:.0f} N (6001 정격 정하중 2.4 kN)')

run(1800, 650, 'PETG 프린트 (벽 위주, 내부 채움 없음 가정)')
run(1800, 650, 'PETG, 페이로드 500 g', 0.5)
print('\n관절 기울기: 프린트 허브의 베어링 압입 틈새가 0.02 mm면 기울기 1.3 mrad -> 끝 350 mm에서 약 0.5 mm/관절.')
print('-> 베어링 구멍은 시험편으로 압입 치수를 맞추고, 필요하면 록타이트 641 같은 고정제나 순간접착제로 고정.')
print('Z 휠 4개: 편심너트 예압이 약하면 캐리지가 기울어 끝에서 0.5~1 mm 처질 수 있음. 휠 간격 66 mm.')
print('PETG는 오래 하중을 받으면 크리프가 있어, 정지 중에는 팔을 접어 두는 것을 권장.')


# ---------------------------------------------------------------- 5절 V4
from params import FIVEBAR4 as F

def run_fivebar(E, G, tag, pay=0.2):
    """5절: 끝 하중을 두 체인이 나눠 받음 (대칭 자세, 각 체인 = 근위 외팔보 + 원위 외팔보, 팔꿈치 핀은 626 2개로 굽힘 전달).
    보수적으로 한 체인이 60% 를 받는다고 가정."""
    L1, L2 = F['L1'], F['L2']
    hp = F['prox_z'][1] - F['prox_z'][0]; hd = F['distL_z'][1] - F['distL_z'][0]
    EIp = E * I_box(F['prox_w'], hp, F['prox_wall']); EId = E * I_box(F['dist_w'], hd, F['dist_wall'])
    GJp = G * J_box(F['prox_w'], hp, F['prox_wall'])
    tip = 0.309 + 0.04 + 0.065 + 0.12 + pay
    md = 0.09                                          # 원위 링크 1개 (PETG 박스 230 mm)
    share = 0.6
    W = share * tip * 9.81
    dd, thd = cant(W, 0, L2, EId); dd += md * 9.81 * L2 ** 3 / (8 * EId)
    Pp = W + md * 9.81; Mp = 0.0                        # 팔꿈치 핀은 수직 하중만 전달한다고 보면 근위는 끝하중만
    dp, thp = cant(Pp, Mp, L1, EIp)
    # 원위 링크가 근위 링크 끝에서 굽힘을 받으면 근위 링크는 비틀림 (원위가 근위와 직각일 때 최악)
    T = W * L2 + md * 9.81 * L2 / 2
    tw = T * L1 / GJp * L2
    print(f'[5절 {tag}] E={E} MPa, 페이로드 {pay*1000:.0f} g, 한 체인 {share*100:.0f}% 부담')
    print(f'  근위 {F["prox_w"]:.0f}x{hp:.0f} 벽{F["prox_wall"]:.0f}, 원위 {F["dist_w"]:.0f}x{hd:.0f} 벽{F["dist_wall"]:.0f}')
    print(f'  끝 처짐: 원위 {dd:.2f} + 근위 {dp:.2f} + 근위 비틀림 x L2 {tw:.2f} = {dd + dp + tw:.2f} mm (보수적: 실제는 두 체인이 서로 받쳐 더 작음)')
    Mb = (2 * W / share * 0.5 * 0.5 * (L1 + L2) + md * 9.81 * L1 + 0.15 * 9.81 * L1 / 2) / 1000
    print(f'  관절 숄더볼트 굽힘 모멘트 약 {Mb:.2f} Nm -> {Mb * 1000 / (math.pi * 12 ** 3 / 32):.0f} MPa')

if __name__ == '__main__':
    run_fivebar(1800, 650, 'PETG', 0.2)
    run_fivebar(1800, 650, 'PETG', 0.5)
