"""공통 부품 라이브러리 (build123d, 단위 mm).
- 회사재고 부품은 C:\\AI_Work\\part cad 의 STEP(cad/vendor)을 그대로 불러온다.
- Kobra 부품과 구매품은 공개 자료 치수로 만든 단순화 모델이다. 실측 전 값은 TBD 표시.
각 함수는 '원점 규약'을 docstring에 적는다.
"""
import os, math
from functools import lru_cache
from build123d import *

HERE = os.path.dirname(os.path.abspath(__file__))
VENDOR = os.path.join(HERE, 'vendor')

# 부품 출처 태그 (시뮬레이션 색과 BOM 분류에 사용)
STOCK, KOBRA, BUY, MAKE = '회사재고', 'Kobra', '구매', '제작'


def cyl(r, h, x=0, y=0, z=0):
    """바닥면이 z 인 원기둥"""
    return Pos(x, y, z) * Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))


def box(x0, x1, y0, y1, z0, z1):
    return Pos(x0, y0, z0) * Box(x1 - x0, y1 - y0, z1 - z0, align=(Align.MIN, Align.MIN, Align.MIN))


def sbox(x0, x1, y0, y1, z0, z1, r=3, r_top=None):
    """V5.4 프린트형 블록: 세로 모서리 R r + 윗면 모서리 R r_top (기본 r/2). 바닥 모서리는 그대로 (베드 면)"""
    b = rbox(x0, x1, y0, y1, z0, z1, r)
    rt = r / 2 if r_top is None else r_top
    if rt > 0:
        try:
            b = fillet(b.edges().group_by(Axis.Z)[-1], rt)
        except Exception:
            pass
    return b


def pface(pts, radii=0):
    """2D 다각형 (x, y) + 꼭짓점별 R (프린트 부품 단면: 안쪽 모서리 R = 응력 집중 완화, 바깥 R = 금속판 같은 날 모서리 제거)"""
    f = make_face(Polyline(*pts, close=True))
    rr = list(radii) if isinstance(radii, (list, tuple)) else [radii] * len(pts)
    for r in sorted(set(x for x in rr if x > 0)):
        tg = [Vector(pts[i][0], pts[i][1], 0) for i, x in enumerate(rr) if x == r]
        vs = [v for v in f.vertices() if any((Vector(v.X, v.Y, v.Z) - q).length < 1e-6 for q in tg)]
        if vs:
            f = fillet(vs, r)
    return f


def xz_prism(pts, radii, y0, y1):
    """XZ 단면 (점 = (x, z)) 을 y0..y1 로 밀어낸 형상"""
    return Pos(0, y1, 0) * extrude(Plane.XZ * pface(pts, radii), y1 - y0)


def yz_prism(pts, radii, x0, x1):
    """YZ 단면 (점 = (y, z)) 을 x0..x1 로 밀어낸 형상"""
    return Pos(x0, 0, 0) * extrude(Plane.YZ * pface(pts, radii), x1 - x0)


def xy_prism(pts, radii, z0, z1):
    """XY 단면 (점 = (x, y)) 을 z0..z1 로 밀어낸 형상"""
    return Pos(0, 0, z0) * extrude(pface(pts, radii), z1 - z0)


def gusset_x(x0, x1, y0, y1, z0, h, toward=1):
    """삼각 리브 (x 방향 폭 x0..x1): 벽 면 y=y0 에서 높이 h, y1 에서 0. 바닥 z0. toward 는 사용 안 함 (y0/y1 순서로 방향)"""
    return yz_prism([(y0, z0), (y1, z0), (y0, z0 + h)], 0, x0, x1)


def gusset_y(y0, y1, x0, x1, z0, h):
    """삼각 리브 (y 방향 폭 y0..y1): 벽 면 x=x0 에서 높이 h, x1 에서 0"""
    return xz_prism([(x0, z0), (x1, z0), (x0, z0 + h)], 0, y0, y1)


def holes(shape, pts, d, z0, z1):
    for x, y in pts:
        shape = shape - cyl(d / 2, z1 - z0 + 2, x, y, z0 - 1)
    return shape


def rbox(x0, x1, y0, y1, z0, z1, r=3):
    """모서리를 둥글린 판 (z 방향 모서리 필렛)"""
    b = box(x0, x1, y0, y1, z0, z1)
    try:
        return fillet(b.edges().filter_by(Axis.Z), r)
    except Exception:
        return b


# ---------------------------------------------------------------- 회사재고 STEP
@lru_cache(None)
def _step(name):
    return import_step(os.path.join(VENDOR, name))


def bghk6001():
    """MISUMI BGHK6001DD-30 (회사재고 STEP, 6001 베어링 포함).
    원본 좌표: 장착면(발) y=0, 베어링 축 = z 축, 축 위치 (0,30), 두께 z -15..0, 볼트 Ø5.5 x2 (x=±24).
    반환 원점 규약: 베어링 축이 z, 장착면은 y = -30 (축 뒤 30 mm), 홀더 두께 z -15..0.
    """
    return Pos(0, -30, 0) * _step('BGHK6001DD-30.stp')


