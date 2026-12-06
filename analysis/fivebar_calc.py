"""5절 링크 병렬 SCARA 초기 계산 (V0, 가정값 기반 - 실측 전).
대칭 5절: 모터 A(-d/2,0), B(+d/2,0), 근위링크 L1, 원위링크 L2, 팔꿈치 바깥쪽(+-) 작업모드.
가정값은 ASSUME 딕셔너리에만 둔다. 실측 후 교체할 것.
"""
import numpy as np

ASSUME = dict(
    m_end=0.31 + 0.10 + 0.20,   # kg: 손목모터(Z모터 309 g 판매표기 가정) + 그리퍼 0.1 + 페이로드 0.2
    m_L1=0.06, m_L2=0.05,        # kg: 링크 질량 (3D프린트/알루 판 가정)
    J_rotor=5.4e-6,              # kg m^2: NEMA17 40mm급 로터 관성 일반값 가정 (미확인)
    T_avail=0.20,                # Nm: 브리프의 예시 운전토크 (실측값 아님)
    microstep_deg=1.8 / 16,
)

def ik(p, d, L1, L2):
    """각 모터 각도. 팔꿈치 바깥쪽. 도달 불가 시 None"""
    q = []
    for bx, sgn in ((-d / 2, +1), (d / 2, -1)):
        v = p - np.array([bx, 0.0]); r = np.hypot(*v)
        c = (r**2 + L1**2 - L2**2) / (2 * L1 * r)
        if r < 1e-9 or abs(c) > 1: return None
        q.append(np.arctan2(v[1], v[0]) + sgn * np.arccos(c))
    return np.array(q)

def jac(p, q, d, L1, L2):
    """p_dot = J q_dot. 제약 (p - E_i)·(p - E_i)=L2^2 미분"""
    rows, cols = [], []
    for i, bx in enumerate((-d / 2, d / 2)):
        E = np.array([bx + L1 * np.cos(q[i]), L1 * np.sin(q[i])])
        dE = np.array([-L1 * np.sin(q[i]), L1 * np.cos(q[i])])
        u = p - E
        rows.append(u); cols.append(u @ dE)
    A = np.array(rows); Bm = np.diag(cols)
    if abs(np.linalg.det(A)) < 1e-12: return None
    return np.linalg.solve(A, Bm)

def analyze(d, L1, L2, a=ASSUME, grid=4e-3):
    dq = np.deg2rad(a['microstep_deg'])
    I_prox = a['J_rotor'] + a['m_L1'] * L1**2 / 3 + a['m_L2'] / 2 * L1**2
    m_tip = a['m_end'] + a['m_L2']  # 원위링크 절반씩 양쪽 -> 끝단 합
    good = []
    for x in np.arange(-0.4, 0.4, grid):
        for y in np.arange(0.02, 0.5, grid):
            p = np.array([x, y]); q = ik(p, d, L1, L2)
            if q is None: continue
            J = jac(p, q, d, L1, L2)
            if J is None: continue
            s = np.linalg.svd(J, compute_uv=False)
            if s[-1] < 1e-6 or s[0] / s[-1] > 3.0: continue   # 조건수 3 이하만 사용
            Jinv = np.linalg.inv(J)
            # 단위 가속도(1 m/s^2) 최악 방향에서 필요한 관절토크
            worst = 0
            for th in np.linspace(0, np.pi, 36):
                acc = np.array([np.cos(th), np.sin(th)])
                tau = J.T @ (m_tip * acc) + I_prox * (Jinv @ acc)
                worst = max(worst, np.abs(tau).max())
            good.append((x, y, s[0] * dq * 1e3, worst))
    g = np.array(good)
    if len(g) == 0: return None
    return dict(area_cm2=len(g) * (grid * 100)**2, res_mm_worst=g[:, 2].max(),
                tau_per_mps2=g[:, 3].max(), a_max=a['T_avail'] / 2 / g[:, 3].max(),
                ymin=g[:, 1].min() * 1e3, ymax=g[:, 1].max() * 1e3,
                xspan=(g[:, 0].max() - g[:, 0].min()) * 1e3)

