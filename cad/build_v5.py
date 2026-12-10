"""V5 = V4 저가형 보강판 (2026-12-09): 그리퍼 전면 재설계, 손목 브래킷·모터 브래킷·관절 캡 보강, 조립 불가 부분 수정.
변경 목록: analysis/design_review_v5.md.  V4 원본: cad/build_v4.py

V4 저가형 직렬 SCARA (예산 5만 원 이하, 구조 부품 전부 3D프린트).
  python cad/build_v5.py      -> out/serial/ (STEP 조립체, 바디별 STL, bodies.json, bom.csv)
V3와 같은 작업영역(로봇 앞쪽 x±150, y110~280 + 오른쪽 옆 내려놓는 자리)을 유지하면서. 단독형: 책상 위 설치 (AMR 없음)
  - 알루 가공품을 모두 PETG 프린트로 (링크는 속이 빈 박스 단면)
  - 관절축 = 회사재고 숄더볼트 Ø12 (고정) + 6001 2개 (회사재고 BGHK 홀더에서 분해), 로크너트 M10 (회사재고)
    볼트가 링크 무게(모멘트)를 받고, 모터는 링크 위 프린트 브래킷에 거꾸로 달려 토크만 전달
  - Z 가이드 = Kobra Z 기둥 알루 프로파일 (2040 가정) + Kobra POM V휠 4개 (Ø20 샤프트·부시 없음)
  - 전장 인클로저 벽을 8 mm로 두껍게 해 컬럼 발을 받치는 구조체로 사용
바디: base / carriage / link1 / link2 / tool / jawL / jawR (V3와 같은 프레임 규칙)
"""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build123d import *
import lib
from lib import sbox, cyl, box, rbox, holes, STOCK, KOBRA, BUY, MAKE
from params import COMMON as C, SERIAL4 as S, FIVEBAR4 as F
from build import Body


def bearing6001(x=0, y=0, z=0):
    """6001ZZ (Ø12 x Ø28 x 8, 미스미 B6001ZZ). V5.4: 미스미 STEP 이 있으면 그것, 없으면 상세 모델 (외륜·내륜·실드)"""
    return Pos(x, y, z) * lib.misumi_or('B6001ZZ', lib.ball_bearing(12, 28, 8))
from gripper_v5 import gripper_v5, wrist_bracket, WR_BOLT
from lib import STOCK as _STOCK
import fasten as FS
from fasten import put, hole, cbore


def xf(T, p):
    """Location T 로 점 p 변환"""
    return (T * Pos(*p)).position


def xd(T, n):
    return xf(T, n) - T.position


def switch_fix(body, T, neg, use, depth=7.0, L=6, access=0.0):
    """Kobra 리밋 스위치 모듈 (lib.limit_switch_k2) 을 M2.5 셀프탭 x2 로 고정. T = 모듈 배치 Location (거울상이면 neg).
    나사는 부품면(PCB 위)에서 PCB 를 지나 받침으로. 반환 = 받침에서 빼낼 셀프탭 구멍 Ø2.1"""
    cut = Part()
    for hy in lib.LS_HOLES_Y:
        y = -hy if neg else hy
        p = xf(T, (lib.LS_HOLE_X, y, 1.6)); n = xd(T, (0, 0, -1))
        put(body, 2.5, L, p, n, use, head='pan', kind='tap', note='Kobra 스위치 원래 나사')
        cut += hole(2.1, depth + 1.6, p, n, extra=0.5)
        if access:                                                    # V5.5 검토: 드라이버 통로 Ø6 (머리 바깥쪽으로 access mm)
            cut += _loc_cyl(p, n, 3.0, access)
    return cut


def _loc_cyl(p, n, r, L):
    """p 에서 -n 방향(머리 바깥)으로 길이 L 반경 r 원기둥 (머리 높이 3 띄움)"""
    from fasten import _loc
    return _loc(p, n) * cyl(r, L, z=3.0)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PRINT = 'PETG 3D프린트'
VENDOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'vendor')



def _m5len(L):
    """미스미 CB5 표준 길이 중 L 이상 최소 (Kobra V휠 볼트는 짧아 40 이상은 구매)"""
    return next(x for x in (30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 90, 100) if x >= L - 0.5)

def params(A=None):
    A = A or S
    P = dict(C); P.update(col_x=0.0, col_y=A['col_y'], front_y=A['deck_front'], enc_t=A['enc_t'])
    y1 = A['col_y'] - 24.0 - (C['zprof_d'] - 20.0)          # 인클로저 앞벽 바깥면 (컬럼 발 뒤). 4040이면 20 뒤로
    P['enc_y'] = (y1 - C['enc_d'], y1)
    P['base_y'] = (y1 - C['enc_d'] - 6, A['base_front'])
    g0 = y1 - C['enc_d'] - C['gplate_back']
    P['gplate_y'] = (g0, g0 + C['gplate'])                  # 바닥판 (Kobra 베드 알루판) y 범위
    P['desk_z'] = -C['base_t'] - C['gplate_t'] - C['foot_t']   # 책상 윗면 z
    return P


# ---------------------------------------------------------------- 공용 부품 형상
def shoulder_bolt(L):
    """회사재고 숄더볼트 Ø12 x L (머리 Ø18 x 9, 나사 M10 x 16.4). 원점 = 어깨 시작(머리 아랫면), 어깨는 +z"""
    return cyl(9, 9, z=-9) - cyl(4, 6, z=-9.5) + cyl(6, L) + cyl(5, 16.4, z=L)


def locknut_m10():
    """회사재고 로크너트 M10 (맞변 17, 높이 10 가정). 원점 = 아랫면"""
    return Pos(0, 0, 5) * extrude(RegularPolygon(9.8, 6), 5, both=True) - cyl(5, 12, z=-1)


WHEEL_X = 20.0 + 9.8   # 휠 중심 x = 프로파일 옆면(2040 가정 ±20) + 9.8 (V-slot 표준 휠 간격 59.6의 절반 - 20). 편심너트로 ±0.75 조정