def stopper_c_uslh10():
    """MISUMI C-USLH10 우레탄 스토퍼 (회사재고 STEP).
    STEP 단면 실측: 축 = x. x 0..7 = M5 수나사(Ø5), x -2..0 = 렌치 평면, x -17..-2 = 우레탄 머리 Ø10.
    반환 원점 규약: 장착면 z=0, 나사 Ø5 가 -z 로 7 mm (M5 탭 구멍), 머리 끝 z=+17.
    (V1 까지는 위아래가 뒤집혀 있었음 -> 수정)"""
    return Rot(0, 90, 0) * _step('C-USLH10.stp')


# ---------------------------------------------------------------- 모터
def nema(size=42.0, L=34.0, shaft_L=22.0, shaft_d=5.0, pilot_d=22.0, hole_pitch=31.0):
    """스테핑 모터. 원점 = 장착면 중심, 몸체는 -z, 축은 +z.
    D컷 축, 장착 M3 탭 4개, 뒤쪽 커넥터 블록 포함."""
    w = size
    body = Box(w, w, L, align=(Align.CENTER, Align.CENTER, Align.MAX))
    body = chamfer(body.edges().filter_by(Axis.Z), 4.5 if size > 40 else 3.5)
    # 가운데 철심 띠 (외관)
    body -= Pos(0, 0, -L * 0.25) * Box(w + 1, w + 1, 1.0) - Box(w - 1.2, w - 1.2, 2)
    for sx in (-1, 1):
        for sy in (-1, 1):
            body -= cyl(1.25, 4.5, sx * hole_pitch / 2, sy * hole_pitch / 2, -4.5)
    body += cyl(pilot_d / 2, 2)
    sh = cyl(shaft_d / 2, shaft_L, z=2) - box(shaft_d / 2 - 0.5, 5, -5, 5, 2 + shaft_L - 15, 2 + shaft_L + 1)
    body += sh
    body += box(-8, 8, w / 2 - 0.5, w / 2 + 5, -L + 2, -L + 10)          # 커넥터
    return body


def nema17_kobra():
    """Kobra 2 Max Z/X 모터 (42-34급, Ø5 축) - 몸체 길이 34 (분해 자료). 공식 교체품은 40 (TBD 실측)"""
    return nema(42.0, 34.0)


# ---------------------------------------------------------------- Kobra 바닥 발 (V5.4)
KFOOT = dict(d_top=19.4, d_bot=17.0, h=19.6, screw=4, stud_L=10.0)
# 사용자 실측 2026-12-10 (사진): 검은 테이퍼 원통, 높이 19.6, 윗면(스터드 쪽) Ø19.4 -> 바닥 Ø17, 윗면 가운데 M4 수나사 스터드 (발과 한 몸).
# 스터드 길이는 사진 비율로 약 10 (실측 아님). 바닥판 모서리 구멍 Ø4.5 에 스터드를 넣고 위에서 M4 너트.


def kobra_foot(stud=True):
    """Kobra 2 Max 바닥 발 (실측 2026-12-10). 원점 = 윗면 중심 (바닥판 아랫면에 닿는 면), 몸통은 -z, 스터드는 +z.
    stud=False 면 몸통만 (스터드는 따로 그릴 때)"""
    k = KFOOT
    body = Pos(0, 0, -k['h']) * Cone(k['d_bot'] / 2, k['d_top'] / 2, k['h'], align=(Align.CENTER, Align.CENTER, Align.MIN))
    try:
        body = fillet(body.edges().group_by(Axis.Z)[0], 1.0)            # 바닥 모서리 R1 (사진: 둥근 바닥 테두리)
    except Exception:
        pass
    if stud:
        s = cyl(k['screw'] / 2 * 0.97, k['stud_L'])
        try:
            s = chamfer(s.edges().group_by(Axis.Z)[-1], 0.4)
        except Exception:
            pass
        body += s
    return body


# ---------------------------------------------------------------- 서보 그리퍼
SERVO = dict(L=40.0, W=20.0, H=40.0, ear_L=56.0, ear_t=2.7, ear_z=9.6, out_x=10.0, ear_hx=4.5, ear_slot=5.0, spline=4.5)
# 실측 STEP (사용자 PC, SPT5435LV 35kg 25T, 2026-12-09): 몸체 40x20, 높이 40 (최대 40.5), 귀 56 x 2.7t,
# 귀는 출력면 쪽 (출력면에서 9.6..12.3), 귀 구멍 Ø5 U슬롯 피치 49 (몸체 끝에서 4.5) x y±5, 스플라인 Ø6 25T 케이스 위 4.5.
# (V5.1 까지는 표준 크기 가정: 40.5x20x38, 귀 54.5, 귀가 출력 반대쪽 28 에 있다고 잘못 모델링)


def servo_35kg():
    """35 kg·cm 디지털 서보 (회사재고, 실측 STEP 치수). 원점 = 출력축 중심의 케이스 윗면(출력면),
    출력축 방향 -z (아래), 몸체는 +z 쪽. 몸체 x 범위는 출력축 기준 -10..30"""
    s = SERVO
    x0 = -s['out_x']
    body = box(x0, x0 + s['L'], -s['W'] / 2, s['W'] / 2, 0, s['H'])
    e = (s['ear_L'] - s['L']) / 2
    ear = box(x0 - e, x0 + s['L'] + e, -s['W'] / 2, s['W'] / 2, s['ear_z'], s['ear_z'] + s['ear_t'])
    for ex, sg in ((x0 - s['ear_hx'], -1), (x0 + s['L'] + s['ear_hx'], 1)):
        for ey in (-5, 5):                                                   # U슬롯 (끝으로 열림)
            ear -= cyl(s['ear_slot'] / 2, 5, ex, ey, s['ear_z'] - 1)
            ear -= box(min(ex, ex + sg * 9), max(ex, ex + sg * 9), ey - s['ear_slot'] / 2, ey + s['ear_slot'] / 2, s['ear_z'] - 1, s['ear_z'] + 4)
    body += ear
    sp = s['spline']
    body = body + cyl(6, 1.5, 0, 0, -1.5) + cyl(2.95, sp - 1.5, 0, 0, -sp) - cyl(1.25, 12, 0, 0, -sp - 0.5)   # 보스 + 스플라인 Ø6 (가운데 M3 암나사)
    return body


