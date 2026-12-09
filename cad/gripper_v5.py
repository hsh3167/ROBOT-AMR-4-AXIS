"""V5 그리퍼 (35kg 서보 + 피니언 + 랙 2개, 평행 집게) 와 손목 브래킷. 단위 mm.

V4에서 바뀐 이유 (analysis/design_review_v5.md):
  - V4 랙 가이드 블록은 벽 2.5 mm, 바닥·천장 1 mm였고, 서보 브래킷과 연결되지 않은 채 떠 있었음
  - V4 피니언(z -75..-68)과 랙(z -88..-78)의 높이가 달라 맞물리지 않았음
  - V4 손목 허브는 클램프 슬릿이 지름 전체를 갈라 두 반쪽이 윗판 1 mm에만 붙어 있었음, 클램프 볼트 없음
  - V4 손목 U브래킷은 기둥 Ø7 x 4개, 링크에 고정하는 구멍이 없었음, 원점 스위치가 브래킷 밖에 떠 있었음
그리퍼 좌표: 원점 = 손목 허브 윗면 (손목 모터 축 끝 위 14 mm가 아니라, 축이 허브에 14 mm 물림), z 아래가 -.
"""
import math
from build123d import *
from lib import cyl, box, rbox, holes, xz_prism, gusset_y, SERVO, servo_35kg, nema17_kobra, limit_switch, STOCK, KOBRA, BUY, MAKE

# ---------------------------------------------------------------- 기어 (모듈 1.5, 압력각 20°)
GM, GZ = 1.5, 16                      # 피니언 16잇수 -> 피치원 Ø24
RP = GM * GZ / 2                      # 12
STROKE = 12.0                         # 집게 한쪽 이동 0..12 mm (닫힘 간격 5 -> 열림 29 mm)
Z_SV_BOT = -58.0                      # 서보 출력면 (케이스 출력쪽 면, 몸체는 위로 40 -> -18). 실측 STEP: 스플라인 4.5 -> 혼 위치 그대로
Z_EAR = (-48.4, -45.7)                # 서보 귀 (출력면 위 9.6..12.3, 실측)
Z_LEDGE = (-45.7, -37.7)              # 귀 받침판 8 (양옆 벽 사이, 귀 위에 닿음)
Z_HORN = (-62.5, -59.5)               # 서보 원형 혼 (알루, 서보 부속) Ø24 x 3 가정
Z_GEAR = (-73.5, -63.5)               # 피니언 이 폭 10
Z_RACK = (-73.6, -63.6)
Z_LID = (-63.2, -58.7)                # 하우징 뚜껑 4.5
Z_CAV = (-73.8, -63.2)
Z_FLOOR = (-78.8, -73.8)              # 하우징 바닥 5
Z_ROOT = (-85.1, -79.1)               # 집게 뿌리 블록 (바닥 아래에서 미끄러짐, 틈 0.3)
Z_TIP = -142.0                        # 집게 끝 (V4와 같음 -> Z 컬럼 높이 그대로)
HX, HY, HW = 43.5, 34.3, 5.0          # 하우징 외곽 반폭 x, y, x벽 두께
HWY = 8.0                             # y벽 두께 (M3 볼트·인서트가 지나감, 벽 5면 구멍과 속 사이 0.3 mm였음)
FX = (-24.0, 44.0)                    # 프레임 x 범위 (서보 귀 -18..38 포함)
SCREW_HOUSE = [(x, s * 30.3) for x in (-20.0, 38.0) for s in (-1, 1)]   # 하우징 -> 프레임 M3x30 x4


def pinion_profile():
    """인벌류트 피니언 단면 (백래시 0.15 mm). 반환 Face"""
    rb = RP * math.cos(math.radians(20)); ra = RP + GM; rf = RP - 1.25 * GM
    inv = lambda a: math.tan(a) - a
    half_p = math.pi / (2 * GZ) - 0.075 / RP
    def th(r):
        r = max(r, rb)
        return half_p + inv(math.radians(20)) - inv(math.acos(rb / r))
    rs = [rf] + [rb + (ra - rb) * i / 6 for i in range(7)]
    pts = []
    for k in range(GZ):
        c = 2 * math.pi * k / GZ + math.pi / 2          # k=0 이빨이 +y (랙 L 맞물림 위치)
        right = [(r * math.cos(c - th(r)), r * math.sin(c - th(r))) for r in rs]
        left = [(r * math.cos(c + th(r)), r * math.sin(c + th(r))) for r in reversed(rs)]
        pts += right + left
    return make_face(Polyline(*pts, close=True))