def serial_scara(L1, L2, a=ASSUME):
    """비교: 직렬 SCARA J1 (팔 완전히 폈을 때) 단위가속도당 토크. J2 모터 309g가 팔꿈치에 있음"""
    m_motor2 = 0.309
    I = a['J_rotor'] + a['m_L1'] * L1**2 / 3 + m_motor2 * L1**2 + a['m_L2'] * (L1 + L2 / 2)**2 + a['m_end'] * (L1 + L2)**2
    R = L1 + L2
    return I / R, a['T_avail'] / 2 / (I / R)

if __name__ == '__main__':
    print('가정값:', ASSUME)
    print(f"{'d':>4}{'L1':>5}{'L2':>5} | {'면적cm2':>8}{'y범위mm':>12}{'x폭':>6} | {'분해능mm':>8} | {'Nm/(m/s2)':>9}{'a_max m/s2(마진2)':>18}")
    for d in (0.0, 0.06, 0.10):
        for L1 in (0.12, 0.15):
            for L2 in (0.18, 0.20, 0.25):
                r = analyze(d, L1, L2)
                if r is None: continue
                print(f"{d*1e3:4.0f}{L1*1e3:5.0f}{L2*1e3:5.0f} | {r['area_cm2']:8.0f}{r['ymin']:6.0f}-{r['ymax']:<5.0f}{r['xspan']:6.0f} | {r['res_mm_worst']:8.2f} | {r['tau_per_mps2']:9.3f}{r['a_max']:18.2f}")
    for L1, L2 in ((0.15, 0.15),):
        t, amax = serial_scara(L1, L2)
        print(f"직렬 SCARA L1=L2=150 (최대 반경 300) J1: {t:.3f} Nm/(m/s2), a_max {amax:.2f} m/s2 (마진2)")

def rect_eval(d, L1, L2, W=0.24, H=0.16, a=ASSUME, step=5e-3):
    """W x H 직사각 작업영역(중심 x=0)을 y0를 바꿔가며 배치. 모든 점이 조건수<=3이면 통과.
    통과한 배치 중 최악 토크가 가장 작은 것을 반환."""
    dq = np.deg2rad(a['microstep_deg'])
    I_prox = a['J_rotor'] + a['m_L1'] * L1**2 / 3 + a['m_L2'] / 2 * L1**2
    m_tip = a['m_end'] + a['m_L2']
    best = None
    for y0 in np.arange(0.06, 0.45, 0.01):
        worst_t = worst_r = worst_c = 0; ok = True
        for x in np.linspace(-W / 2, W / 2, 9):
            for y in np.linspace(y0, y0 + H, 7):
                p = np.array([x, y]); q = ik(p, d, L1, L2)
                J = None if q is None else jac(p, q, d, L1, L2)
                if J is None: ok = False; break
                s = np.linalg.svd(J, compute_uv=False)
                if s[-1] < 1e-6 or s[0] / s[-1] > 3: ok = False; break
                Jinv = np.linalg.inv(J)
                for th in np.linspace(0, np.pi, 24):
                    acc = np.array([np.cos(th), np.sin(th)])
                    worst_t = max(worst_t, np.abs(J.T @ (m_tip * acc) + I_prox * (Jinv @ acc)).max())
                worst_r = max(worst_r, s[0] * dq * 1e3); worst_c = max(worst_c, s[0] / s[-1])
            if not ok: break
        if ok and (best is None or worst_t < best[1]):
            best = (y0, worst_t, worst_r, worst_c)
    return best

if __name__ == '__main__':
    print('\n작업영역 240 x 160 mm 직사각형 기준 (y는 모터축 중심에서 거리)')
    print(f"{'d':>4}{'L1':>5}{'L2':>5} | {'y범위mm':>10} | {'분해능mm':>8}{'조건수':>7} | {'Nm/(m/s2)':>9}{'a_max(마진2)':>13}")
    for d in (0.0, 0.06, 0.10):
        for L1 in (0.12, 0.15):
            for L2 in (0.18, 0.20, 0.25):
                b = rect_eval(d, L1, L2)
                if b is None:
                    print(f"{d*1e3:4.0f}{L1*1e3:5.0f}{L2*1e3:5.0f} | 불가"); continue
                y0, t, r, c = b
                print(f"{d*1e3:4.0f}{L1*1e3:5.0f}{L2*1e3:5.0f} | {y0*1e3:4.0f}-{(y0+0.16)*1e3:<5.0f} | {r:8.2f}{c:7.2f} | {t:9.3f}{ASSUME['T_avail']/2/t:13.2f}")
