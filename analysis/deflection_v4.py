"""V4 저가형 (PETG 프린트 박스 링크) 정적 끝 처짐 추정 - 직렬 / 5절.
보 이론(구간별 단면, 단위하중법 수치 적분) + 비틀림. 관절 베어링 기울기는 따로 (아래 메모).
실행: python analysis/deflection_v4.py   (처짐 개선 전 단면과 비교 출력)"""
import math, os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cad'))
from params import SERIAL4 as S, FIVEBAR4 as F
g = 9.81
E_PETG, G_PETG = 1800.0, 650.0          # MPa (벽 위주 출력, 길이 방향 레이어)
TIP = 0.309 + 0.04 + 0.065 + 0.12        # 손목모터 + U브래킷 + 서보 + 그리퍼 (kg)


def I_box(w, h, t): return (w * h ** 3 - (w - 2 * t) * (h - 2 * t) ** 3) / 12
def J_box(w, h, t): A = (w - t) * (h - t); return 4 * A * A * t / (2 * ((w - t) + (h - t)))


class Beam:
    """외팔보 (x=0 고정). segs = [(x0, x1, w, h, t)], 단면 밖 구간은 앞 구간 연장"""
    def __init__(self, L, segs, n=2000):
        self.x = np.linspace(0, L, n); self.L = L
        sec = lambda x: next(((w, h, t) for x0, x1, w, h, t in segs if x0 <= x <= x1), segs[-1][2:])
        self.I = np.array([I_box(*sec(v)) for v in self.x]); self.J = np.array([J_box(*sec(v)) for v in self.x])
        self.EI = E_PETG * self.I; self.GJ = G_PETG * self.J

    def tip(self, P, Mt=0.0, q=0.0):
        """끝 하중 P (N), 끝 모멘트 Mt (N·mm), 자중 q (N/mm) -> (끝 처짐 mm, 끝 기울기 rad)"""
        L, x = self.L, self.x
        M = P * (L - x) + Mt + q * (L - x) ** 2 / 2
        return np.trapezoid(M * (L - x) / self.EI, x), np.trapezoid(M / self.EI, x)

    def twist(self, T):
        return np.trapezoid(T / self.GJ, self.x)


# ---------------------------------------------------------------- 직렬
def serial_beams(old):
    L1, L2 = S['L1'], S['L2']
    w1, (a0, a1), t1 = S['l1_w'], S['l1_z'], S['l1_wall']
    w2, (b0, b1), t2 = S['l2_w'], S['l2_z'], S['l2_wall']
    s1 = [(0, L1, w1, a1 - a0, 4.0)]; s2 = [(0, L2, w2, b1 - b0, 3.0)]      # 개선 전: 벽 4 / 3, 깊은 구간 없음
    if not old:
        dz, x0, xe = S['l1_deep']; s1 = [(0, x0, w1, a1 - a0, t1), (x0, L1 - xe, w1, a1 - dz, t1), (L1 - xe, L1, w1, a1 - a0, t1)]
        dz, x0, xe = S['l2_deep']; s2 = [(0, x0, w2, b1 - b0, t2), (x0, L2 - xe, w2, b1 - dz, t2), (L2 - xe, L2, w2, b1 - b0, t2)]
    return Beam(L1, s1), Beam(L2, s2)


def serial(pay, old=False):
    B1, B2 = serial_beams(old)
    L1, L2 = S['L1'], S['L2']
    m1, m2 = (0.17, 0.12) if old else (0.22, 0.16)          # 팔 부분 질량 (STL 부피 x PETG, 허브 제외)
    elbow = 0.309 + 0.072 + 0.055 + 0.04
    Pt = (TIP + pay) * g
    d2, th2 = B2.tip(Pt, q=m2 * g / L2)
    P1 = Pt + m2 * g + elbow * g; M1 = Pt * L2 + m2 * g * L2 / 2
    d1, th1 = B1.tip(P1, M1, q=m1 * g / L1)
    tw = B1.twist(M1) * L2                       # 링크2가 링크1과 직각일 때 링크1 비틀림
    return dict(link1=d1, slope=th1 * L2, link2=d2, straight=d1 + th1 * L2 + d2, twist=tw)