def rack(side):
    """랙 (L: 피치선 y=+12, 이가 -y 쪽 / R: y=-12, 이가 +y 쪽). 닫힘 상태 위치. 바디 = 해당 집게."""
    p = math.pi * GM; hw = p / 4 - 0.075; t = math.tan(math.radians(20))
    x0, x1 = -26.0, 18.0                                 # L 기준 (R은 L을 180° 돌린 것)
    yb = RP + 1.25 * GM                                  # 이뿌리 13.875
    body = box(x0, x1, yb - 0.01, HY - HWY - 0.3, *Z_RACK)
    teeth = Part()
    n0 = math.floor((x0 - p / 2) / p); n1 = math.ceil((x1 - p / 2) / p)
    for n in range(n0, n1 + 1):
        cx = p / 2 + n * p                               # 닫힘 상태에서 x=0이 이 사이 (피니언 이빨 자리)
        poly = [(cx - hw - 1.25 * GM * t, yb), (cx + hw + 1.25 * GM * t, yb), (cx + hw - GM * t, RP - GM), (cx - hw + GM * t, RP - GM)]
        if min(q[0] for q in poly) < x0 or max(q[0] for q in poly) > x1:
            continue
        teeth += extrude(Pos(0, 0, Z_RACK[0]) * make_face(Polyline(*poly, close=True)), Z_RACK[1] - Z_RACK[0])
    r = body + teeth
    r = holes(r, [(x, 20.0) for x in (-21.0, -9.0)], 4.0, Z_RACK[0], Z_RACK[0] + 8)      # M3 인서트 x2 (아래에서, V5.2: 깊이 6 -> 8)
    return r if side == 'L' else Rot(0, 0, 180) * r


def finger(side):
    """집게 L (닫힘, 안쪽 면 x=-4). 뿌리 블록(하우징 바닥 아래) + 텐온(바닥 슬롯 통과) + 손가락(아래로 가늘어짐)."""
    root = box(-26, -4, -10, 26, *Z_ROOT)
    tenon = box(-24.5, -5.5, 15.3, 23.7, Z_ROOT[1] - 0.01, Z_RACK[0])
    prof = Polyline((-4, Z_ROOT[0] + 3), (-16, Z_ROOT[0] + 3), (-16, Z_ROOT[0]), (-12, Z_TIP), (-4, Z_TIP), close=True)
    f = Pos(0, -10, 0) * extrude(Plane.XZ * make_face(prof), -20)
    gus = Pos(0, -10, 0) * extrude(Plane.XZ * make_face(Polyline((-26, Z_ROOT[0] + 3), (-15, Z_ROOT[0] + 3), (-15, Z_ROOT[0] - 14), (-26, Z_ROOT[0]), close=True)), -20)
    j = root + tenon + f + gus
    for x in (-21.0, -9.0):                               # V5.5: M3x20 x2 (구매 길이 통일): 뿌리 아래 보스 Ø9 x4 를 달고 머리를 그 속에 (끝 위치는 M3x16 때와 같음)
        j += cyl(4.5, 4.01, x, 20.0, Z_ROOT[0] - 4)
        j -= cyl(1.7, 24, x, 20.0, Z_ROOT[0] - 5) + cyl(3.1, 3.01, x, 20.0, Z_ROOT[0] - 4.01)
    return j if side == 'L' else Rot(0, 0, 180) * j


