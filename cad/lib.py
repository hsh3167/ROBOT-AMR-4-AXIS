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


# ---------------------------------------------------------------- 서보 그리퍼
SERVO = dict(L=40.5, W=20.0, H=38.0, ear_L=54.5, ear_t=2.5, ear_z=28.0, out_x=10.0)


def servo_35kg():
    """35 kg·cm 디지털 서보 (회사재고, 표준 사이즈 가정: 40.5x20x38, 귀 54.5).
    원점 = 출력축 중심, 출력축 방향 -z (아래), 몸체는 +z 쪽. 몸체 x 범위는 출력축 기준 -10..30.5"""
    s = SERVO
    x0 = -s['out_x']
    body = box(x0, x0 + s['L'], -s['W'] / 2, s['W'] / 2, 0, s['H'])
    ear = box(x0 - (s['ear_L'] - s['L']) / 2, x0 + s['L'] + (s['ear_L'] - s['L']) / 2, -s['W'] / 2, s['W'] / 2,
              s['ear_z'], s['ear_z'] + s['ear_t'])
    for ex in (x0 - 3.5, x0 + s['L'] + 3.5):
        for ey in (-5, 5):
            ear -= cyl(1.1, 5, ex, ey, s['ear_z'] - 1)
    body += ear
    body += cyl(6, 2, 0, 0, -2) + cyl(2.9, 4, 0, 0, -6)                # 출력 스플라인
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


def filament_sensor():
    """Kobra 필라멘트 센서 (치수 가정 35x25x20). 원점 = 바닥 중심"""
    return box(-17.5, 17.5, -12.5, 12.5, 0, 20) - Pos(0, 0, 12) * Rot(90, 0, 0) * Cylinder(1.5, 40)


def adapter_board():
    """Kobra 프린트헤드 어댑터 보드 (치수 가정 45x32). 원점 = PCB 바닥 중심"""
    b = box(-22.5, 22.5, -16, 16, 0, 1.6)
    b += box(-20, -4, -14, -6, 1.6, 7) + box(2, 14, -14, -8, 1.6, 6) + box(2, 10, 6, 14, 1.6, 6) + box(-20, -10, 6, 14, 1.6, 6)
    return b


def buck_module():
    """24V -> 6.8V 강압 모듈 (XL4015 5A급 가정 54x26x14). 원점 = 바닥 중심"""
    b = box(-27, 27, -13, 13, 0, 1.6) + cyl(5, 10, -14, 0, 1.6) + box(2, 14, -6, 6, 1.6, 8) + box(18, 26, -8, 8, 1.6, 12)
    return b


# Trigorilla Spe A V1.0.0: 공개 3D 모델 없음. 1coderookie 'mainboard_K2Pro_labeled' 사진(1142x643 px)에서
# 커넥터 핀 피치로 축척을 잡음 (XH 2.5 mm, PHB 2.0 mm -> 0.145 mm/px). PCB 약 136 x 96 mm (사진 추정, 실측 권장).
MB_SCALE = 0.145
MB_PX = (35.0, 975.0, 0.0, 662.0)          # PCB 가장자리 (사진 px): x0, x1, y0(위), y1(아래)
MB_W = (MB_PX[1] - MB_PX[0]) * MB_SCALE
MB_H = (MB_PX[3] - MB_PX[2]) * MB_SCALE
MB_HOLES_PX = [(75, 40), (88, 545), (862, 535), (862, 62)]   # 마지막(오른쪽 위)은 가정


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
    세워 놓은 상태: x 길이 213.9, y 두께 50, z 높이 113. 단자(AC L/N/PE, DC V-/V+)와 전압 선택 스위치 = +x 끝 (배치는 가정),
    냉각팬 60x60x15 = -y 큰 면 (가정)"""
    L, T, H = 213.9, 50.0, 113.0
    b = box(-L / 2, L / 2, -T / 2, T / 2, 0, H)
    b -= box(L / 2 - 22, L / 2 + 1, -T / 2 + 4, T / 2 - 4, 8, H - 8)              # 단자 칸 (커버 판 안쪽)
    tb = box(L / 2 - 20, L / 2 - 8, -T / 2 + 6, T / 2 - 6, 10, H - 10)               # 단자대 5극 (L N PE V- V+)
    for k in range(5):
        tb -= Pos(L / 2 - 7, 0, 18 + k * 18) * Rot(0, 90, 0) * Cylinder(2.2, 4)
    b += tb
    b += box(L / 2 - 4, L / 2 + 2, -6, 6, 92, 100)                                   # 전압 선택 스위치 (115/230)
    b -= Pos(-30, -T / 2 + 1, H / 2) * Rot(90, 0, 0) * Cylinder(29, 3)              # 60 mm 팬 자리
    b += Pos(-30, -T / 2 + 2, H / 2) * Rot(90, 0, 0) * (Cylinder(29, 1) - Cylinder(26, 2) + Cylinder(12, 1))
    for k in range(9):                                                                # 통풍 슬롯 (+y 면)
        b -= box(-L / 2 + 20 + k * 16, -L / 2 + 26 + k * 16, T / 2 - 1.5, T / 2 + 1, 20, H - 20)
    for sx in (-1, 1):                                                                # 장착 M4 x4 (아랫면, 가정)
        for sy in (-1, 1):
            b -= cyl(2.0, 8, sx * (L / 2 - 30), sy * 12.5, -1)
    return b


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
    return n - cyl(4, 40, z=-30)