def gripper(stroke_half=0.0):
    """랙앤피니언 평행 그리퍼 (3D프린트 + 35kg 서보).
    원점 = 손목 모터 축 끝. 반환: dict(부품명 -> (shape, tag, 구분))
    jaw 'L'/'R' 는 닫힌 상태 기준 (시뮬레이션이 ±x 로 벌림)."""
    s = SERVO
    p = {}
    hub = cyl(11, 16, z=-16) - cyl(2.5, 20, z=-18) - box(-1, 1, -12, 12, -17, 1)   # 클램프 허브 (D축 Ø5)
    plate = rbox(-16, 36, -16, 16, -22, -16, 3)                                       # 서보 브래킷 윗판
    p['손목 허브 + 서보 브래킷 (3D프린트 PETG)'] = (hub + plate, MAKE)
    # 서보: 출력축이 아래, 손목 축과 동축이 되도록 x 오프셋 0
    zt = -22 - s['ear_z'] - s['ear_t']          # 귀가 브래킷 아래 기둥에 걸리도록
    sv = Pos(0, 0, -22 - s['H'] - 2) * servo_35kg()
    p['35kg 디지털 서보 (회사재고)'] = (sv, STOCK)
    posts = Part()
    for ex in (-s['out_x'] - 4.5, -s['out_x'] + s['L'] + 4.5):      # 서보 몸체와 0.5 mm 틈
        posts += box(ex - 4, ex + 4, -12, 12, -22 - s['H'] - 2 + s['ear_z'] + s['ear_t'], -22)
    p['서보 지지 기둥 (3D프린트)'] = (posts, MAKE)
    zp = -22 - s['H'] - 2 - 6                    # 서보 출력 아래
    p['피니언 기어 Ø24 (3D프린트)'] = (cyl(12, 7, z=zp - 7) - cyl(2.9, 10, z=zp - 8), MAKE)
    guide = box(-34, 34, -16, 16, zp - 22, zp - 8) - box(-35, 35, -13.5, 13.5, zp - 21, zp - 9) - cyl(12.5, 20, z=zp - 12)
    guide -= box(-33, 33, -9.5, 9.5, zp - 23, zp - 20)     # 바닥 슬롯: 집게 손가락이 지나가는 길
    p['랙 가이드 블록 (3D프린트)'] = (guide, MAKE)
    racks = {'L': box(-30, 2, 6, 13, zp - 20, zp - 10), 'R': box(-2, 30, -13, -6, zp - 20, zp - 10)}
    fingers = {'L': box(-12, -4, -9, 9, zp - 74, zp - 10), 'R': box(4, 12, -9, 9, zp - 74, zp - 10)}
    pads = {'L': box(-4, -2.5, -8, 8, zp - 72, zp - 40), 'R': box(2.5, 4, -8, 8, zp - 72, zp - 40)}
    for side in ('L', 'R'):
        p[f'그리퍼 집게 {side} (랙 일체, 3D프린트)'] = (racks[side] + fingers[side], MAKE)
        p[f'집게 패드 {side} (TPU)'] = (pads[side], MAKE)
    return p, zp - 74


# ---------------------------------------------------------------- 센서, 전장
def limit_switch():
    """Kobra 리밋 스위치 (마이크로스위치 + 레버). 원점 = 바닥면 중심, 레버 +x"""
    b = box(-10, 10, -3, 3, 0, 10) + box(-2, 12, -2, 2, 10, 11.5)
    return b


def limit_switch_k2():
    """Kobra 2 Max 리밋 스위치 모듈 (사용자 사진 실측, XH 2.5 피치로 축척 9.6 px/mm, ±0.5 mm).
    PCB 19.3 x 16.7 x 1.6 + 마이크로스위치 13.5 x 6.8 x 5.8 (PCB 한쪽 가장자리, PCB 면에 눕힘) + 레버 + XH 3p 옆 꽂이 (V G S).
    구멍 Ø3.1 x2 (간격 6.8). 원점 = PCB 뒷면, 레버 끝이 +x 12 (관절 쪽), 레버는 +y 가장자리, 눌리는 방향 -y (PCB 면 안에서).
    장착: PCB 뒷면을 받침면에 대고 M2.5 x2 (위에서, 받침에 탭 또는 인서트)"""
    pcb = box(-7.5, 11.8, -24.7, -8.0, 0, 1.6)
    for hy in LS_HOLES_Y:
        pcb -= cyl(1.55, 4, LS_HOLE_X, hy, -1)
    sw = box(-2.8, 10.7, -8.6, -1.8, 1.6, 7.4)
    lev = extrude(Polygon((-1.5, -1.8), (11.6, 1.0), (12.0, 1.8), (-1.5, -1.2), align=None), 4.0)
    lev = Pos(0, 0, 2.5) * lev
    xh = box(6.0, 14.4, -23.1, -13.6, 1.6, 7.6) - box(8.0, 14.5, -22.3, -14.4, 2.4, 6.8)
    return pcb + sw + lev + xh