# ---------------------------------------------------------------- 5절
def fivebar_beams(old):
    L1, L2 = F['L1'], F['L2']
    (z0, z1) = F['prox_z']; (d0, d1) = F['distL_z']
    if old:
        return Beam(L1, [(0, L1, 38.0, z1 - z0, 4.0)]), Beam(L2, [(0, L2, F['dist_w'], d1 - d0, 3.0)])
    w, t = F['prox_w'], F['prox_wall']; dz, x0, xe = F['prox_deep']
    P = Beam(L1, [(0, x0, w, z1 - z0, t), (x0, L1 - xe, w, z1 - dz, t), (L1 - xe, L1, w, z1 - z0, t)])
    tl, tr, x0, xe = F['dist_tall']; wd, td = F['dist_w'], F['dist_wall']
    h_tall = min(tl - d0, tr - F['distR_z'][0])            # L/R 중 낮은 쪽 (보수적)
    D = Beam(L2, [(0, x0, wd, d1 - d0, td), (x0, L2 - xe, wd, h_tall, td), (L2 - xe, L2, wd, d1 - d0, td)])
    return P, D


def fivebar(pay, old=False, share=0.6):
    """끝 하중을 두 체인이 나눔. 보수적으로 한 체인이 60% 부담. 팔꿈치 핀(626 2개)은 굽힘을 전달."""
    Pb, Db = fivebar_beams(old)
    L1, L2 = F['L1'], F['L2']
    md = 0.09 if old else 0.14
    W = share * (TIP + pay) * g
    dd, thd = Db.tip(W, q=md * g / L2)
    Pp = W + md * g
    dp, thp = Pb.tip(Pp, q=(0.15 if old else 0.2) * g / L1)
    T = W * L2 + md * g * L2 / 2
    tw = Pb.twist(T) * L2                       # 원위 링크가 근위와 직각일 때 근위 비틀림 (최악)
    return dict(distal=dd, prox=dp + thp * L2 * 0, twist=tw, total=dd + dp + tw)


if __name__ == '__main__':
    print('PETG E=%.0f MPa, G=%.0f MPa. 관절 베어링 틈새에 의한 기울기는 별도 (아래).' % (E_PETG, G_PETG))
    for pay in (0.2, 0.5):
        o, n = serial(pay, True), serial(pay)
        print(f'\n[직렬, 페이로드 {pay*1000:.0f} g]')
        print(f'  개선 전: 링크1 {o["link1"]:.2f} + 링크1 기울기xL2 {o["slope"]:.2f} + 링크2 {o["link2"]:.2f} = {o["straight"]:.2f} mm, 링크1 비틀림 {o["twist"]:.2f} mm')
        print(f'  개선 후: 링크1 {n["link1"]:.2f} + 링크1 기울기xL2 {n["slope"]:.2f} + 링크2 {n["link2"]:.2f} = {n["straight"]:.2f} mm, 링크1 비틀림 {n["twist"]:.2f} mm')
    for pay in (0.2, 0.5):
        o, n = fivebar(pay, True), fivebar(pay)
        print(f'\n[5절, 페이로드 {pay*1000:.0f} g, 한 체인 60% 부담 (보수적)]')
        print(f'  개선 전: 원위 {o["distal"]:.2f} + 근위 {o["prox"]:.2f} + 근위 비틀림 {o["twist"]:.2f} = {o["total"]:.2f} mm')
        print(f'  개선 후: 원위 {n["distal"]:.2f} + 근위 {n["prox"]:.2f} + 근위 비틀림 {n["twist"]:.2f} = {n["total"]:.2f} mm')
    print('\n관절 기울기: 프린트 허브 베어링 압입 틈새 0.02 mm -> 기울기 약 1.3 mrad -> 끝에서 관절당 약 0.5 mm.')
    print('  -> 압입 치수는 시험편으로 맞추고 록타이트 641(또는 순간접착제)로 고정하면 거의 0.')