def pom_wheel():
    """Kobra Z축 POM V휠 (확인: Ø약 24 x 10.2, V 끝 폭 6, 625ZZ 베어링 2개, Kobra2MaxInsights 'axes').
    V 측면 45° 가정 -> 옆면 반경 약 9.9. 원점 = 휠 중심, 축 = y"""
    w = cyl(12, 6, z=-3)
    w += Pos(0, 0, 3) * Cone(12, 9.9, 2.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    w += Pos(0, 0, -5.1) * Cone(9.9, 12, 2.1, align=(Align.CENTER, Align.CENTER, Align.MIN))
    w -= cyl(8, 10.4, z=-5.2)                                         # 625ZZ 2개 자리 (Ø16)
    w += cyl(8, 10.2, z=-5.1) - cyl(2.5, 12, z=-6)                    # 625ZZ (외경 16, 내경 5)
    return Rot(90, 0, 0) * w


def joint_stack(body, x, z0, L, label_tag):
    """고정측 관절 부품: 숄더볼트 (어깨 시작 = z0 - 12, 위로), 6001 2개, 내륜 스페이서, 와셔, 로크너트.
    6001 아랫면 = z0 + 0.5. 반환: 나사 끝 z"""
    zb = z0 - 12.0
    body.add(f'관절축: 숄더볼트 Ø12x{L:.0f} (회사재고, 머리 아래에서 삽입)', Pos(x, 0, zb) * shoulder_bolt(L), STOCK)
    lab = '6001ZZ 베어링 (구매 - 회사재고 BGHK 홀더에서는 분해 불가, 사용자 2026-12-09)'
    b0 = z0 + 0.5
    stack = (zb + L) + 0.5 - b0                                   # 어깨 끝보다 0.5 높게 -> 너트가 내륜을 조임
    sp = stack - 16
    body.add(lab, bearing6001(x, 0, b0), BUY)
    body.add(lab, bearing6001(x, 0, b0 + 8 + sp), BUY)
    body.add('내륜 스페이서 Ø12/Ø16 (3D프린트)', cyl(8, sp, x, 0, b0 + 8) - cyl(6, sp + 2, x, 0, b0 + 7), MAKE)
    body.add('베어링 받침 랜드 Ø16 (판 일체, 0.5 mm)', cyl(8, 0.5, x, 0, z0) - cyl(6, 2, x, 0, z0 - 1), MAKE)
    zt = b0 + stack
    body.add('평와셔 M10 강 (미스미 C-WSSA20-10-2, Ø10/Ø20 x 2t) - V4 프린트 1 mm 와셔 대체', Pos(x, 0, zt) * lib.washer_m10(), BUY)
    body.add('로크너트 M10 (회사재고)', Pos(x, 0, zt + 2) * locknut_m10(), STOCK)
    return zb + L + 16.4, zt


def hub_with_bearings(z0, top, clamp_from):
    """회전측 허브 (링크 일체): Ø48, 아래에서 6001 2개 압입 (Ø28), 바깥륜 턱, 위는 Ø25 구멍으로 열려 있어
    17 mm 소켓으로 로크너트를 조일 수 있음. 모터축 클램프는 별도 캡 (M3 x4 + 인서트로 허브 윗면에 고정).
    반환: (허브, 캡, 캡 바닥 z)"""
    stack_top = z0 + 0.5 + 23.0                                    # 6001 2개 + 스페이서 윗면 (= 바깥륜 턱)
    zc = clamp_from - 2.0                                          # 캡 바닥 (볼트 나사 끝보다 위)
    h = cyl(24, zc - (z0 + 1), z=z0 + 1)
    h -= cyl(14, stack_top - z0 + 0.5, z=z0 - 0.5)                 # 바깥륜 압입 Ø28
    h -= cyl(12.5, zc - stack_top + 1, z=stack_top - 0.01)         # 소켓 구멍 Ø25 (턱 = 반경 12.5~14 링)
    bolt_pts = CAP_BOLTS
    h = holes(h, bolt_pts, 4.0, zc - 8, zc + 1)                    # M3 인서트 구멍 (소켓 구멍 Ø25까지 벽 2.5)
    # V5: 플랜지 Ø46 (링크 팔 쪽 x>19.5는 잘라냄), 볼트 3개를 팔 반대쪽에 -> 구멍 바깥 벽 1.3 -> 4.8 mm
    cap = (cyl(23, 6, z=zc) - box(19.5, 30, -30, 30, zc - 1, zc + 7)) + cyl(13, top - zc - 6, z=zc + 6)
    cap -= cyl(6, 1.6, z=zc - 0.01)                                # 볼트 나사 끝 여유
    cap -= cyl(2.55, top - zc + 1, z=zc)                           # 모터축 Ø5
    cap -= box(-0.75, 0.75, 2, 14, clamp_from + 2, top + 1)        # 클램프 슬릿
    cap = holes(cap, bolt_pts, 3.4, zc, zc + 6)
    zk = (clamp_from + 2 + top) / 2                                # V5.2: 클램프 볼트 M3 (x 방향, y=8에서 슬릿을 가로지름)
    cap -= Pos(0, 8, zk) * Rot(0, 90, 0) * Cylinder(1.7, 30)
    cap -= Pos(-18, 8, zk) * Rot(0, 90, 0) * Cylinder(3.1, 20)                       # 머리 자리 (x < -8)
    cap -= Pos(5, 8, zk) * Rot(0, 90, 0) * extrude(RegularPolygon(3.2, 6), 20)       # 너트 자리 (x > 5, 옆으로 열림)
    return h, cap, zc


def hub_fix(body, zc, clamp_from, top, use):
    """V5.2: 클램프 캡 -> 허브 M3x12 x3 (위에서, 허브 인서트), 클램프 볼트 M3x16 + 너트 (모터축 Ø5 조임)"""
    for bx, by in CAP_BOLTS:
        put(body, 3, 12, (bx, by, zc + 6), (0, 0, -1), f'{use} 클램프 캡 -> 허브', kind='insert')
    zk = (clamp_from + 2 + top) / 2
    put(body, 3, 16, (-8, 8, zk), (1, 0, 0), f'{use} 모터축 클램프', nut=13.0, kind='nut')


def post_foot_fix(body, deck, fp, use, z0=0.0):
    """모터 기둥 발판 4t -> 캐리지 판 M3x8 (위에서, 판 인서트). 반환 = 인서트 구멍을 뚫은 판"""
    for x, y in fp:
        put(body, 3, 8, (x, y, z0 + 4), (0, 0, -1), f'{use} 기둥 발판 -> 캐리지 판', kind='insert')
    return holes(deck, fp, 4.0, z0 - 8, z0)


def plate_fix(body, post_pts, motor_xys, z0, z1, use):
    """모터판: 기둥에 위에서 M3x12 x4 (기둥 인서트), 모터는 판 아래에서 M3x10 x4 (모터 암나사)"""
    for x, y in post_pts:
        put(body, 3, 12, (x, y, z1), (0, 0, -1), f'{use} 모터판 -> 기둥', kind='insert')
    for mx, my in motor_xys:
        for sx in (-1, 1):
            for sy in (-1, 1):
                put(body, 3, 6, (mx + sx * 15.5, my + sy * 15.5, z0 + 3.2), (0, 0, 1), f'{use} 모터 -> 모터판 (머리는 판 아래 묻힘 3.2)', kind='thread')


def foot_points(foot):
    fx0, fx1, fy0, fy1 = foot
    return [(fx0 + 4.5, fy0 + 4.5), (fx1 - 4.5, fy0 + 4.5), (fx0 + 4.5, fy1 - 4.5), (fx1 - 4.5, fy1 - 4.5)]


CAP_BOLTS = [(17 * math.cos(math.radians(q)), 17 * math.sin(math.radians(q))) for q in (60, 180, 300)]


def box_link(x0, x1, w, z0, z1, wall):
    """속이 빈 박스 단면 링크 (프린트: 벽 = 외곽 둘레 여러 겹 + 내부 채움 없음 가정)"""
    a = box(x0, x1, -w / 2, w / 2, z0, z1)
    try:
        a = fillet(a.edges().filter_by(Axis.X), 3.0)                # V5.4 긴 모서리 R3 (프린트 박스, 날 모서리 제거)
    except Exception:
        pass
    return a - box(x0 + wall + 6, x1 - wall - 6, -w / 2 + wall, w / 2 - wall, z0 + wall, z1 - wall)


def post_bolts(px, py, w=20.0, d=None):
    d = d or w
    return [(px + sx * (w / 2 - 4.5), py + sy * (d / 2 - 4.5)) for sx in (-1, 1) for sy in (-1, 1)]


def motor_post(post_xy, z0, z1, post_w=20.0, foot=None):
    """V5: 기둥만 (윗면 M3 인서트 x4). foot = (x0, x1, y0, y1) 이면 발판 4t + M3 x4 (위에서 판의 인서트로)
    V5.4: 기둥 세로 모서리 R3, 발판-기둥 이음 삼각 리브 (발판 나사 사이), 발판 윗모서리 R1"""
    px, py = post_xy
    post = rbox(px - post_w / 2, px + post_w / 2, py - post_w / 2, py + post_w / 2, z0, z1 - 6, 3)
    post = holes(post, post_bolts(px, py, post_w), 4.0, z1 - 6 - 8, z1 - 6)
    if foot:
        fx0, fx1, fy0, fy1 = foot
        f = sbox(fx0, fx1, fy0, fy1, z0, z0 + 4, 3, 1.0)
        fp = foot_points(foot)
        post += holes(f, fp, 3.4, z0, z0 + 4)
        ym = (min(y for _, y in fp) + max(y for _, y in fp)) / 2
        for sx in (-1, 1):                                                       # 기둥 옆면 -> 발판 끝 (x 방향) 리브, 발판 나사 사이
            xa, xb = px + sx * (post_w / 2 - 0.1), (fx1 - 1 if sx > 0 else fx0 + 1)
            if abs(xb - xa) > 4:
                post += lib.gusset_y(ym - 2, ym + 2, xa, xb, z0 + 3.9, 14)
        if fy1 - (py + post_w / 2) > 6:                                          # 기둥 앞쪽(+y)으로 발판이 남으면 그쪽도
            post += lib.gusset_x(px - 2, px + 2, py + post_w / 2 - 0.1, fy1 - 1, z0 + 3.9, 14)
        if (py - post_w / 2) - fy0 > 6:
            post += lib.gusset_x(px - 2, px + 2, py - post_w / 2 + 0.1, fy0 + 1, z0 + 3.9, 14)
    return post


def plate_ribs(xs, ys, z1, motors, bolts, h=10.0, w=2.5):
    """V5.4 모터판 윗면 리브: 판 테두리 (w 두께, 높이 h) - 모터 몸통(±22.5) 과 나사 머리·드라이버 자리(Ø9) 는 비움.
    모터는 판 위에 거꾸로 서 있어 판 아래는 링크가 1 mm 아래로 지나가므로 리브는 위에만."""
    ring = box(xs[0] + 0.3, xs[1] - 0.3, ys[0] + 0.3, ys[1] - 0.3, z1 - 0.5, z1 + h) - box(xs[0] + w, xs[1] - w, ys[0] + w, ys[1] - w, z1 - 1, z1 + h + 1)
    for mx, my in motors:
        ring -= box(mx - 22.5, mx + 22.5, my - 22.5, my + 22.5, z1 - 1, z1 + h + 1)
    for bx, by in bolts:
        ring -= cyl(4.5, h + 2, bx, by, z1 - 1)
    return ring


def motor_plate(post_xy, motor_xy, plate_z0, plate_z1, post_w=20.0):
    """V5: 모터 장착판 (기둥과 분리). 모터를 작업대 위에서 먼저 판 아래에서 M3 x4로 달고, 판째로 내려 모터축을 클램프 캡에 넣은 뒤
    기둥 윗면에 위에서 M3 x4. (V4는 일체형이라 모터 나사를 허브 위 19 mm 틈에서 아래로 넣어야 했음 -> 공구가 안 들어감)
    V5.4: 판 윗모서리 R1.5 + 윗면 테두리 리브 (높이 10) + 기둥-모터 사이 가로 리브 (판이 기둥에서 외팔보로 모터를 받침)"""
    px, py = post_xy; mx, my = motor_xy
    xs = (min(px - post_w / 2, mx - 25), max(px + post_w / 2, mx + 25))
    ys = (min(py - post_w / 2, my - 25), max(py + post_w / 2, my + 25))
    pb = post_bolts(px, py, post_w)
    plate = sbox(xs[0], xs[1], ys[0], ys[1], plate_z0, plate_z1, 5, 1.5)
    d = math.hypot(mx - px, my - py); ux, uy = (mx - px) / d, (my - py) / d
    rb = plate_ribs(xs, ys, plate_z1, [(mx, my)], pb)
    ex, ey = px - ux * (post_w / 2 - 3), py - uy * (post_w / 2 - 3)                 # 기둥 쪽 끝 테두리 리브는 뺌 (직렬 J1: Z 원점 스위치 자리)
    rb -= box(min(ex, ex - ux * 40) - (0 if abs(ux) > 0.5 else 60), max(ex, ex - ux * 40) + (0 if abs(ux) > 0.5 else 60),
              min(ey, ey - uy * 40) - (0 if abs(uy) > 0.5 else 60), max(ey, ey - uy * 40) + (0 if abs(uy) > 0.5 else 60), plate_z1 - 1, plate_z1 + 20)
    plate += rb
    s = 22.5 + (d - 22.5 - (post_w / 2 - 1)) / 2                                   # 모터 몸통과 기둥 나사 사이 가운데
    cx, cy_ = mx - ux * s, my - uy * s
    if abs(ux) > abs(uy):
        plate += box(cx - 2, cx + 2, ys[0] + 1.0, ys[1] - 1.0, plate_z1 - 0.5, plate_z1 + 10)
    else:
        plate += box(xs[0] + 1.0, xs[1] - 1.0, cy_ - 2, cy_ + 2, plate_z1 - 0.5, plate_z1 + 10)
    plate -= cyl(11.5, 20, mx, my, plate_z0 - 1)
    plate = holes(plate, [(mx + sx * 15.5, my + sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, plate_z0, plate_z1)
    plate = holes(plate, [(mx + sx * 15.5, my + sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 6.2, plate_z0 - 1, plate_z0 + 3.2)   # V5.2: 모터 나사 머리 묻힘 (아래 링크가 1 mm 아래로 지나감)
    return holes(plate, pb, 3.4, plate_z0, plate_z1)


def enclosure4(b, P):
    """전장 인클로저 = 구조 프레임. PETG 8 mm 벽, 바닥 플랜지를 베이스판에, 앞벽을 컬럼 발에 볼트 체결."""
    x0, x1 = P['enc_x']; y0, y1 = P['enc_y']; h = P['enc_h']; t = P['enc_t']
    shell = rbox(x0, x1, y0, y1, 0, h, 6) - rbox(x0 + t, x1 - t, y0 + t, y1 - t, -1, h + 1, 3)
    shell -= Pos(x0 + 1, (y0 + y1) / 2, 75) * Rot(0, 90, 0) * Cylinder(38, 20)
    for k in (-1, 0, 1):                                                              # 팬 그릴 (벽 일체 살 3개)
        shell += box(x0, x0 + 2.5, (y0 + y1) / 2 + k * 19 - 1.5, (y0 + y1) / 2 + k * 19 + 1.5, 37, 113)
    lid_pts = [(x0 + t / 2, y0 + 30), (x1 - t / 2, y0 + 30), (x0 + t / 2, y1 - 30), (x1 - t / 2, y1 - 30)]
    shell = holes(shell, lid_pts, 4.0, h - 9, h)                                     # 뚜껑 M3 인서트 x4
    for i in range(7):
        shell -= box(x1 - t - 1, x1 + 1, y0 + 20 + i * 12, y0 + 26 + i * 12, 40, 120)
    shell += box(x0, x1, y0, y1, 0, 4) - box(x0 + 14, x1 - 14, y0 + 14, y1 - 14, -1, 5)
    shell -= Pos(112, y0 + t / 2, 30) * Rot(90, 0, 0) * Cylinder(7.8, t + 2)      # 뒷벽: PSU 24V 입력선 구멍 (보드 마운트판 오른쪽 밖)
    # V5.2: 바닥 플랜지 -> 베이스판 M3x12 x8 (베이스판 인서트), 보드 마운트판·스탠드오프는 뒷벽과 일체, 팬은 옆벽에 셀프탭
    fl_pts = [(x, yy) for x in (-90, 0, 90) for yy in (y0 + 11, y1 - 11)] + [(xx, (y0 + y1) / 2) for xx in (x0 + 11, x1 - 11)]
    for fx, fy in fl_pts:
        put(b, 3, 12, (fx, fy, 4), (0, 0, -1), '인클로저 바닥 플랜지 -> 베이스판', kind='insert')
    shell = holes(shell, fl_pts, 3.4, 0, 4)
    for x_, y_ in lid_pts:
        put(b, 3, 10, (x_, y_, h + 3), (0, 0, -1), '인클로저 뚜껑 -> 본체', kind='insert')
    fanT = Pos(x0 + t, (y0 + y1) / 2, 75) * Rot(0, 90, 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            p_ = xf(fanT, (sx * 35.75, sy * 35.75, 15)); n_ = xd(fanT, (0, 0, -1))
            put(b, 3, 20, p_, n_, '보드 팬 -> 인클로저 옆벽 (안에서)', head='pan', kind='tap', note='Kobra 팬 나사')
            shell -= hole(2.5, 22, p_, n_, extra=0.5)
    pcb, comp, mb_holes, mb_con = lib.trigorilla_board()
    bw, bh = lib.MB_W, lib.MB_H
    shell += box(-bw / 2 - 10, bw / 2 + 10, y0 + t - 0.01, y0 + t + 3, 75 - bh / 2 - 8, 75 + bh / 2 + 8)   # 보드 마운트판 (뒷벽 일체)
    shell -= box(-3.5, 3.5, y0 + t - 0.5, y0 + t + 3.5, 4.5, 50)                    # V5.5 검토: 뒤 가운데 플랜지 나사 렌치 통로 (마운트판 아래 홈)
    T = Pos(0, y0 + t + 3 + 8, 75) * Rot(0, 0, 180) * Rot(90, 0, 0)
    for hx, hy in mb_holes:
        shell += T * (cyl(3.5, 8.01, hx, hy, -8) - cyl(1.25, 9, hx, hy, -8.5))      # 스탠드오프 Ø7 (뒷벽 일체, M3 셀프탭 Ø2.5)
        put(b, 3, 8, xf(T, (hx, hy, 1.6)), xd(T, (0, 0, -1)), '메인보드 -> 스탠드오프', kind='tap', note='Kobra 보드 나사')
    b.add('전장 인클로저 본체 = 구조 프레임 (PETG 3D프린트, 벽 8 mm, 보드 마운트판·스탠드오프 일체)', shell, MAKE, note='2~3분할 인쇄 후 볼트 결합. 앞벽은 컬럼 발 뒤에 닿음')
    ex, ey = -60, y1 - 30
    lid = rbox(x0, x1, y0, y1, h, h + 3, 6) - cyl(11.2, 10, ex, ey, h - 2)
    lid = holes(lid, lid_pts, 3.4, h, h + 3)
    for i in range(6):
        lid -= box(14 + i * 18, 20 + i * 18, y0 + 20, y1 - 20, h - 1, h + 4)
    glands = [(-105, y1 - 16), (-20, y1 - 16), (0, y1 - 16)]
    for gx, gy in glands:
        lid -= cyl(7.8, 10, gx, gy, h - 2)
    rib = rbox(x0 + t + 0.3, x1 - t - 0.3, y0 + t + 0.3, y1 - t - 0.3, h - 6, h, 3) - rbox(x0 + t + 4.3, x1 - t - 4.3, y0 + t + 4.3, y1 - t - 4.3, h - 7, h + 1, 2)
    rib += cyl(17, 8, ex, ey, h - 8) - cyl(11.2, 10, ex, ey, h - 9)
    rib += box(ex - 2, ex + 2, y0 + t + 2, y1 - t - 2, h - 6, h) - cyl(11.2, 10, ex, ey, h - 9)
    for gx, gy in glands:
        rib -= cyl(9.0, 10, gx, gy, h - 9)
    lid += rib
    b.add('인클로저 뚜껑 (3D프린트 PETG 3t + 안쪽 테두리 리브 4x6, 버섯 스위치 보스)', lid, MAKE,
          note='V5: 버섯 스위치를 손바닥으로 칠 때 뚜껑이 휘지 않게 안쪽 리브. 리브가 벽 안쪽에 끼워져 뚜껑 위치도 잡힘')
    b.add('비상정지 버섯 스위치 Ø22 1b(NC), 접점 10 A급 (구매, 24V 직접 차단)', Pos(ex, ey, h + 3) * lib.estop(), BUY,
          note='PSU 24V -> 비상정지 NC -> 보드 POWER. 접점 정격이 DC 24V 5 A 이상인지 확인 (회사재고 Omron A165E 는 미소 부하용이라 주전원 직접 차단 불가)')
    # 보드: 부품면이 앞(+y), 전원 단자가 위(뚜껑 쪽), 리본 커넥터(E-CON/X-CON)가 오른쪽(+x), USB가 왼쪽
    b.add(f'메인보드 Trigorilla Spe A (Kobra 보드 A, {bw:.0f}x{bh:.0f} 사진 축척 추정)', T * pcb, KOBRA,
          note='공개 3D 모델 없음. 커넥터 핀 피치로 사진 축척(0.145 mm/px)을 잡아 위치 재현. 오른쪽 위 구멍은 가정')
    b.add('보드 커넥터·방열판·부품 (사진 기준 배치)', T * comp, KOBRA)
    b.add('보드 팬 80x80 24V (Kobra)', Pos(x0 + t, (y0 + y1) / 2, 75) * Rot(0, 90, 0) * lib.fan80(), KOBRA)
    bush = Pos(112, y0 - 1.5, 30) * Rot(90, 0, 0) * Cylinder(10.1, 3) + Pos(112, y0 + t / 2, 30) * Rot(90, 0, 0) * Cylinder(7.7, t)
    bush -= Pos(112, y0 + 2, 30) * Rot(90, 0, 0) * Cylinder(4, t + 10)
    bush -= box(111.6, 112.4, y0 - 4, y0 + t + 1, 0, 60)                                # V5.4 PETG: 한쪽을 갈라 선을 옆에서 끼움
    b.add('24V 입력 부싱 (PETG 3D프린트, 한쪽 갈라 선 끼움, 뒷벽, PSU 24V 선)', bush, MAKE)
    gl = Part()
    for gx, gy in glands:
        g_ = cyl(10.1, 8, gx, gy, h + 3) + cyl(7.1, 10, gx, gy, h - 7) - cyl(4.0, 20, gx, gy, h - 8)
        gl += g_ - box(gx - 0.4, gx + 0.4, gy, gy + 11, h - 8, h + 12)               # 선 통과 Ø8 + 한쪽 갈라 끼움
    b.add('케이블 부싱 x3 (PETG 3D프린트, 한쪽 갈라 선 끼움, 안쪽 모서리 둥글게)', gl, MAKE)


def wheel_tip_relief(deck, A):
    """V5.5 검토: 아래 V휠 볼트(뒤집음) 끝이 휠 판 뒤로 3.4 mm 나옴 -> 캐리지 판에 Ø6 x 5 여유 구멍"""
    cy = A['col_y']
    for wx in (-1, 1):
        for wz in A['wheel_z']:
            deck -= Pos(wx * WHEEL_X, cy + 21.4, wz) * Rot(-90, 0, 0) * cyl(3.0, 5.0)
    return deck


def z_carriage(c, A):
    """캐리지 뒤쪽 Z 휠 판 + Kobra V휠 4개 + T8 너트 (직렬/5절 공통)"""
    cy = A['col_y']; dt = A['deck_t']; zx, zy = A['zscrew']
    wp = box(-42, 42, cy + 11.5, cy + 21.5, -20, 70)
    # V5.5 검토 (강도): 팔 모멘트가 휠 판 뿌리(캐리지 판과 L 이음)에 걸림 -> 모터 기둥 발판(x ±20)을 피해 바깥 두 쪽만 뒤로 6 두껍게 (10 -> 16)
    for sx in (-1, 1):
        wp += box(min(sx * 21, sx * 42), max(sx * 21, sx * 42), cy + 21.49, cy + 27.5, 0, 52)   # 윗끝 z 52 (J1 모터판 z 58 아래)
    for wx in (-1, 1):
        for wz in A['wheel_z']:
            wp -= Pos(wx * WHEEL_X, cy + 16, wz) * Rot(90, 0, 0) * Cylinder(2.6, 14)
            # V5.5 검토: 머리가 휠 판 뒤(+y)에 있으면 아래 휠(z -8)은 캐리지 판과 한 몸이라 볼트를 넣을 수도, 렌치를 댈 수도 없음
            # -> 볼트를 뒤집어 머리는 휠 바깥(-y, 열린 쪽), 나일론 너트는 휠 판 뒤 육각 포켓(맞변 8.1, 깊이 5.2)에 끼워 돌지 않게
            hexp = Pos(wx * WHEEL_X, cy + 21.5 - 5.2, wz) * Rot(-90, 0, 0) * Rot(0, 0, 30) * extrude(RegularPolygon(8.1 / math.sqrt(3), 6), 11.5)   # 두꺼워진 뒤쪽으로 열림
            wp -= hexp
            if wz < 0:                                                        # 아래 휠: 뒤가 캐리지 판이라 너트를 아래에서 밀어 넣는 홈 (맞변 8.1, 바닥까지)
                wp -= box(wx * WHEEL_X - 4.05, wx * WHEEL_X + 4.05, cy + 16.3, cy + 21.6, -21, wz)
            put(c, 5, 30, (wx * WHEEL_X, cy - 5.1, wz), (0, 1, 0), 'V휠 축 (휠 + 스페이서/편심너트 + 휠 판, 너트는 판 뒤 육각 포켓)', nut=(21.6, True), kind='nut',
                note='머리 쪽(휠 바깥)에서 육각렌치로 조임. 나일론 너트는 휠 판 뒤 육각 포켓에 미리 끼움')
    for sx in (-1, 1):                                                       # V5.4 휠 판 - 캐리지 판 이음 삼각 리브 (L자 안쪽 모서리), x -40 / -27
        wp += lib.gusset_x(-33.5 + sx * 6.5 - 2, -33.5 + sx * 6.5 + 2, cy + 21.4, cy + 33.5, 0.0, 14)   # 왼쪽(-x)만 2개: +x 쪽은 T8 너트 나사. V5.5 검토: 리브는 V5.4 그대로 (팔 모멘트가 걸리는 L 이음)
    c.add('Z 휠 판 (PETG 3D프린트 10t)', wp, MAKE, note='캐리지 판과 한 몸 L자로 출력 (옆으로 눕혀서). 따로 뽑으면 M4 x4 + 인서트로 결합')
    for wx in (-1, 1):
        for wz in A['wheel_z']:
            c.add('POM V휠 + 625 베어링 (Kobra 재사용)', Pos(wx * WHEEL_X, cy, wz) * pom_wheel(), KOBRA,
                  note='한쪽 2개는 Kobra 편심너트로 예압')
            c.add('휠 스페이서 / 편심너트 (Kobra 재사용)', Pos(wx * WHEEL_X, cy + 8.3, wz) * Rot(90, 0, 0) * (cyl(4, 6.4, z=-3.2) - cyl(2.5, 8, z=-4)), KOBRA)
    c.add('T8 안티백래시 너트 (Kobra)', Pos(zx, zy, -dt) * lib.t8_nut(), KOBRA,
          note='M3 x2 (피치 16 가정, 실측) 구멍은 Ø4.2로 크게: 리드스크루 흔들림을 너트가 따라가도록 살짝 풀어 둔 채 위아래 왕복 후 조임')
    for sx in (-1, 1):
        put(c, 3, 20, (zx + sx * T8_PITCH / 2, zy, 0), (0, 0, -1), 'T8 너트 -> 캐리지 판 (위에서, 너트 플랜지에 셀프탭)', kind='tap',
            note='판 구멍은 Ø4.2 여유: 살짝 풀고 Z 왕복으로 너트 자리 잡은 뒤 조임')


J2_STOPS = ((38.0, 180 - 10.4), (31.0, 180 + 6.7))   # V5.4 J2 하드스톱 우레탄 스토퍼 (반경, 각): 각각 J2 약 +153 / -153 에서 도그가 닿음. 음(-)쪽은 원점 스위치를 피해 안쪽 반경 31
T8_PITCH = 16.0      # T8 너트 플랜지 Ø22 의 M3 구멍 피치 (가정, 실측). V5 까지 20 이었는데 플랜지 밖으로 나가 16 으로

ZSW_ZO, ZSW_YO, ZSW_XO = 83.6, 16.2, -4.5   # Z 원점 스위치 모듈 원점 (zc_max 기준 z, 기둥 앞면 cy 기준 y, x). V5.5: 레버 끝이 위로 (사용자 지적)
ZSW_ROT = Rot(0, 90, 0) * Rot(0, 0, 180)    # 모듈 x(레버 끝 방향)->+z, y->-y, z(부품면)->+x
ZDOG_TOP = 86.6                             # 도그 기둥 윗면 (캐리지 좌표). 휠 판 윗면 = 70. V5.5: 79 -> 86.6 (스위치를 뒤집고 높이는 그대로)


def z_dog(cy):
    """Z 원점 도그 기둥: x -4..4, 레버 쪽 면(+y) = 스위치 몸체 면에서 1 mm 앞 (V5.5: 레버 끝이 위).
    올라가며 모따기 3 mm가 기울어진 레버 면을 타고 +y(몸체 쪽)로 밈: 위 스토퍼(+4.25)에서 레버 끝 약 2 mm 눌림"""
    yf = cy + ZSW_YO + 0.8
    d = box(-4, 4, cy + 11.5, yf, 70, ZDOG_TOP)
    return d - Pos(0, yf, ZDOG_TOP) * Rot(45, 0, 0) * box(-5, 5, -2.13, 2.13, -2.13, 2.13)

def base4(P, A, zc_min, zc_max):
    """베이스판 + Kobra 프로파일 컬럼 + Z 구동 + 인클로저 (직렬/5절 공통)"""
    cy = A['col_y']; zx, zy = A['zscrew']
    base = Body('base')
    H = P['col_h'] = zc_max + 70 + 4 + 17                     # 휠 판 윗면 + 스톱 여유 4 + 스토퍼 17
    x0, x1 = P['base_x']; y0, y1 = P['base_y']; t = P['base_t']
    plate = rbox(x0, x1, y0, y1, -t, 0, 8)
    gb = [(sx * 105, yy) for sx in (-1, 1) for yy in (y0 + 40, (y0 + y1) / 2, y1 - 15)]   # 바닥판 체결 M5 x6 (V5.2: x 120 -> 105, 인클로저 플랜지 피함)
    plate = holes(plate, gb, 5.5, -t, 0)
    gt_ = C['gplate_t']
    for x_, y_ in gb:
        put(base, 5, 20, (x_, y_, 0), (0, 0, -1), '베이스판 -> 바닥판 (Kobra 베드 알루판)', nut=t + gt_, kind='nut')
    ftb = [(sx * 33, yy) for sx in (-1, 1) for yy in (cy - 17, cy + 5)]                   # 컬럼 발 -> 베이스판·바닥판 M5 x4 (아래에서, 발 인서트)
    for x_, y_ in ftb:
        put(base, 5, 25, (x_, y_, -t - gt_), (0, 0, 1), '컬럼 발 -> 베이스판 + 바닥판 (아래에서)', kind='insert')
    plate = holes(plate, ftb, 5.5, -t, 0)
    encf = [(x, yy) for x in (-90, 0, 90) for yy in (P['enc_y'][0] + 11, P['enc_y'][1] - 11)] + \
           [(xx, (P['enc_y'][0] + P['enc_y'][1]) / 2) for xx in (P['enc_x'][0] + 11, P['enc_x'][1] - 11)]
    plate = holes(plate, encf, 4.0, -8, 0)                                                # 인클로저 플랜지 M3 인서트
    dd = C['zprof_d'] - 20.0; pn = '2040' if dd == 0 else '4040'
    foot = sbox(-45, 45, P['enc_y'][1], cy + 10, 0, 60, 6, 2) - box(-20.2, 20.2, cy - 10.2 - dd, cy + 10.2, 10, 61)
    for bx in (-32.0, -12.0):                                 # 아래 스토퍼 받침 (V5.2: 발과 한 몸 출력, 따로 놓여 있던 것)
        zb_ = zc_min - 20 - 4 - 17
        foot += holes(box(bx - 8, bx + 8, cy + 10 - 0.01, cy + 24, 0, zb_), [(bx, cy + 17)], 4.2, zb_ - 10, zb_)
    foot = holes(foot, ftb, 6.4, 0, 19)                                                   # M5 열압입 인서트 (아래, V5.5 M5x30 -> 볼트 끝 여유 포함 깊이 19)
    for sx in (-1, 1):                                                                    # 프로파일 -> 발: 옆(±x)에서 M5x20 + 스프링너트 x4
        for zz in (25.0, 48.0):                                                           # V5.5: M5x10 -> x20 (구매 길이 통일), 머리 자리를 10 바깥으로 -> 끝 위치 같음
            p_ = (sx * 36.0, cy, zz); n_ = (-sx, 0, 0)
            foot -= hole(5.5, 16.0, p_, n_) + cbore(9.5, 0, p_, n_, out=25)
            put(base, 5, 20, p_, n_, '컬럼 발 -> Z 기둥 프로파일 (20프레임 M5 스프링너트)', nut=18.5, kind='nut', note='너트 = 쉬멕스 20프레임 M5 스프링너트 20011-0520 (프로파일 옆 홈에 미리 넣어 둠)')
    base.add('컬럼 발 + 아래 스토퍼 받침 (PETG 3D프린트 한 몸)', foot, MAKE, note='아래에서 M5x30 x4 (발 인서트), 옆에서 M5x20 + 스프링너트 x4로 프로파일 고정')
    prof = box(-20, 20, cy - 10 - dd, cy + 10, 10, H)
    for sx in (-1, 1):
        for sy_ in ((0,) if dd == 0 else (0, -20)):
            prof -= box(min(sx * 13.0, sx * 23), max(sx * 13.0, sx * 23), cy + sy_ - 5.5, cy + sy_ + 5.5, 9, H + 1)   # 옆 V홈 + 안쪽 T너트 공간 (근사, 깊이 7)
    for gx in (-10, 10):
        for yf in (cy + 10, cy - 10 - dd):
            prof -= box(gx - 3, gx + 3, yf - 3, yf + 3, 9, H + 1)
        for yc in ((cy,) if dd == 0 else (cy, cy - 20)):
            prof -= cyl(2.1, H, gx, yc, 9)                                                # 셀 가운데 구멍 Ø4.2 (M5 탭)
    base.add(f'Z 기둥: Kobra Z축 세로 기둥 알루 V슬롯 프로파일 ({pn} 추정, {H - 10:.0f} mm로 절단, 재사용)', prof, KOBRA,
             note='단면은 공개 자료 없음. 2040/4040 모두 휠이 타는 두 면 간격 40이라 캐리지 동일, 4040이면 params zprof_d=40')
    # Z 원점 = Kobra 리밋 스위치 모듈 (남는 4번째, 사용자 2026-12-09). PCB 세로(YZ면).
    # V5.5 (사용자 2026-12-10 "리밋센서가 반대로 된 것 아닌가, 센서 발에 걸릴 것 같다"): V5.2~V5.5 는 레버 끝이 아래(다가오는 도그 쪽)를
    # 향해 도그가 레버 끝을 정면으로 밀어 올림 -> 끝이 걸리거나 레버가 휠 수 있음. 모듈을 뒤집어 경첩이 아래, 레버 끝이 위.
    # 올라오는 도그의 모따기가 기울어진 레버 면을 타고 몸체 쪽(+y)으로 밀고, 더 올라가도 레버를 끝 방향으로 끌 뿐이라 걸리지 않음.
    zo, yo, xo = zc_max + ZSW_ZO, cy + ZSW_YO, ZSW_XO
    zsw = Pos(xo, yo, zo) * ZSW_ROT * lib.limit_switch_k2()
    cap = sbox(-36, 36, cy - 10 - dd, cy + 46, H, H + 14, 5, 2)
    cap = holes(cap, [(sx * 30, cy + 16) for sx in (-1, 1)], 4.2, H, H + 14)   # 스토퍼 M5 탭
    cap -= box(xo - 0.5, xo + 8.6, yo - 5.5, yo + 26, H - 1, zo + 15.5)         # 모듈 윗부분(레버 끝·XH 커넥터) + 도그 기둥 끝이 들어가는 홈
    tab = box(xo - 4, xo, yo + 12, yo + 26, zo - 5, H + 0.01)                    # 모듈 받침 탭 (캡과 일체, PCB 뒷면 쪽 -x)
    cap += tab
    cap -= switch_fix(base, Pos(xo, yo, zo) * ZSW_ROT, False, 'Z 원점 스위치 -> 윗캡 탭', depth=4.0, access=40.0)
    cap = holes(cap, [(gx, cy) for gx in (-10, 10)], 5.5, H, H + 14)
    for gx in (-10, 10):
        put(base, 5, 20, (gx, cy, H + 14), (0, 0, -1), '컬럼 윗캡 -> 프로파일 끝 가운데 구멍 (탭)', kind='thread')
    base.add('컬럼 윗캡 (PETG 3D프린트)', cap, MAKE, note='프로파일 끝 가운데 구멍에 M5 x2 (Ø4.2 구멍에 M5 탭)')
    for sx in (-1, 1):
        base.add('우레탄 스토퍼 C-USLH10 (Z 상단, 회사재고)', Pos(sx * 30, cy + 16, H) * Rot(180, 0, 0) * lib.stopper_c_uslh10(), STOCK)
    for bx in (-32.0, -12.0):                                 # 아래 스토퍼 (Z 모터를 피해 왼쪽)
        zb_ = zc_min - 20 - 4 - 17
        base.add('우레탄 스토퍼 C-USLH10 (Z 하단, 회사재고)', Pos(bx, cy + 17, zb_) * lib.stopper_c_uslh10(), STOCK)
    base.add('Z 원점 스위치 (Kobra 리밋 스위치 모듈 #4, 윗캡 탭에 세로로 M2.5 x2 셀프탭, 레버 끝이 위)', zsw, KOBRA,
             note='캐리지 도그 기둥의 모따기가 레버 끝을 옆으로 밀어 누름 (캠). 일반 리밋 포트 Z-MAX 쪽 사용')
    mf = C['zmotor_face']
    # V5.4 (사용자 사진 지적: 금속판 시절 모양 그대로): 윗판·다리·발판을 한 단면(XZ)으로 그려 밀어냄 -> 이음부 R5, 바깥 모서리 R4,
    # 다리 6t (5 -> 6), 다리 바깥 리브 (발판-다리 삼각 리브 4개). 윗판·다리 폭이 같아 둥근 판이 각진 다리 위에 얹힌 모양이 없어짐
    sec = [(zx - 40, 0), (zx - 22, 0), (zx - 22, mf), (zx + 22, mf), (zx + 22, 0), (zx + 40, 0), (zx + 40, 5), (zx + 28, 5),
           (zx + 28, mf + 6), (zx - 28, mf + 6), (zx - 28, 5), (zx - 40, 5)]
    zb = lib.xz_prism(sec, [1.5, 0, 0, 0, 0, 1.5, 1.5, 5, 4, 4, 5, 1.5], zy - 22, zy + 22)
    for sx in (-1, 1):
        for gy in (zy - 22, zy - 2.5, zy + 18):
            zb += lib.gusset_y(gy, gy + 4, zx + sx * 27.9, zx + sx * 39, 4.9, 24)
    zb -= box(zx - 41, zx - 27.9, zy - 23, zy - 8.5, -1, 30)                         # -x 쪽 발판 뒤 홈: 컬럼 발 아래 스토퍼 받침 자리
    zb -= cyl(11.5, 10, zx, zy, mf - 2)
    zb = holes(zb, [(zx + sx * 15.5, zy + sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, mf, mf + 6)
    zf = [(zx + sx * 34, zy + dy) for sx in (-1, 1) for dy in (-6.0, 10.0)]          # y -6 / +10: 컬럼 발 아래 스토퍼 받침(-x 쪽)을 피함
    zb = holes(zb, zf, 3.4, 0, 5)
    plate = holes(plate, zf, 4.0, -8, 0)
    for x_, y_ in zf:
        put(base, 3, 10, (x_, y_, 5), (0, 0, -1), 'Z 모터 브래킷 발판 -> 베이스판', kind='insert')
    for sx in (-1, 1):
        for sy in (-1, 1):
            put(base, 3, 10, (zx + sx * 15.5, zy + sy * 15.5, mf + 6), (0, 0, -1), 'Z 모터 -> 브래킷 (위에서)', kind='thread')
    base.add('Z 모터 브래킷 (PETG 3D프린트)', zb, MAKE)
    base.add('Z 모터 (Kobra Z모터 #3, 축 위)', Pos(zx, zy, mf) * lib.nema17_kobra(), KOBRA)
    cz = mf + 12
    base.add('강성 커플러 5-5 (Kobra Z축 순정)', cyl(9, 25, zx, zy, cz) - cyl(2.5, 27, zx, zy, cz - 1), KOBRA,
             note='모터축 Ø5 + 리드스크루 원래 끝의 Ø5 저널. 커플러가 5-5라 리드스크루는 원래 아래 끝(Ø5 가공부)을 살려서 자름')
    ls0, ls1 = cz + 25, H - 15
    lsc = cyl(2.5, 12.5, zx, zy, cz + 12.5) + cyl(4, ls1 - ls0, zx, zy, ls0)
    base.add(f'T8x8 리드스크루 (Kobra, 아래 Ø5 저널 포함 {ls1 - cz - 12.5:.0f}mm로 절단, 윗끝 자유)', lsc, KOBRA,
             note='윗끝 베어링 없음 (의도): 아래 강성 커플러 + 캐리지 너트 2점 지지. 위 베어링을 더하면 과구속으로 걸림. 자른 끝은 모따기')
    base.add('베이스판 (PETG 3D프린트 10t)', plate, MAKE,
             note=f'{x1 - x0:.0f}x{y1 - y0:.0f}: 베드 {max(x1 - x0, y1 - y0):.0f} mm 이상이면 한 장, 작으면 2분할 + 겹침 이음. 바닥판에 M5 x6 (너트 아래)')
    enclosure4(base, P)
    # 단독형 바닥판: Kobra 베드 알루판 3t 430x430 1장 (재사용, 약 1.5 kg) = 넓은 발판 + 밸러스트. 뒤쪽에 Kobra PSU를 세워 고정
    gy0, gy1 = P['gplate_y']; gt = C['gplate_t']; zt = -t
    pl, pt, ph = C['psu']; py1 = P['enc_y'][0] - 9.5; py0 = py1 - pt   # V5: 앞 립 1.5 -> 3.5 (베이스판 뒤끝까지)   # 베이스판 뒤끝(인클로저 -6) 밖
    pyc = (py0 + py1) / 2
    psu_b = [(sx * (pl / 2 - 30), pyc + sy * 12.5) for sx in (-1, 1) for sy in (-1, 1)]     # PSU 아랫면 M4 x4 (lib.kobra_psu 가정 위치)
    ix = pl / 2 + 48                                                    # V5 사진 실측: 플랜지 61 폭 -> 커버와 2 mm 여유
    iz = zt + 33
    hb = [(ix + sx * 28, pyc) for sx in (-1, 1)]                        # 커버+홀더 -> 바닥판 M4 x2
    gp = box(-C['gplate'] / 2, C['gplate'] / 2, gy0, gy1, zt - gt, zt)
    gp = holes(gp, gb + ftb, 5.5, zt - gt - 1, zt + 1)
    gp = holes(gp, psu_b + hb, 4.5, zt - gt - 1, zt + 1)
    corners = [(sx * 195, yy) for sx in (-1, 1) for yy in (gy0 + 20, gy1 - 20)]
    gp = holes(gp, corners, lib.KFOOT['screw'] + 0.5, zt - gt - 1, zt + 1)
    base.add('바닥판: Kobra 베드 알루판 3t 430x430 (재사용, 1장)', gp, KOBRA,
             note='넘어짐 방지용 넓은 발판 + 밸러스트. 원래 베드 구멍 그대로 + 드릴: Ø5.5 x10 (베이스판 6, 컬럼 발 4), Ø4.5 x6 (PSU 4, 커버·홀더 2). 모서리 Ø4.5 x4 = Kobra 바닥 발 M4x25 볼트 (V5.5 실측)')
    # V5.4: TPU 발 (TPU 프린터 없음) -> Kobra 2 Max 원래 바닥 발 4개 재사용 (사용자 2026-12-09). V5.5: 사용자 실측 치수, 발 원래 M4x25 볼트 + 위에서 너트
    for cx_, cy_ in corners:
        kf = lib.KFOOT
        base.add('바닥 발 (Kobra 2 Max 원래 발 재사용, 실측 Ø19.4/Ø17 x 19.6, M4x25 볼트 관통)', Pos(cx_, cy_, zt - gt) * lib.kobra_foot(), KOBRA,
                 note='원래 프린터 바닥에서 뺀 발과 볼트 (사용자 실측 2026-12-10). 볼트를 발 바닥에서 넣어 바닥판 모서리 Ø4.5 를 지나 위에서 M4 너트')
        zh = zt - gt - kf['h'] + kf['cb_h']                                     # 볼트 머리 아랫면 (발 바닥 자리 바닥)
        put(base, 4, kf['bolt_L'], (cx_, cy_, zh), (0, 0, 1), '바닥 발 -> 바닥판 모서리 (발 아래에서, 위에서 너트)',
            nut=(zt - zh, False), kind='nut', keep=True, nut_src='구매', note='Kobra 발 원래 볼트 M4x25 (사용자 실측)')
    psu = Pos(0, pyc, zt) * lib.kobra_psu()
    base.add('Kobra PSU 24V 500W (재사용, 세워서 고정, 213.9x113x50)', psu, KOBRA,
             note='치수 = Anycubic 스토어 Kobra 2 Max 전원 부품. 사진: Chengliang P500W24V 24V 21A, 선이 +x 끝에서 바로 나옴 (단자대 노출 없음). 팬·M4 구멍 위치는 가정 -> 실물 구멍에 맞춰 바닥판 드릴')
    for x_, y_ in psu_b:
        put(base, 4, 10, (x_, y_, zt - gt), (0, 0, 1), 'PSU 아랫면 -> 바닥판 (아래에서)', kind='thread', note='PSU 원래 고정 나사')
    br = Part()
    for sx in (-1, 1):
        bx_ = sx * (pl / 2 - 40)
        # V5.4: 앞쪽 립(PSU 앞)은 바닥이 없어 뒤판과 이어지지 않은 채 떠 있었음 -> 없앰. 세운 판 + 뒤 발판 + 삼각 리브 (PSU 는 아랫면 M4 x4 로 고정)
        br += box(bx_ - 12, bx_ + 12, py0 - 10.2, py0 - 5.9, zt, zt + 4)                  # 뒤 발판 (바닥판 뒤끝까지)
        br += box(bx_ - 12, bx_ + 12, py0 - 6, py0, zt, zt + 60)
        for gx in (bx_ - 12, bx_ + 8):                                    # V5.4 세운 판 뒤 삼각 리브 x2 (바닥판 뒤끝 안쪽)
            br += lib.gusset_x(gx, gx + 4, py0 - 5.9, py0 - 10.2, zt + 3.9, 26)
        br -= Pos(bx_, py0 - 3, zt + 45) * Rot(90, 0, 0) * Cylinder(2.25, 8)
        put(base, 4, 8, (bx_, py0 - 6, zt + 45), (0, 1, 0), 'PSU 받침 브래킷 -> PSU 뒷면', kind='thread')
    base.add('PSU 받침 브래킷 x2 (PETG 3D프린트, PSU 뒷면에 M4 x1씩)', br, MAKE, note='V5.2: PSU 는 아랫면 M4 x4 로 바닥판에 고정, 브래킷은 세운 PSU 흔들림 방지')
    cov = box(pl / 2 - 22, pl / 2 + 12, py0 - 6, py1 + 3.5, zt, zt + ph + 4) - box(pl / 2 - 22.01, pl / 2 + 4, py0, py1, zt - 1, zt + ph)
    cov -= Pos(pl / 2 + 6, py0 - 6.5, zt + 45) * Rot(90, 0, 0) * Cylinder(5, 4)
    hold = box(ix - 34, ix + 34, py0 - 4, py0, zt, zt + 62) - box(ix - 23.25, ix + 23.25, py0 - 5, py0 + 1, iz - 14.25, iz + 14.25)
    hold += box(ix - 34, ix + 34, py0 - 4, py1, zt, zt + 4)
    hold += box(pl / 2 + 11.99, ix - 33.99, py0 - 4, py1, zt, zt + 4)                       # V5.2: 커버와 홀더를 한 몸으로 (커버는 따로 고정 수단이 없었음)
    for sx in (-1, 1):
        hold -= Pos(ix + sx * 26.75, py0 - 2, iz) * Rot(90, 0, 0) * Cylinder(1.7, 8)
        put(base, 3, 10, (ix + sx * 26.75, py0 - 6.5, iz), (0, 1, 0), 'AC 인렛 플랜지 -> 홀더', nut=6.5, kind='nut')
    hold = holes(hold, hb, 4.5, zt, zt + 4)
    for x_, y_ in hb:
        put(base, 4, 10, (x_, y_, zt + 4), (0, 0, -1), '커버·AC 홀더 -> 바닥판', nut=4 + gt, kind='nut')
    base.add('PSU 선 출구 커버 + AC 인렛 홀더 (PETG 3D프린트 한 몸, 끝면 선·링 단자 감전 방지 - 필수)', cov + hold, MAKE,
             note='V5: 사진 실측 모듈에 맞춤. 모듈은 뒤에서 끼우고 양 귀를 M3x10 + 너트 x2. 바닥판에 M4x10 + 너트 x2')
    base.add('AC 인렛 + 스위치 + 퓨즈 모듈 (Kobra 재사용, 사진 실측 61x30, 뒤 박스 43 + 링 단자 선)', Pos(ix, py0 - 4, iz) * Rot(0, 0, 180) * lib.ac_inlet_k2(), KOBRA,
             note='Kobra 원래 220V 인렛/스위치/퓨즈. 전원 코드는 뒤로. 링 단자 L/N/PE 선은 PSU 선 출구 커버 안으로 (PE는 바닥판 접지 볼트에도)')
    return base, H


def home_T(jx, jy, ang, r=52.0, z=0.0):
    return Pos(jx + r * math.cos(math.radians(ang)), jy + r * math.sin(math.radians(ang)), z) * Rot(0, 0, ang + 180)


def home_switch(jx, jy, ang, r=52.0, z=0.0, lever_neg=False):
    """관절 원점 스위치 (사진 실측 Kobra 리밋 스위치 모듈). 관절축 (jx,jy) 에서 반경 r, 각도 ang, 레버 끝이 축 쪽.
    레버는 스톱 핑거가 다가오는 쪽에 둠: 각도가 커지며 누르면 lever_neg=False, 작아지며 누르면 True"""
    s = lib.limit_switch_k2()
    if lever_neg:
        s = mirror(s, Plane.XZ)
    return Pos(jx + r * math.cos(math.radians(ang)), jy + r * math.sin(math.radians(ang)), z) * Rot(0, 0, ang + 180) * s


def home_switch_clear(jx, jy, ang, r=52.0, z=0.0, lever_neg=False):
    """원점 스위치 모듈 둘레 1 mm 여유 공간 (주변 출력물에서 빼기용)"""
    y0, y1 = (-3.0, 25.7) if lever_neg else (-25.7, 3.0)
    return Pos(jx + r * math.cos(math.radians(ang)), jy + r * math.sin(math.radians(ang)), z) * Rot(0, 0, ang + 180) * box(-8.5, 15.4, y0, y1, -0.5, 9)


# ---------------------------------------------------------------- V5 헤드 어댑터 보드 고정
AB_STAND = 11.0       # 스탠드오프 높이: 보드 뒷면 리본 헤더 몸체(9) + 여유 2


def buck_fix(c, deck, at, use='강압 모듈 -> 캐리지 판 아랫면'):
    """강압 모듈 (lib.buck_module, 부품면 아래로 판 아랫면에 붙임) M3x10 렌치볼트 x2 (아래에서, 판에 직접 탭). 반환 = 구멍 뚫은 판"""
    x0, y0, zb = at
    T = Pos(x0, y0, zb) * Rot(180, 0, 0)
    for hx, hy in lib.BUCK_HOLES[:2]:
        p = xf(T, (hx, hy, 1.6)); n = xd(T, (0, 0, -1))
        put(c, 3, 8, p, n, use, head='pan', kind='tap')
        deck -= hole(2.5, 11.5, p, n, extra=0.5)                                  # V5.5: M3x10 렌치볼트 직접 탭 (판 1.6 + 8.4)
    c.add('강압 모듈 24V->6.8V 5A (구매, 서보 전원)', T * lib.buck_module(), BUY)
    return deck


def adapter_mount(c, deck, dt, x0=-27.0, y1=42.7):
    """헤드 어댑터 보드 (사진 실측 형상)를 캐리지 판 아래에 부품면이 아래로 오게 달기.
    판 아랫면에 Ø8 스탠드오프 2개 (판 일체, M3 인서트), 보드를 아래에서 M3x6 x2. 리본은 +x 쪽 옆에서 꽂음."""
    pcb, comp = lib.adapter_board_k2max()
    T = Pos(x0, y1, -dt - AB_STAND) * Rot(180, 0, 0)               # 보드 y -> -y (y1 - y), 부품면 아래
    c.add('프린트헤드 어댑터 보드 PrintHead_V1.0.1 (Kobra, E-CON 리본 끝 -> 끝단 케이블, 사진 실측)', T * pcb, KOBRA,
          note='M3 x2로 캐리지 판 아래 스탠드오프에 (아래에서). 외형·구멍은 사진 측정 ±1 mm')
    c.add('어댑터 보드 커넥터·리본 헤더 (사진 실측)', T * comp, KOBRA)
    for hx, hy in lib.AB_HOLES:
        x, y = x0 + hx, y1 - hy
        deck += cyl(4, AB_STAND + 0.01, x, y, -dt - AB_STAND)
        deck -= cyl(2.0, 8, x, y, -dt - AB_STAND - 0.01)            # M3 인서트
        put(c, 3, 6, (x, y, -dt - AB_STAND - 1.6), (0, 0, 1), '어댑터 보드 -> 스탠드오프 (아래에서)', kind='insert')
    return deck


# ---------------------------------------------------------------- V5 손목 + 그리퍼
def tip_wrist5(body, x, link_bottom, z_cb, Lw=16):
    """손목: C자 브래킷 (링크 아래에 위에서 M3 x4) + Kobra X모터 (축 아래) + 원점 스위치 (브래킷 탭 아래). 반환 (그리퍼 원점 z, 도그 윗면 z)
    z_cb = 링크 끝 보스의 볼트 머리 자리 바닥 z, Lw = 그 볼트 길이"""
    br, face = wrist_bracket(link_bottom)
    swT = Pos(x + 36, 0, face - 6) * Rot(0, 0, 180) * Rot(180, 0, 0)
    br = Pos(x, 0, 0) * br - switch_fix(body, swT, False, '손목 원점 스위치 -> 브래킷 탭 (아래에서)', depth=5.0)
    body.add('손목 C브래킷 (PETG 3D프린트, 옆면이 바닥으로 출력, 윗판 M3 인서트 x4)', br, MAKE,
             note='모터는 열린 옆(±y)으로 밀어 넣고 아래에서 M3 x4. 링크 끝 보스 위에서 M3 x4로 윗판 인서트에')
    body.add('손목 모터 (Kobra X모터) 직결', Pos(x, 0, face) * Rot(180, 0, 0) * lib.nema17_kobra(), KOBRA)
    body.add('손목 원점 스위치 (Kobra 리밋 스위치 #3, 브래킷 탭 아래 M2.5 x2)', swT * lib.limit_switch_k2(), KOBRA)
    for bx, by in WR_BOLT:
        put(body, 3, Lw, (x + bx, by, z_cb), (0, 0, -1), '링크 끝 -> 손목 브래킷 윗판', kind='insert')
    for sx in (-1, 1):
        for sy in (-1, 1):
            put(body, 3, 10, (x + sx * 15.5, sy * 15.5, face - 6), (0, 0, 1), '손목 모터 -> 브래킷 아랫판', kind='thread')
    return face - 10, face - 16


def wrist_bolt_holes(shape, x, z_top, z_cb, z_bot):
    """링크 끝 보스에 손목 브래킷 볼트 구멍 (위에서 M3, 카운터보어 Ø6.5 를 z_cb 까지)"""
    for bx, by in WR_BOLT:
        shape -= cyl(1.7, z_top - z_bot + 2, x + bx, by, z_bot - 1) + cyl(3.25, z_top - z_cb + 1, x + bx, by, z_cb)
    return shape


def build_tool5(hub_top, dog_z):
    parts, ztip = gripper_v5()
    tool = Body('tool'); jl = Body('jawL'); jr = Body('jawR'); B = dict(tool=tool, jawL=jl, jawR=jr)
    for k, (shp, tag, which) in parts.items():
        B[which].add(k, Pos(0, 0, hub_top) * shp, tag)
    from gripper_v5 import FAST
    for d, L, p_, n_, use, tag, head, nut, kind, which in FAST:
        put(B[which], d, L, (p_[0], p_[1], p_[2] + hub_top), n_, use, tag=tag, head=head, nut=nut, kind=kind)
    dog = box(12.5, 25, -3, 3, dog_z - 3, dog_z)
    tool.add('손목 원점 도그 (허브 옆 반경 25까지, 3t, 프레임과 일체 출력)', dog, MAKE)
    return [tool, jl, jr], hub_top + ztip


# ---------------------------------------------------------------- 직렬 V4
def serial4():
    FS.reset()
    P = params()
    L1, L2 = S['L1'], S['L2']
    cy = S['col_y']; dt = S['deck_t']; Lb = S['bolt_L']
    zx, zy = S['zscrew']
    # ---- 수직 배치 (캐리지 기준 z, 판 윗면 = 0)
    a0, a1 = S['l1_z']                          # 링크1 팔 20..57
    # ---------------- 캐리지
    c = Body('carriage')
    deck = rbox(-45, 45, cy + 21.5, S['deck_front'], -dt, 0, 6)              # 뒤쪽은 휠 판에 붙음
    deck -= cyl(6.1, dt + 2, 0, 0, -dt - 1) + cyl(10, 3.01, 0, 0, -dt - 0.01)   # 볼트 구멍 + 머리 자리
    deck -= cyl(5, dt + 2, zx, zy, -dt - 1)                                  # 리드스크루 통과
    deck = holes(deck, [(zx - T8_PITCH / 2, zy), (zx + T8_PITCH / 2, zy)], 4.2, -dt, 0)          # T8 너트 M3 x2, 여유 구멍 (너트 자리맞춤)
    deck = holes(deck, [(S['stop_r'] * math.cos(math.radians(a)), S['stop_r'] * math.sin(math.radians(a))) for a in S['stops_1']], 4.2, -dt, 0)
    deck = adapter_mount(c, deck, dt, y1=42.7)
    deck = buck_fix(c, deck, (-15, -38, -dt))
    thr, stack_top = joint_stack(c, 0.0, 0.0, Lb[0], STOCK)
    clamp0 = thr + 1.6                                       # 모터축 끝 > 볼트 나사 끝
    face1 = clamp0 + 24.0 - 1.0                              # 모터 장착면 (축 22 + 파일럿 2, 축 끝 = clamp0 - 1 위)
    hub_top1 = face1 - 7.0
    jp = S['j1_post']
    foot1 = (-20, 20, S['col_y'] + 21.5, jp[1] + 10)
    deck = post_foot_fix(c, deck, foot_points(foot1), 'J1')
    deck -= switch_fix(c, home_T(0, 0, S['home_1']), False, 'J1 원점 스위치 -> 캐리지 판')
    c.add('캐리지 판 (PETG 3D프린트 15t, 관절 보스 + 보드 스탠드오프 일체)', wheel_tip_relief(deck, S), MAKE, note='M5 스토퍼는 열압입 인서트 또는 너트 매립')
    z_carriage(c, S)
    c.add('J1 모터 기둥 + 발판 (PETG 3D프린트, 캐리지 판에 위에서 M3 x4)', motor_post(jp, 0.0, face1, foot=foot1) - home_switch_clear(0, 0, S['home_1']), MAKE,
          note='발판 나사는 위에서 (모터판을 얹기 전). 캐리지 판에 M3 인서트 x4')
    c.add('J1 모터판 (PETG 3D프린트 6t, 모터를 작업대에서 먼저 달고 기둥에 M3 x4)', motor_plate(jp, (0, 0), face1 - 6, face1), MAKE)
    plate_fix(c, post_bolts(*jp), [(0, 0)], face1 - 6, face1, 'J1')
    c.add('J1 모터 (Kobra Z모터 #1, 축 아래)', Pos(0, 0, face1) * Rot(180, 0, 0) * lib.nema17_kobra(), KOBRA)
    for a in S['stops_1']:
        c.add('우레탄 스토퍼 C-USLH10 (J1 하드스톱, 회사재고)',
              Pos(S['stop_r'] * math.cos(math.radians(a)), S['stop_r'] * math.sin(math.radians(a)), 0) * lib.stopper_c_uslh10(), STOCK)
    c.add('J1 원점 스위치 (Kobra 리밋 스위치 모듈, 레버가 안쪽, 캐리지 판에 M2.5 x2 셀프탭)', home_switch(0, 0, S['home_1']), KOBRA)
    c.add('Z 원점 도그 기둥 (휠 판 위 모따기 기둥, 휠 판과 일체 출력)', z_dog(cy), MAKE)
    # ---------------- 링크1
    l1 = Body('link1')
    hub, cap1, zc1 = hub_with_bearings(0.0, hub_top1, clamp0)
    arm = box_link(20, L1, S['l1_w'], a0, a1, S['l1_wall'])
    dz, dx0, dxe = S['l1_deep']
    arm += box_link(dx0, L1 - dxe, S['l1_w'], dz, a1, S['l1_wall'])          # 처짐 개선: 가운데 구간을 아래로 깊게
    arm += cyl(26, a1 - a0, L1, 0, a0)                       # 팔꿈치 보스
    arm += box(26, 41, -6, 6, 4, a0)                         # J1 스톱 핑거
    arm -= cyl(6.1, 13, L1, 0, a1 - 12.5) + cyl(10, a1 - 12 - a0 + 0.01, L1, 0, a0 - 0.01)   # J2 볼트 구멍 + 머리 자리(아래)
    arm -= cyl(14, a1, 0, 0, -1)                             # 허브 자리
    for r_, a_ in J2_STOPS:                                  # V5.4 J2 스토퍼 M5 탭 보스 (박스 속, 윗면 6 + 보스 6)
        sx_, sy_ = L1 + r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))
        arm = arm + cyl(5.5, 12, sx_, sy_, a1 - 12) - cyl(2.1, 10, sx_, sy_, a1 - 9.5)
    i_link1 = len(l1.parts)
    l1.add(f'링크1 L1={L1:.0f} (PETG 3D프린트, 박스 단면 {S["l1_w"]:.0f}x{a1 - a0:.0f}~{a1 - S["l1_deep"][0]:.0f} 벽 {S["l1_wall"]:.0f}, 허브 일체)', arm + hub, MAKE,
           note='J1 허브: 6001 2개 압입 + 모터축 Ø5 클램프')
    l1.add('모터축 클램프 캡 (PETG 3D프린트, M3 x3로 허브에 고정 - 로크너트를 먼저 조인 뒤 덮음)', cap1, MAKE)
    hub_fix(l1, zc1, clamp0, hub_top1, 'J1')
    # J2: 볼트를 링크1 끝에 고정 (머리 아래), 링크2가 링크1 위에서 회전
    sub = Body('tmp')
    thr2, _ = joint_stack(sub, 0.0, a1, Lb[1], STOCK)
    for p in sub.parts:
        if '랜드' in p['label']:
            continue
        l1.add(p['label'], Pos(L1, 0, 0) * p['shape'], p['tag'])
    l1.add('베어링 받침 랜드 Ø16 (링크 일체, 0.5 mm)', cyl(8, 0.5, L1, 0, a1) - cyl(6, 2, L1, 0, a1 - 1), MAKE)
    clamp2 = thr2 + 1.6
    face2 = clamp2 + 23.0
    hub_top2 = face2 - 7.0
    px = L1 - S['j2_post_r']
    l1.add('J2 모터 기둥 (링크1 윗면 일체 출력, PETG)', motor_post((px, 0), a1 - 0.01, face2), MAKE, note='링크1과 한 몸으로 출력 (링크 윗면에서 수직, 서포트 불필요)')
    l1.add('J2 모터판 (PETG 3D프린트 6t, 모터를 작업대에서 먼저 달고 기둥에 M3 x4)', motor_plate((px, 0), (L1, 0), face2 - 6, face2), MAKE)
    plate_fix(l1, post_bolts(px, 0), [(L1, 0)], face2 - 6, face2, 'J2')
    l1.add('J2 팔꿈치 모터 (Kobra Z모터 #2, 축 아래)', Pos(L1, 0, face2) * Rot(180, 0, 0) * lib.nema17_kobra(), KOBRA)
    # V5.4: TPU 범퍼 (TPU 프린터 없음) -> 회사재고 우레탄 스토퍼 C-USLH10 x2 를 링크1 윗면에 세워 J2 하드스톱.
    # 링크2 아래 J2 도그(반경 26~41, 폭 12)가 스토퍼에 닿음 -> 하드스톱 약 ±153° (소프트 리밋 ±150)
    j2s = [(L1 + r_ * math.cos(math.radians(a_)), r_ * math.sin(math.radians(a_))) for r_, a_ in J2_STOPS]
    for sx_, sy_ in j2s:
        l1.add('우레탄 스토퍼 C-USLH10 (J2 하드스톱, 회사재고, 링크1 윗면 M5 탭)', Pos(sx_, sy_, a1) * lib.stopper_c_uslh10(), STOCK)
    swT2 = home_T(L1, 0, S['home_2'], r=52, z=a1)
    l1.add('J2 원점 스위치 (Kobra 리밋 스위치 모듈, 링크1 윗면에 M2.5 x2 셀프탭)', home_switch(L1, 0, S['home_2'], r=52, z=a1, lever_neg=True), KOBRA)
    sw2cut = switch_fix(l1, swT2, True, 'J2 원점 스위치 -> 링크1 탭')
    l1.add('J2 스위치 탭 (링크1 일체, PETG)', box(L1 - 62, L1 - 34, -32, -18, a1 - 8, a1) - sw2cut, MAKE)
    l1.parts[i_link1]['shape'] = l1.parts[i_link1]['shape'] - sw2cut
    # ---------------- 링크2 (프레임 = 팔꿈치 축)
    l2 = Body('link2')
    b0, b1 = S['l2_z']
    hub2, cap2, zc2 = hub_with_bearings(a1, hub_top2, clamp2)
    arm2 = box_link(20, L2, S['l2_w'], b0, b1, S['l2_wall'])
    dz, dx0, dxe = S['l2_deep']
    arm2 += box_link(dx0, L2 - dxe, S['l2_w'], dz, b1, S['l2_wall'])        # 처짐 개선: 가운데 구간을 아래로 깊게
    arm2 += cyl(24, b1 - b0, L2, 0, b0)
    arm2 = wrist_bolt_holes(arm2, L2, b1, b0 + 16, b0)        # V5.5: 손목 브래킷 M3x20 x4 (위에서, 머리는 보스 속)
    arm2 -= cyl(14, b1 + 5, 0, 0, a1 - 1)
    arm2 += box(26, 41, -6, 6, a1 + 3, b0)                   # J2 원점 도그 (링크2 아래, 반경 26~41)
    l2.add(f'링크2 L2={L2:.0f} (PETG 3D프린트, 박스 단면 {S["l2_w"]:.0f}x{b1 - b0:.0f}~{b1 - S["l2_deep"][0]:.0f} 벽 {S["l2_wall"]:.0f}, 허브 일체)', arm2 + hub2, MAKE)
    l2.add('모터축 클램프 캡 (PETG 3D프린트, M3 x3로 허브에 고정 - 로크너트를 먼저 조인 뒤 덮음)', cap2, MAKE)
    hub_fix(l2, zc2, clamp2, hub_top2, 'J2')
    hub_top, dog_z = tip_wrist5(l2, L2, b0, b0 + 16, Lw=20)          # V5.5: M3x16 -> x20, 머리 자리 4 위로
    tools, tip_z = build_tool5(hub_top, dog_z)
    zc_min = math.ceil(C['tip_min'] - tip_z)
    zc_max = zc_min + C['z_stroke']
    base, H = base4(P, S, zc_min, zc_max)
    info = dict(zc_min=zc_min, zc_max=zc_max, tip_z=tip_z, col_h=H, j1_face=face1, j2_face=face2, l2_z=[b0, b1])
    return [base, c, l1, l2] + tools, info, P


def export(name, bodies, info, P, pose, arm=None):
    out = os.path.join(ROOT, 'out', name); stl = os.path.join(out, 'stl'); os.makedirs(stl, exist_ok=True)
    for f in os.listdir(stl):
        os.remove(os.path.join(stl, f))
    meta = {'robot': name, 'version': 'V5.4 (전부 PETG 3D프린트, 프린트형 R·리브, 체결 나사 모델 포함, TPU 없음)', 'common': P, 'arm': arm or S, 'info': info, 'bodies': {},
            'fasteners': list(FS.REG)}
    children = []; bom = {}
    for b in bodies:
        meta['bodies'][b.name] = []
        for i, p in enumerate(b.parts):
            fn = f'{b.name}_{i:02d}.stl'
            bb = p['shape'].bounding_box()
            small = p['label'].startswith('체결') or '우레탄 스토퍼' in p['label']   # V5.4: 체결 나사·스토퍼는 거칠게 (시뮬 파일 크기). 끼워맞춤 부품(T8 너트·로크너트)은 그대로
            export_stl(p['shape'], os.path.join(stl, fn), tolerance=0.3 if small else 0.25, angular_tolerance=0.9 if small else 0.3)
            meta['bodies'][b.name].append(dict(name=p['label'], tag=p['tag'], file=fn, note=p['note'],
                                               bbox=[round(v, 1) for v in (bb.min.X, bb.min.Y, bb.min.Z, bb.max.X, bb.max.Y, bb.max.Z)]))
            s = pose[b.name] * p['shape']; s.label = f"{b.name}:{p['label']}"; children.append(s)
            key = (p['tag'], p['label']); bom.setdefault(key, [0, p['note']]); bom[key][0] += p['qty']
    export_step(Compound(label=f'{name}_scara', children=children), os.path.join(out, f'{name}_scara_assembly.step'))
    with open(os.path.join(out, 'bodies.json'), 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, 'bom.csv'), 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f); w.writerow(['출처', '품목', '모델 개수', '비고'])
        for (tag, lab), (q, note) in sorted(bom.items()):
            w.writerow([tag, lab, q, note])
    print(name, len(children), 'parts', info)


# ---------------------------------------------------------------- 5절 V4
def fivebar4():
    """5절 링크 저가형: 두 관절 = 숄더볼트 Ø12 (캐리지 판에 고정) + 프린트 허브(6001 2개) + 모터 거꾸로 (공용 브리지 브래킷).
    팔꿈치·끝단 = Kobra M5 볼트 + 625ZZ (Kobra 여분 V휠에서 분해, 0원). 원위 링크는 근위 링크 위 (L 아래, R 위)."""
    FS.reset()
    P = params(F)
    d, L1, L2 = F['d'], F['L1'], F['L2']
    cy = F['col_y']; dt = F['deck_t']; Lb = F['bolt_L']
    zx, zy = F['zscrew']
    z0, z1 = F['prox_z']; dl0, dl1 = F['distL_z']; dr0, dr1 = F['distR_z']
    J = (-d / 2, d / 2)
    # ---------------- 캐리지
    c = Body('carriage')
    deck = rbox(-92, 92, cy + 21.5, F['deck_front'], -dt, 0, 8)
    for jx in J:
        deck -= cyl(6.1, dt + 2, jx, 0, -dt - 1) + cyl(10, 3.01, jx, 0, -dt - 0.01)
    deck -= cyl(5, dt + 2, zx, zy, -dt - 1)
    deck = holes(deck, [(zx - T8_PITCH / 2, zy), (zx + T8_PITCH / 2, zy)], 4.2, -dt, 0)          # T8 너트 M3 x2, 여유 구멍
    stops = [(jx + F['stop_r'] * math.cos(math.radians(a)), F['stop_r'] * math.sin(math.radians(a)))
             for jx, st in ((J[0], F['stops_A']), (J[1], F['stops_B'])) for a in st]
    deck = holes(deck, stops, 4.2, -dt, 0)
    deck = adapter_mount(c, deck, dt, x0=-36.0, y1=38.0)   # 5절: 최저 Z에서 그리퍼와 4 mm 여유, 오른쪽 관절 볼트 머리 피함
    deck = buck_fix(c, deck, (-30, -50, -dt))
    for sx, sy in stops:
        c.add('우레탄 스토퍼 C-USLH10 (관절 하드스톱, 회사재고)', Pos(sx, sy, 0) * lib.stopper_c_uslh10(), STOCK)
    for jx, sw, neg in ((J[0], F['home_A'], False), (J[1], F['home_B'], True)):
        c.add('XY 원점 스위치 (Kobra 리밋 스위치 모듈, 레버가 안쪽, 캐리지 판에 M2.5 x2 셀프탭)', home_switch(jx, 0, sw, lever_neg=neg), KOBRA)
        deck -= switch_fix(c, home_T(jx, 0, sw), neg, 'XY 원점 스위치 -> 캐리지 판')
    c.add('Z 원점 도그 기둥 (휠 판 위 모따기 기둥, 휠 판과 일체 출력)', z_dog(cy), MAKE)
    thr = None
    for jx in J:
        sub = Body('tmp')
        thr, _ = joint_stack(sub, 0.0, 0.0, Lb[0], STOCK)
        for p in sub.parts:
            c.add(p['label'], Pos(jx, 0, 0) * p['shape'], p['tag'])
    clamp0 = thr + 1.6
    face = clamp0 + 23.0
    hub_top = face - 7.0
    px, py = F['post']
    pc = (px, py - 2)                                                                       # 기둥 중심 (20 x 16)
    br = rbox(px - 10, px + 10, py - 10, py + 6, 0.0, face - 6, 3)                          # 기둥 (두 관절 사이 뒤), V5.4 세로 모서리 R3
    br = holes(br, post_bolts(*pc, 20, 16), 4.0, face - 14, face - 6)
    dy0 = F['col_y'] + 21.5                                                                 # 캐리지 판 뒤끝
    ft = sbox(px - 20, px + 20, dy0, py + 6, 0.0, 4.0, 3, 1.0)
    ym_ = (dy0 + 4.5 + py + 1.5) / 2
    for sx in (-1, 1):                                                                      # V5.4 기둥-발판 리브 (발판 나사 사이)
        br += lib.gusset_y(ym_ - 2, ym_ + 2, px + sx * 9.9, px + sx * 19, 3.9, 14)
    fpb = [(px + sx * 15.5, yy) for sx in (-1, 1) for yy in (dy0 + 4.5, py + 1.5)]
    br += holes(ft, fpb, 3.4, 0, 4)
    deck = post_foot_fix(c, deck, fpb, '모터 브리지')
    c.add('캐리지 판 (PETG 3D프린트 15t, 보드 스탠드오프 일체)', wheel_tip_relief(deck, F), MAKE, note='M5 스토퍼는 탭 또는 열압입 인서트')
    z_carriage(c, F)
    c.add('모터 브리지 기둥 + 발판 (PETG 3D프린트, 캐리지 판에 위에서 M3 x4)', br, MAKE, note='기둥은 원위 링크가 지나가지 않는 뒤쪽 가운데. 발판 나사는 모터판을 얹기 전에')
    plate = sbox(-75, 75, -25, 25, face - 6, face, 6, 1.5) + box(px - 12, px + 12, py - 10, -20, face - 6, face)
    plate += plate_ribs((-75, 75), (-25, 25), face, [(jx, 0) for jx in J], post_bolts(*pc, 20, 16))   # V5.4 윗면 테두리 리브
    for jx in J:
        plate -= cyl(11.5, 20, jx, 0, face - 7)
        plate = holes(plate, [(jx + sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, face - 6, face)
        plate = holes(plate, [(jx + sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 6.2, face - 7, face - 6 + 3.2)
    plate = holes(plate, post_bolts(*pc, 20, 16), 3.4, face - 6, face)
    c.add('모터 브리지판 (PETG 3D프린트 6t, 두 모터를 작업대에서 먼저 달고 기둥에 M3 x4)', plate, MAKE,
          note='두 모터축을 두 클램프 캡에 동시에 넣고 내림 (캡 클램프는 아직 풀어 둔 상태)')
    plate_fix(c, post_bolts(*pc, 20, 16), [(J[0], 0), (J[1], 0)], face - 6, face, '관절 A·B')
    for jx, nm in ((J[0], 'A'), (J[1], 'B')):
        c.add(f'관절 {nm} 모터 (Kobra Z모터, 축 아래)', Pos(jx, 0, face) * Rot(180, 0, 0) * lib.nema17_kobra(), KOBRA)
    # ---------------- 근위 링크 (프레임 = 각 관절축)
    bodies = []
    for nm in ('proxA', 'proxB'):
        b = Body(nm)
        hub, capj, zcj = hub_with_bearings(0.0, hub_top, clamp0)
        arm = box_link(20, L1, F['prox_w'], z0, z1, F['prox_wall'])
        dz, dx0, dxe = F['prox_deep']
        arm += box_link(dx0, L1 - dxe, F['prox_w'], dz, z1, F['prox_wall'])  # 처짐 개선: 허브·스위치 밖은 아래로 깊게
        arm += cyl(17, z1 - z0, L1, 0, z0)                                          # 팔꿈치 보스
        arm -= cyl(8, 5, L1, 0, z0 - 0.01) + cyl(8, 5, L1, 0, z1 - 5 + 0.01) + cyl(3.0, 40, L1, 0, z0 - 5)   # 625 x2 + M5 볼트 통과
        arm += box(26, 41, -6, 6, 4, z0)                                            # 스톱 핑거 (스토퍼에 닿고 원점 스위치 누름)
        arm -= cyl(14, z1 + 1, 0, 0, -1)
        b.add(f'근위 링크 L1={L1:.0f} (PETG 3D프린트, 박스 {F["prox_w"]:.0f}x{z1 - z0:.0f}~{z1 - F["prox_deep"][0]:.0f} 벽 {F["prox_wall"]:.0f}, 허브 일체)', arm + hub, MAKE,
              note='허브: 6001 2개 압입 + 모터축 Ø5 클램프')
        b.add('모터축 클램프 캡 (PETG 3D프린트, M3 x3로 허브에 고정 - 로크너트를 먼저 조인 뒤 덮음)', capj, MAKE)
        hub_fix(b, zcj, clamp0, hub_top, '관절 ' + nm[-1])
        for zb in (z0, z1 - 5):
            b.add('625ZZ 베어링 (팔꿈치, Kobra 여분 V휠에서 분해)', Pos(L1, 0, zb) * lib.bearing_625(), KOBRA)
        bodies.append(b)
    # ---------------- 원위 링크 (프레임 = 팔꿈치 축)
    def dist_link(za, zb, end_cut, ztall):
        w2 = F['dist_w'] / 2
        a = box_link(0, L2, F['dist_w'], za, zb, F['dist_wall'])
        a += box_link(F['dist_tall'][2], L2 - F['dist_tall'][3], F['dist_w'], za, ztall, F['dist_wall'])   # 처짐 개선: 팔꿈치 쪽을 위로 높게
        a += cyl(w2 + 1, zb - za, 0, 0, za) + cyl(w2 + 1, zb - za, L2, 0, za)
        a -= cyl(2.6, zb - za + 2, 0, 0, za - 1)                                    # M5 볼트 통과 Ø5.2
        return a - end_cut
    b = Body('distL')
    b.add(f'원위 링크 L L2={L2:.0f} (PETG 3D프린트, 박스 {F["dist_w"]:.0f}x{dl1 - dl0:.0f}~{F["dist_tall"][0] - dl0:.0f} 벽 {F["dist_wall"]:.0f})',
          wrist_bolt_holes(dist_link(dl0, dl1, cyl(3.2, 40, L2, 0, dl0 - 5), F['dist_tall'][0]) + cyl(20, dl1 - dl0, L2, 0, dl0) - cyl(3.2, 40, L2, 0, dl0 - 5),
                           L2, dl1, dl1 - 4, dl0), MAKE, note='V5: 끝 보스 Ø32 -> Ø40, 손목 브래킷 M3x20 x4 (원위 R을 달기 전에 위에서)')
    b.add(f'팔꿈치 M5 핀 볼트 CB5-{_m5len(dl1 - z0 + 8)} (구매) + M5 나일론 너트 (쉬멕스 포장분)', Pos(0, 0, dl1) * lib.m5_pin_bolt(_m5len(dl1 - z0 + 8)), BUY,
          note='원위 링크 + 스페이서 + 625 안륜 2개를 한 번에 조여 고정 (안륜만 조임, 외륜은 근위 링크 압입)')
    b.add('팔꿈치 와셔 (3D프린트)', cyl(6, dl0 - z1, 0, 0, z1) - cyl(3.2, 20, 0, 0, z1 - 5), MAKE)
    b.add(f'끝단 M5 핀 볼트 CB5-{_m5len(dr1 - dl0 + 1)} (구매, 원위L 끝 M5 인서트에 체결)', Pos(L2, 0, dr1 + 1) * lib.m5_pin_bolt(_m5len(dr1 - dl0 + 1), nut=False), BUY,
          note='원위R 625 2개 관통, 원위L 끝 M5 열압입 인서트에 조임 (손목 브래킷과 간섭 없게 아래 너트 없음)')
    hub_top_t, dog_z = tip_wrist5(b, L2, dl0, dl1 - 4, Lw=20)
    bodies.append(b)
    b = Body('distR')
    endR = cyl(8, 5, L2, 0, dr0 - 0.01) + cyl(8, 5, L2, 0, dr1 - 5 + 0.01) + cyl(3.0, 40, L2, 0, dr0 - 5)
    b.add(f'원위 링크 R L2={L2:.0f} (PETG 3D프린트, 박스 {F["dist_w"]:.0f}x{dr1 - dr0:.0f}~{F["dist_tall"][1] - dr0:.0f} 벽 {F["dist_wall"]:.0f})', dist_link(dr0, dr1, endR, F['dist_tall'][1]), MAKE)
    for zb in (dr0, dr1 - 5):
        b.add('625ZZ 베어링 (끝단, Kobra 여분 V휠에서 분해)', Pos(L2, 0, zb) * lib.bearing_625(), KOBRA)
    b.add(f'팔꿈치 M5 핀 볼트 CB5-{_m5len(dr1 - z0 + 8)} (구매) + M5 나일론 너트 (쉬멕스 포장분)', Pos(0, 0, dr1) * lib.m5_pin_bolt(_m5len(dr1 - z0 + 8)), BUY,
          note='원위 링크 + 스페이서 + 625 안륜 2개를 한 번에 조여 고정')
    b.add('팔꿈치 스페이서 Ø12 (3D프린트)', cyl(6, dr0 - z1, 0, 0, z1) - cyl(3.2, 40, 0, 0, z1 - 5), MAKE)
    b.add('끝단 스페이서 (3D프린트)', cyl(6, dr0 - dl1, L2, 0, dl1) - cyl(3.2, 40, L2, 0, dl1 - 5), MAKE)
    bodies.append(b)
    tools, tip_z = build_tool5(hub_top_t, dog_z)
    zc_min = math.ceil(C['tip_min'] - tip_z)
    zc_max = zc_min + C['z_stroke']
    base, H = base4(P, F, zc_min, zc_max)
    info = dict(zc_min=zc_min, zc_max=zc_max, tip_z=tip_z, col_h=H, j_face=face)
    return [base, c] + bodies + tools, info, P


def pose_fivebar(info):
    import kinematics as K
    st = K.fivebar_ik(0.0, 170.0, F['d'], F['L1'], F['L2'])
    zc = info['zc_min'] + 50
    L = lambda x, y, a=0: Location((x, y, zc), (0, 0, 1), a)
    return {'base': Location(), 'carriage': Location((0, 0, zc)),
            'proxA': L(-F['d'] / 2, 0, st['qA']), 'proxB': L(F['d'] / 2, 0, st['qB']),
            'distL': L(*st['EA'], st['phiL']), 'distR': L(*st['EB'], st['phiR']),
            'tool': L(0, 170, 0), 'jawL': L(0, 170, 0), 'jawR': L(0, 170, 0)}



def pose_serial(info):
    import kinematics as K
    st = K.serial_ik(0.0, 190.0, S['L1'], S['L2'])
    zc = info['zc_min'] + 50
    L = lambda x, y, a=0: Location((x, y, zc), (0, 0, 1), a)
    return {'base': Location(), 'carriage': Location((0, 0, zc)),
            'link1': L(0, 0, st['q1']), 'link2': L(*st['E'], st['q1'] + st['q2']),
            'tool': L(0, 190, 0), 'jawL': L(0, 190, 0), 'jawR': L(0, 190, 0)}


if __name__ == '__main__':
    which = sys.argv[1:] or ['fivebar', 'serial']
    if 'fivebar' in which:
        bodies, info, P = fivebar4()
        export('fivebar', bodies, info, P, pose_fivebar(info), arm=F)
    if 'serial' in which:
        bodies, info, P = serial4()
        export('serial', bodies, info, P, pose_serial(info), arm=S)