LS_HOLE_X = -0.2
LS_HOLES_Y = (-15.3, -22.1)


def filament_sensor():
    """Kobra 필라멘트 센서 (치수 가정 35x25x20). 원점 = 바닥 중심"""
    return box(-17.5, 17.5, -12.5, 12.5, 0, 20) - Pos(0, 0, 12) * Rot(90, 0, 0) * Cylinder(1.5, 40)


def adapter_board():
    """Kobra 프린트헤드 어댑터 보드 (치수 가정 45x32). 원점 = PCB 바닥 중심"""
    b = box(-22.5, 22.5, -16, 16, 0, 1.6)
    b += box(-20, -4, -14, -6, 1.6, 7) + box(2, 14, -14, -8, 1.6, 6) + box(2, 10, 6, 14, 1.6, 6) + box(-20, -10, 6, 14, 1.6, 6)
    return b


BUCK_HOLES = [(-23.5, 10.0), (23.5, -10.5), (-23.5, -10.0), (23.5, 10.5)]   # XL4015 모듈 구멍 Ø3 (가정, 실물 확인)


def buck_module():
    """24V -> 6.8V 강압 모듈 (XL4015 5A급 가정 54x26x14). 원점 = 바닥 중심"""
    b = box(-27, 27, -13, 13, 0, 1.6) + cyl(5, 10, -14, 0, 1.6) + box(2, 14, -6, 6, 1.6, 8) + box(18, 26, -7, 7, 1.6, 12)
    for hx, hy in BUCK_HOLES:
        b -= cyl(1.6, 4, hx, hy, -1)
    return b


# V5 사진 실측 (사용자 사진 2026-12-09): eMMC 칩 11.5 x 13 mm, U.FL 3 mm, Wi-Fi 모듈로 축척 0.049 mm/px 확인
# -> 캘리퍼 구멍 피치(118.27/117.73 x 75.15)로 보정: PCB 약 129.2 x 91.6 mm. 구멍 피치는 실측, 외형은 사진 비율.
# 커넥터 배치는 아래 옛 사진 px 좌표를 그대로 쓰고 축척만 새 외형에 맞춤.
# Trigorilla Spe A V1.0.0: 공개 3D 모델 없음. 1coderookie 'mainboard_K2Pro_labeled' 사진(1142x643 px)에서
# 커넥터 핀 피치로 축척을 잡음 (XH 2.5 mm, PHB 2.0 mm -> 0.145 mm/px). PCB 약 136 x 96 mm (사진 추정, 실측 권장).
MB_SCALE = 129.2 / 940.0                   # V5: 캘리퍼 구멍 피치로 축척 보정한 외형 129.2 mm (옛 0.145)
MB_PX = (35.0, 975.0, 0.0, 662.0)          # PCB 가장자리 (사진 px): x0, x1, y0(위), y1(아래)
MB_W = (MB_PX[1] - MB_PX[0]) * MB_SCALE
MB_H = (MB_PX[3] - MB_PX[2]) * MB_SCALE
MB_HOLES_MM = [(4.3, 3.1), (4.3, 78.25), (122.03, 78.25), (122.57, 3.1)]   # V5 캘리퍼 실측 (사용자 2026-12-09): 피치 위 118.27 / 아래 117.73, 세로 75.15. 가장자리 여유는 사진 ±0.5
MB_HOLES_PX = [(MB_PX[0] + hx / MB_SCALE, MB_PX[2] + hy / MB_SCALE) for hx, hy in MB_HOLES_MM]


def _mb(px, py):
    return (px - MB_PX[0]) * MB_SCALE - MB_W / 2, MB_H / 2 - (py - MB_PX[2]) * MB_SCALE


def _mbox(x0, x1, y0, y1, h, z0=1.6):
    a = _mb(x0, y1); b = _mb(x1, y0)
    return box(a[0], b[0], a[1], b[1], z0, z0 + h)