def pad(side):
    """V5.4: TPU 패드 (TPU 프린터 없음) 대신 손가락과 한 몸 PETG 톱니 (높이 1.5, 피치 2, 가로 홈 -> 미끄러져 빠지는 방향을 잡음).
    닫힘 간격은 V5 와 같음 (톱니 끝 x = -2.5). 반환 = 손가락에 더할 형상"""
    z0, z1 = Z_TIP + 2, Z_TIP + 42
    pts = [(-4.01, z1), (-4.01, z0)]
    z = z0
    while z + 2 <= z1 + 1e-6:
        pts += [(-2.5, z + 1.0), (-4.01, z + 2.0)]
        z += 2.0
    p = xz_prism(pts, 0, -9, 9)
    return p if side == 'L' else Rot(0, 0, 180) * p


FAST = []   # V5.2 체결 나사: (d, L, p, n, 용도, tag, head, nut, kind, which)  - build_v5.build_tool5 가 fasten.put 으로 넣음


def gripper_v5():
    """반환: (parts dict name -> (shape, tag, which)), 집게 끝 z.  which = tool / jawL / jawR"""
    s = SERVO
    p = {}
    FAST.clear()
    # --- 프레임: 허브 + 윗블록(서보 포켓) + 양옆 벽 (창 뚫림) = 한 몸 출력 (윗블록이 바닥)
    hub = cyl(13, 14, z=-14) + box(-11, 11, 0, 15, -14, 0)                      # 허브 + 클램프 귀 (+y 쪽)
    top = box(FX[0], FX[1], -HY, HY, -26, -14)
    sx0 = -s['out_x'] - 0.3; sx1 = -s['out_x'] + s['L'] + 0.3
    top -= box(sx0, sx1, -s['W'] / 2 - 0.3, s['W'] / 2 + 0.3, -26.01, -17.5)    # 서보 윗부분 포켓 (몸체 끝 -18, 틈 0.5)
    top -= box(sx1 - 0.01, FX[1] + 1, -4.5, 4.5, -26.01, -19.0)                    # 서보 케이블 출구 (몸체 끝면, 출력 반대쪽 끝)
    # V5.3: 실측 서보는 귀가 출력면 쪽 -> 윗블록이 아니라 양옆 벽 사이 '귀 받침판' 에 M4 셀프탭 x4 (아래에서)
    ledge = box(FX[0], FX[1], -(HY - HWY) - 0.01, HY - HWY + 0.01, *Z_LEDGE)
    ledge -= box(sx0, sx1, -s['W'] / 2 - 0.3, s['W'] / 2 + 0.3, Z_LEDGE[0] - 1, Z_LEDGE[1] + 1)
    ear_x = (-s['out_x'] - s['ear_hx'], -s['out_x'] + s['L'] + s['ear_hx'])
    ledge = holes(ledge, [(ex, ey) for ex in ear_x for ey in (-5, 5)], 3.4, *Z_LEDGE)   # M4 셀프탭 Ø3.4
    for ex in ear_x:
        for ey in (-5, 5):
            FAST.append((4, 10, (ex, ey, Z_EAR[0]), (0, 0, 1), '서보 귀 -> 그리퍼 귀 받침판 (아래에서, U슬롯 Ø5)', KOBRA, 'sh', None, 'tap', 'tool'))
    walls = Part()
    for sg in (-1, 1):
        w = box(FX[0], FX[1], min(sg * (HY - HWY), sg * HY), max(sg * (HY - HWY), sg * HY), Z_LID[1], -25.99)
        w -= box(-14, 34, -HY - 1, HY + 1, -36.5, -28)                                # 경량 창 (귀 받침판 위)
        walls += w
    fr = hub + top + walls + ledge
    fr = holes(fr, SCREW_HOUSE, 4.0, Z_LID[1], Z_LID[1] + 11)                      # M3 인서트 x4 (벽 아래, V5.2: 깊이 8 -> 11, M3x30 끝 여유)
    fr -= cyl(2.55, 15, z=-14.5)                                                    # 모터축 Ø5 (D컷 면 x=+2.0)
    fr += box(2.0, 2.8, -2.6, 2.6, -14.5, 0)                                       # D컷 면
    fr -= box(-0.8, 0.8, 0, 16, -13.99, 0.1)                                       # 클램프 슬릿 (한쪽 반만)
    bolt = Pos(0, 9, -7) * Rot(0, 90, 0)
    fr -= bolt * Cylinder(1.7, 30)                                                  # M3 클램프 볼트 (x 방향)
    fr -= Pos(-11, 9, -7) * Rot(0, 90, 0) * Cylinder(3.1, 5)                        # 볼트 머리 자리 (2.5 깊이)
    fr -= Pos(11, 9, -7) * Rot(0, 90, 0) * extrude(RegularPolygon(3.2, 6), 2.5, both=True)     # M3 너트 자리 (2.5 깊이)
    p['그리퍼 프레임: 손목 클램프 허브 + 서보 블록 + 양옆 벽 일체 (PETG 3D프린트)'] = (fr, MAKE, 'tool')
    FAST.append((3, 20, (-8.5, 9, -7), (1, 0, 0), '그리퍼 허브 클램프 (손목 모터축)', BUY, 'sh', (17.0, False, 1.8), 'nut', 'tool'))   # 너트 = 미스미 HNT3-ST3W-M3 (3종, 높이 1.8)
    p['35kg 디지털 서보 (회사재고, SPT5435LV 실측, 아래에서 끼우고 귀 M4 4개로 받침판에 고정)'] = (Pos(0, 0, Z_SV_BOT) * servo_35kg(), STOCK, 'tool')
    horn = cyl(12, Z_HORN[1] - Z_HORN[0], z=Z_HORN[0]) - cyl(3.0, 10, z=Z_HORN[0] - 1)
    horn = holes(horn, [(7 * math.cos(math.radians(a)), 7 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)], 2.5, *Z_HORN)   # M3 암나사 x4
    p['서보 원형 혼 Ø24 (서보 부속, 알루)'] = (horn, STOCK, 'tool')
    FAST.append((3, 6, (0, 0, Z_HORN[0]), (0, 0, 1), '혼 -> 서보 출력축 (가운데)', STOCK, 'sh', None, 'thread', 'tool'))
    # --- 피니언: 기어 + 윗 칼라 (혼 자리 Ø24.4 x 3 + 혼 나사 4개)
    g = extrude(Pos(0, 0, Z_GEAR[0]) * pinion_profile(), Z_GEAR[1] - Z_GEAR[0])
    g += cyl(15, Z_HORN[1] - Z_GEAR[1], z=Z_GEAR[1] - 0.01)            # 칼라 Ø30 (혼 자리 벽 2.8)
    g -= cyl(12.2, Z_HORN[1] - Z_HORN[0] + 0.01, z=Z_HORN[0])
    g -= cyl(3.5, 30, z=Z_GEAR[0] - 1)                                              # 혼 가운데 나사 드라이버 통로
    hp = [(7 * math.cos(math.radians(a)), 7 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]
    g = holes(g, hp, 3.4, Z_GEAR[0], Z_HORN[0])
    g = holes(g, hp, 6.0, Z_GEAR[0] - 1, Z_GEAR[0] + 3.2)                          # V5.2: 머리 묻힘 3.2 (하우징 바닥과 틈 0.3 이라 밖으로 못 나옴)
    for x, y in hp:
        FAST.append((3, 10, (x, y, Z_GEAR[0] + 3.2), (0, 0, 1), '피니언 -> 서보 혼', KOBRA, 'sh', None, 'thread', 'tool'))
    p['피니언 m1.5 z16 (PETG 3D프린트 채움 100%, 혼에 M3x10 x4)'] = (g, MAKE, 'tool')
    # --- 하우징: 트레이(바닥+벽) + 뚜껑, M3x30 x4로 프레임 벽에 체결 (아래에서)
    tray = box(-HX, HX, -HY, HY, Z_FLOOR[0], Z_CAV[1]) - box(-HX + HW, HX - HW, -HY + HWY, HY - HWY, Z_CAV[0], Z_CAV[1] + 1)
    for sg in (-1, 1):                                                              # 텐온 슬롯 (집게 이동 0..STROKE)
        tray -= box(-37.0, -5.0, 15.0, 24.0, Z_FLOOR[0] - 1, Z_CAV[0] + 1) if sg > 0 else box(5.0, 37.0, -24.0, -15.0, Z_FLOOR[0] - 1, Z_CAV[0] + 1)
    for (x, y) in SCREW_HOUSE:
        tray -= cyl(1.7, 30, x, y, Z_FLOOR[0] - 1)                                # 머리는 바닥 아래로 (집게 뿌리 블록 y<26 밖)
    p['랙 하우징 트레이 (PETG 3D프린트, 바닥 5, 벽 5/8)'] = (tray, MAKE, 'tool')
    lid = box(-HX, HX, -HY, HY, *Z_LID) - cyl(16, 10, z=Z_LID[0] - 1)
    lid = holes(lid, SCREW_HOUSE, 3.4, *Z_LID)
    p['랙 하우징 뚜껑 (PETG 3D프린트 4.5t, 피니언 구멍 Ø32)'] = (lid, MAKE, 'tool')
    for x, y in SCREW_HOUSE:
        FAST.append((3, 30, (x, y, Z_FLOOR[0]), (0, 0, 1), '랙 하우징 (트레이+뚜껑) -> 그리퍼 프레임', BUY, 'sh', None, 'insert', 'tool'))
    for side in ('L', 'R'):
        jb = 'jaw' + side
        for x in (-21.0, -9.0):
            q = (x, 20.0, Z_ROOT[0] - 1) if side == 'L' else (-x, -20.0, Z_ROOT[0] - 1)
            FAST.append((3, 20, q, (0, 0, 1), f'집게 {side} -> 랙 {side}', KOBRA, 'sh', None, 'insert', jb))
        p[f'랙 {side} m1.5 (PETG 3D프린트 세워서, 채움 100%, M3 인서트 x2)'] = (rack(side), MAKE, jb)
        p[f'그리퍼 집게 {side} (PETG 3D프린트 옆으로 눕혀서, 톱니 패드 일체, 랙에 M3x20 x2)'] = (finger(side) + pad(side), MAKE, jb)
    return p, Z_TIP


# ---------------------------------------------------------------- 손목 브래킷 (링크 아래, 모터 축 아래)
WR_BOLT = [(15 * math.cos(math.radians(a)), 15 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]   # 링크 -> 윗판 M3 x4 (r15)


def wrist_bracket(top, motor_L=34.0):
    """C자 손목 브래킷: 윗판 6 + 아랫판 6 + 양옆(±x) 벽 5.5, 앞뒤(±y)는 열려 있어 모터를 옆에서 밀어 넣음.
    top = 링크 아랫면 z. 반환 (브래킷, 모터 장착면 z, 스위치 위치 z)"""
    face = top - 6 - motor_L
    # V5.4: 윗판·양옆 벽·아랫판을 한 C 단면(XZ, 바깥 모서리 R5)으로 밀어내고 평면 모서리 R4 로 다듬음 (판 3장을 붙인 모양 제거)
    sec = [(-27, face - 6), (27, face - 6), (27, top), (-27, top), (-27, face - 6)]
    outer = xz_prism([(-27, face - 6), (27, face - 6), (27, top), (-27, top)], [5, 5, 5, 5], -27, 27)
    outer &= rbox(-27, 27, -27, 27, face - 6.01, top + 0.01, 4)
    c = outer - box(-21.5, 21.5, -28, 28, face, top - 6)
    tab = rbox(14, 48, -27, 9, face - 6, face, 4)                                       # 스위치 탭 (끝 R4)
    for gy in (-27, 5):                                                                  # 탭 위 삼각 리브 x2 (벽 바깥 -> 탭 끝)
        tab += gusset_y(gy, gy + 4, 26.9, 46, face - 0.01, 22)
    c += tab
    c -= cyl(11.5, 10, 0, 0, face - 8)
    c = holes(c, WR_BOLT, 4.0, top - 6, top)                                            # M3 인서트 (윗면에서 압입)
    c = holes(c, [(sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, face - 6, face)   # 모터 M3 x4 (아래에서)
    return c, face
