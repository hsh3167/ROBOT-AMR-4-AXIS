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


def trigorilla_board():
    """Trigorilla Spe A V1.0.0 (치수 가정: PCB 200x115, 모서리 M3 4개, 하우징 238x142 에서 추정 - TBD 실측).
    원점 = PCB 뒷면 중심, 부품면 +z. 공개 3D 모델은 찾지 못함."""
    W, H = 200.0, 115.0
    pcb = box(-W / 2, W / 2, -H / 2, H / 2, 0, 1.6)
    for sx in (-1, 1):
        for sy in (-1, 1):
            pcb -= cyl(1.6, 4, sx * (W / 2 - 4.5), sy * (H / 2 - 4.5), -1)
    c = Part()
    for i in range(3):                                   # USB-A x3 (U-EXT1/2, U-FRIMWARE)
        c += box(W / 2 - 14, W / 2 + 1, -45 + i * 17, -45 + i * 17 + 13.5, 1.6, 8.6)
    c += box(-W / 2 + 6, -W / 2 + 36, H / 2 - 12, H / 2 - 2, 1.6, 10)      # E-CON 24p
    c += box(-W / 2 + 40, -W / 2 + 60, H / 2 - 12, H / 2 - 2, 1.6, 10)     # X-CON 14p
    c += box(-W / 2 + 64, -W / 2 + 82, H / 2 - 10, H / 2 - 2, 1.6, 9)      # Y-CON 7p
    c += box(-W / 2 + 86, -W / 2 + 96, H / 2 - 10, H / 2 - 2, 1.6, 9)      # ZL
    c += box(-W / 2 + 99, -W / 2 + 109, H / 2 - 10, H / 2 - 2, 1.6, 9)     # ZR
    c += box(-W / 2 + 2, -W / 2 + 18, -H / 2 + 4, -H / 2 + 24, 1.6, 13)    # POWER 단자
    for i in range(4):                                   # TMC2209 x4
        c += box(-40 + i * 16, -34 + i * 16, -10, -4, 1.6, 2.6)
    c += box(20, 34, -8, 6, 1.6, 3.0)                    # SoC R528
    for i in range(3):
        c += cyl(4, 11, -60 + i * 10, -35, 1.6)          # 전해 콘덴서
    c += box(-30, -6, 25, 45, 1.6, 2.4)                  # Wi-Fi 모듈
    return pcb, c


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