def trigorilla_board():
    """Trigorilla Spe A V1.0.0 (Kobra 2 Max 보드 A). 원점 = PCB 뒷면 중심, 부품면 +z, +x = USB 쪽, +y = 전원 단자 쪽.
    반환: pcb, 부품(합친 형상), 구멍 좌표 [(x, y)], 커넥터 목록 [(이름, x, y)]"""
    W, H = MB_W, MB_H
    pcb = box(-W / 2, W / 2, -H / 2, H / 2, 0, 1.6)
    holes_ = [_mb(*p) for p in MB_HOLES_PX]
    for hx, hy in holes_:
        pcb -= cyl(1.6, 4, hx, hy, -1)
    c = Part(); con = []
    def add(name, x0, x1, y0, y1, h, pin_pitch=None):
        nonlocal c
        b = _mbox(x0, x1, y0, y1, h)
        if pin_pitch:                                   # 커넥터 입구 홈 (모양 구분용)
            a_ = _mb(x0, y1); b_ = _mb(x1, y0)
            b -= box(a_[0] + 0.8, b_[0] - 0.8, a_[1] + 0.8, b_[1] - 0.8, 1.6 + h - 3, 1.6 + h + 1)
        c += b; con.append((name, *_mb((x0 + x1) / 2, (y0 + y1) / 2)))
    # 위쪽 가장자리
    add('LIGHT 2p XH', 183, 237, 22, 48, 7, 2.5)
    add('ACC-SENSOR 7p PH', 244, 357, 22, 62, 6, 2.0)
    add('Z-OFFSET 2p PH', 360, 407, 22, 62, 6, 2.0)
    add('T1 (베드 서미스터) 2p', 410, 457, 22, 62, 6, 2.0)
    add('MB-FAN 2p XH', 468, 517, 22, 62, 7, 2.5)
    tb = _mbox(578, 737, 12, 100, 12)                   # 5.08 나사단자 4p: HOTBED -/+ , POWER -/+
    for k in range(4):
        x_, y_ = _mb(598 + k * 39.5, 40)
        tb -= cyl(1.6, 5, x_, y_, 1.6 + 12 - 4)
    c += tb; con.append(('POWER IN 24V (오른쪽 2핀) / HOTBED (왼쪽 2핀, 미사용)', *_mb(657, 56)))
    # 왼쪽 가장자리 (리본)
    add('E-CON 24p PHB 2.0 (프린트헤드 리본)', 38, 118, 148, 338, 9, 2.0)
    add('X-CON 14p PHB 2.0 (X 리본)', 38, 118, 343, 462, 9, 2.0)
    # 아래쪽 가장자리
    add('Y-CON 7p XH', 112, 262, 568, 645, 7, 2.5)
    add('ZL 4p XH', 262, 350, 568, 645, 7, 2.5)
    add('ZR 4p XH (미사용)', 350, 440, 568, 645, 7, 2.5)
    add('SCREEN FPC (미사용)', 500, 650, 575, 602, 2.5)
    # 오른쪽 가장자리: USB-A x3 (PCB 밖으로 약 2 mm 돌출)
    for y0_, y1_, nm in ((205, 255, 'U-FRIMWARE'), (290, 340, 'U-EXT2'), (385, 432, 'U-EXT1')):
        a_ = _mb(810, y1_); b_ = _mb(990, y0_)
        u = box(a_[0], b_[0], a_[1], b_[1], 1.6, 8.6)
        u -= box(b_[0] - 10, b_[0] + 1, a_[1] + 1.2, b_[1] - 1.2, 3.0, 7.4)
        c += u; con.append(('USB-A ' + nm, *_mb(900, (y0_ + y1_) / 2)))
    # 방열판: TMC2209 x4 + SoC (핀 홈)
    for (x0, x1, y0, y1, h) in ((143, 262, 183, 277, 9), (143, 262, 328, 423, 9), (143, 262, 458, 548, 9),
                                (303, 410, 458, 548, 9), (622, 722, 383, 462, 6)):
        hs = _mbox(x0, x1, y0, y1, h)
        a_ = _mb(x0, y1); b_ = _mb(x1, y0)
        n = int((b_[1] - a_[1]) / 2.4)
        for k in range(1, n):
            yy = a_[1] + k * (b_[1] - a_[1]) / n
            hs -= box(a_[0] - 1, b_[0] + 1, yy - 0.5, yy + 0.5, 1.6 + 2.5, 1.6 + h + 1)
        c += hs
    con += [('TMC2209 X', *_mb(202, 230)), ('TMC2209 Y', *_mb(202, 375)), ('TMC2209 Z', *_mb(202, 503)), ('TMC2209 E', *_mb(356, 503))]
    # 콘덴서, 버저, Wi-Fi, 인덕터
    for (px, py, r, h) in ((767, 40, 4.0, 12), (205, 152, 2.6, 8), (190, 312, 2.6, 8), (124, 490, 2.6, 8), (280, 495, 2.6, 8), (585, 220, 2.6, 6)):
        x_, y_ = _mb(px, py); c += cyl(r, h, x_, y_, 1.6)
    x_, y_ = _mb(850, 470); c += cyl(6, 9.5, x_, y_, 1.6)
    c += _mbox(790, 890, 100, 195, 2.5)
    x_, y_ = _mb(900, 100); c += cyl(1.5, 3, x_, y_, 1.6)
    for py in (195, 250, 310):
        c += _mbox(390, 425, py - 18, py + 18, 4)
    return pcb, c, holes_, con


def kobra_psu():
    """Kobra 2 Max PSU 24V 500W (Anycubic 스토어: 213.9 x 113 x 50 mm, 약 1 kg). 원점 = 바닥 중심,
    세워 놓은 상태: x 길이 213.9, y 두께 50, z 높이 113. 사용자 사진: 단자대 노출 없이 선(AC, DC)이 +x 끝에서 바로 나옴,
    냉각팬 60x60x15 = -y 큰 면 (가정)"""
    L, T, H = 213.9, 50.0, 113.0
    b = box(-L / 2, L / 2, -T / 2, T / 2, 0, H)
    # V5 사진 (Chengliang P500W24V 24V 21A): 나사 단자 노출 없음, 선이 +x 끝에서 바로 나옴 (출력 빨강/검정 + 링 단자)
    for k, zz in enumerate((H - 12, H - 20, H - 28, H - 40, H - 48)):       # V+ V- / L N PE (AC 선 위치는 가정)
        b += Pos(L / 2, -T / 2 + 10 + 7 * (k % 3), zz) * Rot(0, 90, 0) * Cylinder(1.8, 3.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    b -= Pos(-30, -T / 2 + 1, H / 2) * Rot(90, 0, 0) * Cylinder(29, 3)              # 60 mm 팬 자리
    b += Pos(-30, -T / 2 + 2, H / 2) * Rot(90, 0, 0) * (Cylinder(29, 1) - Cylinder(26, 2) + Cylinder(12, 1))
    for k in range(9):                                                                # 통풍 슬롯 (+y 면)
        b -= box(-L / 2 + 20 + k * 16, -L / 2 + 26 + k * 16, T / 2 - 1.5, T / 2 + 1, 20, H - 20)
    for sx in (-1, 1):                                                                # 장착 M4 x4 (아랫면, 가정)
        for sy in (-1, 1):
            b -= cyl(2.0, 8, sx * (L / 2 - 30), sy * 12.5, -1)
    for sx in (-1, 1):                                                                # V5.2: 옆(-y 면) M4 x2 (받침 브래킷용, 가정)
        b -= Pos(sx * (L / 2 - 40), -T / 2 - 1, 45) * Rot(-90, 0, 0) * Cylinder(1.65, 8, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return b


def ac_inlet_k2():
    """Kobra AC 인렛 모듈 (사용자 사진 실측, C14 소켓 24 mm 로 축척 6.6 px/mm, ±1 mm):
    IEC C14 + 빨간 로커 스위치 + 퓨즈 일체, 플랜지 61 x 30 x 2.5 (양 귀 M3 구멍 피치 53.5), 몸체 45.5 x 27.5,
    뒤 커버 박스 깊이 43 + 케이블 (Ø6, 약 120 mm, 링 단자 L/N/PE). 원점 = 패널 바깥면 중심, 플랜지 +y, 몸체 -y.
    패널 컷아웃 46.5 x 28.5"""
    fl = box(-30.5, 30.5, 0, 2.5, -15, 15)
    for sx in (-1, 1):
        fl -= Pos(sx * 26.75, 0, 0) * Rot(90, 0, 0) * Cylinder(1.75, 8)
    m = fl + box(-22.75, 22.75, -43, 0, -13.75, 13.75)
    m += box(-21.4, -6.7, 2.5, 4.5, -10.6, 10.6) + box(-19, -9, 4.5, 8, -8, 8)        # 로커 스위치 프레임 + 버튼
    m -= box(5, 21, -12, 2.6, -12.3, 12.3) - box(7, 19, -12, -1, -9, 9)              # C14 소켓 (안쪽 3핀 블록 남김)
    m += box(-5, 4, 2.5, 3.5, -11, 11)                                                # 퓨즈 서랍
    m += Pos(-18, -43, 9) * Rot(90, 0, 0) * Cylinder(3, 20, align=(Align.CENTER, Align.CENTER, Align.MIN))  # 케이블 출구
    return m


def ac_inlet_box():
    """Kobra AC 인렛 박스 (IEC C14 + 로커 스위치 + 퓨즈 서랍, 일체형 모듈 가정 50 x 28 x 30). 원점 = 패널면 중심, 몸체 -y"""
    m = box(-25, 25, -30, 0, -14, 14) + box(-27, 27, 0, 2, -16, 16)
    m -= box(-21, -1, 1, 3, -7, 7)                                                    # C14 소켓 입구
    m += box(5, 20, 0, 4, -8, 8) - box(6, 19, 3, 5, -1, 1)                            # 로커 스위치
    return m


def fan80():
    """Kobra 보드 팬 80x80x15 24V. 원점 = 뒷면 중심, 바람 +z"""
    f = box(-40, 40, -40, 40, 0, 15) - cyl(38, 17, z=-1)
    f += cyl(14, 15) + box(-1.5, 1.5, -38, 38, 6, 9) + box(-38, 38, -1.5, 1.5, 6, 9)
    for sx in (-1, 1):
        for sy in (-1, 1):
            f -= cyl(2.2, 17, sx * 35.75, sy * 35.75, -1)
    return f


def ddr240():
    """Mean Well DDR-240B-24 (회사재고). 40 x 125.2 x 113.5 mm (W x H x D, 데이터시트).
    원점 = DIN 레일 장착면 중심, 몸체 +y(앞으로) 113.5, 높이 z ±62.6, 폭 x ±20"""
    b = box(-20, 20, 0, 113.5, -62.6, 62.6)
    b = fillet(b.edges().filter_by(Axis.X), 2)
    b -= box(-21, 21, 100, 114, -55, -40) + box(-21, 21, 100, 114, 40, 55)   # 단자 홈
    return b


def din_rail(L):
    """DIN 레일 35x7.5. 원점 = 뒤판 장착면 중심, 레일 길이 x, 돌출 +y"""
    return box(-L / 2, L / 2, 0, 1, -12.5, 12.5) + box(-L / 2, L / 2, 0, 7.5, -17.5, -16.5) + box(-L / 2, L / 2, 0, 7.5, 16.5, 17.5)


def estop_a165e():
    """회사재고 Omron A165E-S-03U 비상정지 (Ø16 장착, 헤드 Ø30, 3NC, 누르면 잠김·돌려서 복귀, 패널 0.5~3.2 mm).
    접점 정격이 작음 (30 VDC 약 1~3 A, 마이크로 부하용) -> 24V 주전원을 직접 끊지 말고 릴레이 코일을 끊음.
    원점 = 패널 윗면 중심"""
    head = cyl(15, 13, z=5) + cyl(13.5, 5)                          # 버섯 Ø30 + 베젤
    body = cyl(8, 30, z=-30) + cyl(10.5, 2.5, z=-5.5)               # 몸통 Ø16 + 고정 너트
    return head + body + box(-4, 4, -4, 4, -38, -30)                 # 단자/선 출구


RELAY_SOCKET = (15.5, 29.5, 46.0)                                    # P2RF-05-E + G2R-1-E 대략 외형 (폭, 길이, 높이)


def relay_g2r():
    """Omron G2R-1-E DC24 (16 A) + DIN/나사 소켓 P2RF-05-E. 원점 = 소켓 바닥 중심, 높이 +z"""
    w, l, h = RELAY_SOCKET
    return box(-w / 2, w / 2, -l / 2, l / 2, 0, 22) + box(-6.5, 6.5, -14.5, 14.5, 22, h)


def estop():
    """비상정지 버섯 스위치 (Ø22 장착, 헤드 Ø40). 원점 = 패널 윗면 중심"""
    return cyl(20, 12, z=8) + cyl(15, 8) + cyl(11, 30, z=-30) + box(-15, 15, -15, 15, -45, -30)


def fuse_holder():
    """인라인 퓨즈홀더 (Ø14 x 50). 원점 = 중심, 축 x"""
    return Rot(0, 90, 0) * Cylinder(7, 50)


def cable_gland(d=15.2):
    """PG9 케이블 글랜드. 원점 = 패널 바깥면, 축 +y 바깥"""
    return Rot(-90, 0, 0) * (cyl(d / 2 + 2.5, 8) + cyl(d / 2 - 0.5, 10, z=-10))


def hinge_pin(L, ring=True):
    """MISUMI E-SHCCG6 힌지핀 Ø6 g7 (회사재고, 플랜지 + 리테이닝링 단순화). 원점 = 플랜지 아랫면, 축 -z"""
    p = cyl(5, 3) + cyl(3, L, z=-L)
    return p + cyl(4, 0.8, z=-L + 2) if ring else p


def ball_bearing(d, D, B):
    """V5.4 상세 깊은 홈 볼베어링 (ZZ): 외륜·내륜 (모따기 0.3), 양쪽 실드 0.3 오목. 원점 = 바닥 중심"""
    w = (D - d) / 2
    ro_in = D / 2 - w * 0.19; ri_out = d / 2 + w * 0.27          # 미스미 B6001ZZ STEP 실측: 실드 Ø16.3~Ø24.9, 측면에서 0.44 들어감
    A = (Align.CENTER, Align.CENTER, Align.MIN)
    outer = Cylinder(D / 2, B, align=A) - Pos(0, 0, -1) * Cylinder(ro_in, B + 2, align=A)
    inner = Cylinder(ri_out, B, align=A) - Pos(0, 0, -1) * Cylinder(d / 2, B + 2, align=A)
    try:
        outer = chamfer(outer.edges().filter_by(GeomType.CIRCLE).filter_by(lambda e: abs(e.radius - D / 2) < 1e-3), 0.3)
        inner = chamfer(inner.edges().filter_by(GeomType.CIRCLE).filter_by(lambda e: abs(e.radius - d / 2) < 1e-3), 0.3)
    except Exception:
        pass
    rc = 0.44 * B / 8
    shield = Pos(0, 0, rc) * (Cylinder(ro_in + 0.01, B - 2 * rc, align=A) - Pos(0, 0, -1) * Cylinder(ri_out - 0.01, B, align=A))
    return outer + inner + shield


MISUMI_DIR = os.path.join(VENDOR, 'misumi')


def washer_m10():
    """미스미 C-WSSA20-10-2 (외경 20 / 내경 10 / 두께 2, 모서리 R0.5). 원점 = 바닥 중심. PC 에 STEP 이 있으면 그것"""
    w = cyl(10, 2) - cyl(5, 3, z=-0.5)
    try:
        w = fillet(w.edges().filter_by(GeomType.CIRCLE).filter_by(lambda e: abs(e.radius - 10) < 1e-3), 0.5)
    except Exception:
        pass
    return misumi_or('C-WSSA20-10-2', w)


def misumi_or(code, fallback):
    """V5.4: 미스미에서 받은 STEP (cad/vendor/misumi/<형번>.step, 공개 저장소 제외) 이 있으면 그것을 씀 (축대칭 부품만:
    가장 짧은 축 = 회전축으로 보고 바닥 중심 원점에 맞춤). 없으면 fallback (상세 파라메트릭 모델)."""
    for ext in ('.step', '.stp', '.STEP', '.STP'):
        p = os.path.join(MISUMI_DIR, code + ext)
        if os.path.exists(p):
            try:
                s = _step_any(p)
                bb = s.bounding_box(); ext_ = [bb.size.X, bb.size.Y, bb.size.Z]
                ax = ext_.index(min(ext_))
                if ax == 0:
                    s = Rot(0, 90, 0) * s
                elif ax == 1:
                    s = Rot(90, 0, 0) * s
                bb = s.bounding_box()
                return Pos(-bb.center().X, -bb.center().Y, -bb.min.Z) * s
            except Exception:
                break
    return fallback


@lru_cache(None)
def _step_any(path):
    return import_step(path)


def bearing_625():
    """625ZZ (Ø5 x Ø16 x 5, Kobra 여분 V휠에서 분해). 원점 = 바닥 중심 (V5.4 상세)"""
    return ball_bearing(5, 16, 5)


def m5_pin_bolt(L, nut=True):
    """Kobra M5 볼트 (V휠 볼트, 낮은 머리 Ø9.5 x 2.75)를 관절 핀으로. 원점 = 머리 아랫면, 축 -z, 길이 L.
    nut=True 면 아래 끝에서 1.5 mm 위에 나일론 너트 M5 (두께 5)"""
    p = cyl(4.75, 2.75) + cyl(2.5, L, z=-L)
    return p + cyl(4.6, 5, z=-L + 1.5) if nut else p


def bearing_626():
    """626ZZ (Ø6 x Ø19 x 6, 구매). 원점 = 바닥 중심"""
    return cyl(9.5, 6) - cyl(3, 8, z=-1)


def flex_coupler(d1=5, d2=12, L=25, od=20):
    """플렉시블 커플러 (구매). 원점 = 바닥 중심"""
    c = cyl(od / 2, L) - cyl(d1 / 2, L / 2 + 1, z=-1) - cyl(d2 / 2, L / 2 + 1, z=L / 2)
    for z in (L * 0.4, L * 0.6):
        c -= cyl(od / 2 + 1, 0.8, z=z) - cyl(od / 2 - 2.5, 3, z=z - 1)
    return c


def shaft12(L):
    """Ø12 h7 출력축 (구매, MISUMI SFJ 등), 위쪽 끝에 클램프용 D컷. 원점 = 아래 끝"""
    return cyl(6, L) - box(4.5, 7, -7, 7, L - 15, L + 1)


def oilless_bush20():
    """무급유 플랜지 부시 ID20 (회사재고, 치수 가정 OD28 L20 플랜지 Ø38). 원점 = 플랜지 윗면, 몸체 -z"""
    b = cyl(19, 4, z=-4) + cyl(14, 20, z=-20)
    return b - cyl(10, 30, z=-25)


def mold_spring():
    """금형 스프링 SM27X50 (회사재고, OD27 L50 가정). 코일 형상 근사: 링 적층. 원점 = 바닥"""
    s = Part()
    n = 9
    for i in range(n):
        s += cyl(13.5, 3.2, z=i * (50 - 3.2) / (n - 1)) - cyl(10, 5, z=i * (50 - 3.2) / (n - 1) - 1)
    return s


def t8_nut():
    """Kobra POM 안티백래시 너트 (플랜지 Ø22, 나사 피치 20 가정). 원점 = 플랜지 윗면, 몸체 -z"""
    n = cyl(11, 3.5, z=-3.5) + cyl(7, 15, z=-15) + cyl(6, 10, z=-25)
    for sx in (-1, 1):
        n -= cyl(1.25, 5, sx * 8.0, 0, -4.5)          # V5.2: 플랜지 M3 구멍 2개 (피치 16 가정, POM 셀프탭)
    return n - cyl(4, 40, z=-30)


# Kobra 2 Max 헤드 어댑터 보드 "PrintHead_V1.0.1" (2026-12-09 사용자 사진에서 측정: 리본 헤더 핀 피치 2.54 기준, ±1 mm)
AB_HOLES = [(16.9, 13.7), (35.7, 13.7)]          # M3 구멍 2개 (Ø3.3, 간격 약 18.8)


def adapter_board_k2max():
    """원점 = PCB 왼쪽 아래 모서리, 부품면이 +z (PCB z 0..1.6). x 0..53, y 0..30.7 (왼쪽 x<18.2 는 y 0..23).
    리본 2x9 직각 박스 헤더는 PCB 뒷면 (z<0), 꽂는 쪽 +x, 래치 2개. 커넥터: HEATER, T0, FAN1, FAN0, LEVE (옆으로 꽂는 JST)"""
    pcb = extrude(make_face(Polyline((0, 0), (53, 0), (53, 30.7), (18.2, 30.7), (18.2, 23), (0, 23), close=True)), 1.6)
    pcb = holes(pcb, AB_HOLES, 3.3, 0, 1.6)
    t = 1.6
    c = box(3.5, 14.1, 14.8, 22.5, t, t + 7)                       # HEATER
    c += box(-0.8, 8.8, 4.9, 13.5, t, t + 6)                       # T0
    c += box(14.3, 23.6, 0.6, 9.6, t, t + 6)                       # FAN1
    c += box(23.8, 32.6, 4.3, 12.7, t, t + 6)                      # FAN0
    c += box(33.2, 43.9, 1.4, 9.8, t, t + 6)                       # LEVE
    for k in range(9):                                             # 헤더 핀 (부품면에 납땜 끝)
        for px in (46.5, 49.1):
            c += cyl(0.5, 2, px, 1.6 + 2.54 * k, t)
    hdr = box(45, 62.5, -9, 32.4, -9, 0)                           # 박스 헤더 몸체 (뒷면, PCB 밖으로 튀어나옴)
    hdr -= box(50, 63, -6, 29.4, -7.5, -1.5)                       # 꽂는 구멍
    for ly in ((-6.5, -3), (28.9, 32.4)):
        hdr += box(62.5, 76, ly[0], ly[1], -8, -2)                 # 래치
    return pcb, c + hdr
