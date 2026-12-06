"""두 버전 SCARA 상세 CAD 생성 (build123d). V2: 소형화/단순화 (베어링홀더/커플러/세움판 없음).
  python cad/build.py            -> out/fivebar/, out/serial/ (STEP 조립체, 바디별 STL, bodies.json, bom.csv)
바디 = 시뮬레이션에서 함께 움직이는 부품 묶음, 각 바디 자기 좌표계로 저장.
  5절 : base / carriage / proxA / proxB / distL / distR / tool / jawL / jawR
  직렬: base / carriage / link1 / link2 / tool / jawL / jawR
치수 가정(TBD)은 params.py, lib.py 주석 참조.
"""
import csv, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build123d import *
import lib
from lib import cyl, box, rbox, holes, STOCK, KOBRA, BUY, MAKE
from params import COMMON, AMR_LATER, FIVEBAR as F, SERIAL as S
C = dict(COMMON, **AMR_LATER)   # V3 (AMR 탑재) 기준

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
TOOL_LEN = None


class Body:
    def __init__(self, name):
        self.name = name; self.parts = []
    def add(self, label, shape, tag, qty=1, note=''):
        self.parts.append(dict(label=label, shape=shape, tag=tag, qty=qty, note=note))
        return shape



def params_for(name):
    """공통 파라미터 + 버전별 컬럼 위치 -> 인클로저, 베이스판 범위 계산"""
    A = F if name == 'fivebar' else S
    P = dict(C); P.update(col_x=A['col_x'], col_y=A['col_y'], front_y=A['front_y'])
    y1 = A['col_y'] - C['boss_r'] - 4                      # 인클로저 앞면 = 부시 보스 뒤 4 mm
    P['enc_y'] = (y1 - C['enc_d'], y1)
    P['base_y'] = (min(y1 - C['enc_d'] - 6, -C['mount_y'] - C['amr_bolt_pitch'] / 2 - 18), C['base_front'])   # V3: AMR 볼트까지 뒤로 연장
    return P


# ====================================================================== 공통: 베이스, 컬럼, 인클로저
def build_base(P, zc_max):
    b = Body('base')
    x0, x1 = P['base_x']; y0, y1 = P['base_y']; t = P['base_t']
    cx, cy = P['col_x'], P['col_y']
    H = P['col_h'] = zc_max + P['col_margin']
    p = rbox(x0, x1, y0, y1, -t, 0, 8)
    m8 = P['amr_bolt_pitch'] / 2
    p = holes(p, [(sx * m8, -P['mount_y'] + sy * m8) for sx in (-1, 1) for sy in (-1, 1)], 9.0, -t, 0)   # AMR M8 x4 (상판 중심 = 로봇 y -mount_y)
    p = holes(p, [(sx * 120, sy) for sx in (-1, 1) for sy in (y0 + 15, y1 - 15)], 6.6, -t, 0)  # 추가 M6 x4
    p = holes(p, [(sx * cx, cy) for sx in (-1, 1)], 6.6, -t, 0)
    b.add('베이스판 / AMR 어댑터 (알루 10t 가공)', p, BUY, note=f'{x1 - x0:.0f}x{y1 - y0:.0f}, AMR 상판 M8 x4 피치124 + M6 x4')
    for sx in (-1, 1):
        sp = rbox(sx * cx - 20, sx * cx + 20, cy - 16, cy + 16, 0, 25, 3) - cyl(10, 30, sx * cx, cy, -1)
        sp -= box(sx * cx - 0.75, sx * cx + 0.75, cy, cy + 17, -1, 26)
        b.add('Ø20 샤프트 하부 서포트 (3D프린트, 또는 SHF20 구매)', sp, MAKE)
        b.add(f'Ø20 리니어 샤프트 L{H:.0f} (구매)', cyl(10, H, sx * cx, cy, 0), BUY)
        b.add('금형스프링 SM27X50 (Z 하단 완충, 회사재고)', Pos(sx * cx, cy, 25) * lib.mold_spring(), STOCK)
    tp = rbox(-cx - 25, cx + 25, cy - 25, cy + 25, H, H + P['top_t'], 6)
    tp -= cyl(10, 30, -cx, cy, H - 5) + cyl(10, 30, cx, cy, H - 5)
    tp = holes(tp, [(sx * 30, cy + 22) for sx in (-1, 1)], 4.2, H, H + 8)              # 스토퍼 M5 탭
    b.add('컬럼 상판 (알루 12t 가공 또는 3D프린트)', tp, MAKE)
    # Z 구동: 모터를 컬럼 아래에 축 위로 (프린터와 같은 미는 방향, 모터 베어링이 인장 하중을 받지 않음), 리드스크루 윗끝 자유
    mf = P['zmotor_face']
    zb = rbox(-27, 27, cy - 21, cy + 21, mf, mf + 6, 4) - cyl(11.5, 10, 0, cy, mf - 2)
    zb = holes(zb, [(sx * 15.5, cy + sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, mf, mf + 6)
    zb += box(-27, -22, cy - 21, cy + 21, 0, mf) + box(22, 27, cy - 21, cy + 21, 0, mf)
    b.add('Z 모터 브래킷 (3D프린트 PETG / 알루 절곡)', zb, MAKE)
    b.add('Z 모터 (Kobra Z모터 #3, 축 위)', Pos(0, cy, mf) * lib.nema17_kobra(), KOBRA)
    cz = mf + 12                                         # 모터축(장착면+24) 이 커플러 아래 절반 12.5 에만 들어가게
    cp = cyl(9, 25, 0, cy, cz) - cyl(2.5, 13, 0, cy, cz - 1) - cyl(4, 13, 0, cy, cz + 12.5)
    b.add('강성 커플러 5-8 (Kobra Z축)', cp, KOBRA)
    ls0, ls1 = cz + 12.5, H - 15
    b.add(f'T8x8 리드스크루 (Kobra, {ls1 - ls0:.0f}mm로 절단, 윗끝 자유)', cyl(4, ls1 - ls0, 0, cy, ls0), KOBRA)
    for sx in (-1, 1):                                   # Z 상단 하드스톱 (캐리지 판이 닿음)
        b.add('우레탄 스토퍼 C-USLH10 (Z 상단, 회사재고)', Pos(sx * 30, cy + 22, H) * Rot(180, 0, 0) * lib.stopper_c_uslh10(), STOCK)
    zs = zc_max + 25                                     # Z 원점 센서 (위쪽 원점)
    br = box(17, 37, cy - 4, cy + 4, zs + 20, H) + box(17, 37, cy - 4, cy + 14, zs + 18, zs + 22)
    b.add('Z 원점 센서 브래킷 (3D프린트)', br, MAKE)
    b.add('Z 원점 센서 (Kobra 필라멘트 센서 #1)', Pos(27, cy + 5, zs + 18) * Rot(180, 0, 0) * lib.filament_sensor(), KOBRA)
    enclosure(b, P)
    return b


def enclosure(b, P):
    """AMR 상판 위 전장 인클로저 (3D프린트 PETG 3t 또는 판금). 보드 A, DDR-240B-24, 팬, 퓨즈, 비상정지."""
    x0, x1 = P['enc_x']; y0, y1 = P['enc_y']; h = P['enc_h']; t = P['enc_t']
    shell = rbox(x0, x1, y0, y1, 0, h, 6) - rbox(x0 + t, x1 - t, y0 + t, y1 - t, -1, h + 1, 3)
    shell -= Pos(x0 + 1, (y0 + y1) / 2, 75) * Rot(0, 90, 0) * Cylinder(38, 10)           # 팬 구멍 (왼쪽)
    for i in range(7):                                                                    # 배기 슬롯 (오른쪽)
        shell -= box(x1 - 5, x1 + 1, y0 + 20 + i * 12, y0 + 26 + i * 12, 40, 120)
    shell += box(x0, x1, y0, y1, 0, 4) - box(x0 + 12, x1 - 12, y0 + 12, y1 - 12, -1, 5)  # 바닥 플랜지
    b.add('전장 인클로저 본체 (3D프린트 PETG 3t)', shell, MAKE)
    ex, ey = -60, y1 - 30                                                                  # 비상정지: 앞쪽 왼편 (DDR-240 위 피함)
    lid = rbox(x0, x1, y0, y1, h, h + 3, 6) - cyl(11.2, 10, ex, ey, h - 2)
    for i in range(6):
        lid -= box(14 + i * 18, 20 + i * 18, y0 + 20, y1 - 20, h - 1, h + 4)                # 통풍 슬롯 (DDR-240 위)
    glands = [(-105, y1 - 14), (-20, y1 - 14), (0, y1 - 14)]                                   # 뚜껑 앞쪽 글랜드 (위로 배선 -> 캐리지/Z모터)
    for gx, gy in glands:
        lid -= cyl(7.8, 10, gx, gy, h - 2)
    b.add('인클로저 뚜껑 (3D프린트 PETG 3t)', lid, MAKE)
    b.add('비상정지 버섯 스위치 NC (구매)', Pos(ex, ey, h + 3) * lib.estop(), BUY)
    # 보드 마운트판 (뒤벽 안쪽, 세로) + 스탠드오프 + 보드
    mp = box(-108, 98, y0 + t, y0 + t + 3, 10, 140)
    b.add('보드 마운트판 (알루 3t / 3D프린트)', mp, MAKE)
    pcb, comp = lib.trigorilla_board()[:2]
    T = Pos(-5, y0 + t + 3 + 8, 75) * Rot(-90, 0, 0)           # 왼쪽 팬과 겹치지 않게
    so = Part()
    for sx in (-1, 1):
        for sy in (-1, 1):
            so += T * cyl(3, 8, sx * 95.5, sy * 53, -8)
    b.add('M3 스탠드오프 8mm x4 (구매)', so, BUY)
    b.add('메인보드 Trigorilla Spe A (Kobra 보드 A, 치수 가정)', T * pcb, KOBRA, note='PCB 200x115 가정, 공개 3D 모델 없음')
    b.add('보드 커넥터/부품 (외형 근사)', T * comp, KOBRA)
    b.add('보드 팬 80x80 24V (Kobra)', Pos(x0 + t, (y0 + y1) / 2, 75) * Rot(0, 90, 0) * lib.fan80(), KOBRA)
    # DDR-240B-24: 오른쪽 벽 DIN 레일, 깊이 -x 방향
    dy = y1 - t - 24                                                  # DDR-240 은 앞쪽 (보드 부품과 26 mm 이상)
    rail = Pos(x1 - t, dy, 75) * Rot(0, 0, 90) * lib.din_rail(40)
    b.add('DIN 레일 35mm L40 (구매)', rail, BUY)
    b.add('DC/DC DDR-240B-24 (회사재고, AMR 배터리 -> 24V)', Pos(x1 - t - 7.5, dy, 75) * Rot(0, 0, 90) * lib.ddr240(), STOCK)
    b.add('퓨즈홀더 + 10A 퓨즈 (구매)', Pos(-60, y1 - 20, 75) * lib.fuse_holder(), BUY)
    gl = Part()
    for gx, gy in glands:
        gl += cyl(10.1, 8, gx, gy, h + 3) + cyl(7.1, 10, gx, gy, h - 7)
    b.add('케이블 글랜드 PG9 x3 (구매)', gl, BUY)



# ====================================================================== 공통: 관절 모듈 (홀더/커플러 없음)
def bearing6001(x=0, y=0, z=0):
    """6001 (Ø12 x Ø28 x 8). 원점 = 바닥 중심"""
    return cyl(14, 8, x, y, z) - cyl(6, 10, x, y, z - 1)


def sleeve(z_bot, z_top, flange_at_top=True, collar=1.5):
    """출력 슬리브: Ø12 몸통이 6001 베어링 2개에 끼고, Ø5 구멍으로 모터축(D컷)을 직접 물고, 플랜지 Ø34 x 4t 에 링크를 M3 x4 로 고정.
    바디 좌표 = 관절축."""
    ft = C['flange_t']
    if flange_at_top:      # 칼라 Ø17 = 내륜만 눌러 고정 (플랜지는 보스와 0.5 mm 띄움)
        s = cyl(6, z_top - ft - collar - z_bot, z=z_bot) + cyl(8.5, collar, z=z_top - ft - collar) + cyl(17, ft, z=z_top - ft)
    else:
        s = cyl(17, ft, z=z_bot) + cyl(8.5, collar, z=z_bot + ft) + cyl(6, z_top - z_bot - ft - collar, z=z_bot + ft + collar)
    s -= cyl(2.5, z_top - z_bot + 2, z=z_bot - 1)
    s = holes(s, [(12 * math.cos(math.radians(a)), 12 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)], 3.2, z_bot - 1, z_top + 1)
    return s


def joint_parts(body, x, y, b_lo, b_hi, s_bot, s_top, flange_top, stock_note):
    """관절 회전부/고정부 공통 부품 추가: 6001 x2 + 슬리브"""
    for zb in (b_lo, b_hi):
        body.add('6001 베어링 (회사재고 BGHK6001DD-30에서 분해, 또는 6001ZZ 구매)', bearing6001(x, y, zb), STOCK, note=stock_note)
    body.add('출력 슬리브 Ø12/Ø5 + 플랜지 (가공, 모터축 직결)', Pos(x, y, 0) * sleeve(s_bot, s_top, flange_top), MAKE)


def bearing_stack(body, x, z_lo, z_hi, up=True):
    """6001 x2 (z_lo 바닥, z_hi 윗면) + 외륜/내륜 스페이서 + 멈춤링. up=True: 위에서 삽입(구멍용 멈춤링 위), False: 아래에서."""
    lab = '6001 베어링 (회사재고 BGHK6001DD-30에서 분해, 또는 6001ZZ 구매)'
    body.add(lab, bearing6001(x, 0, z_lo), STOCK)
    body.add(lab, bearing6001(x, 0, z_hi - 8), STOCK)
    sp = (z_hi - 8) - (z_lo + 8)
    body.add('외륜 스페이서 Ø28/Ø24 (가공)', cyl(14, sp, x, 0, z_lo + 8) - cyl(12, sp + 2, x, 0, z_lo + 7), MAKE)
    body.add('내륜 스페이서 Ø17/Ø12 (가공)', cyl(8.5, sp, x, 0, z_lo + 8) - cyl(6, sp + 2, x, 0, z_lo + 7), MAKE)
    zr = z_hi if up else z_lo - 1                     # 구멍용 멈춤링 R28 (외륜 고정)
    body.add('구멍용 C형 멈춤링 R28 (구매)', cyl(14, 1, x, 0, zr) - cyl(12.5, 3, x, 0, zr - 1), BUY)


def build_carriage(P, joints_x):
    """캐리지: 10t 판 (관절 보스 일체) + 판 아래 모터 + 부시 + T8 너트 + 어댑터보드/강압모듈. 원점 = 판 윗면."""
    c = Body('carriage')
    cx, cy, t = P['col_x'], P['col_y'], P['car_t']
    bh, br = P['boss_h'], P['boss_r']
    top = rbox(-cx - 24, cx + 24, cy - 24, P['front_y'], -t, 0, 8)
    for jx in joints_x:
        top += cyl(br, bh, jx, 0, 0)
    for sx in (-1, 1):
        top -= cyl(14.2, 30, sx * cx, cy, -15)
    top -= cyl(8, 30, 0, cy, -15)
    for jx in joints_x:
        top -= cyl(14, bh + t - 4 + 1, jx, 0, -t + 4)    # Ø28 H7 베어링 구멍 (위에서 2개 + 외륜 스페이서 삽입)
        top -= cyl(12, 3, jx, 0, -t + 1.5)                 # Ø24 단: 아래 베어링 외륜 받침 + 축용 멈춤링 공간
        top -= cyl(11.05, 3, jx, 0, -t - 1)                # 모터 파일럿 Ø22 (같은 셋업에서 가공 -> 동심)
        top = holes(top, [(jx + sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, -t, 0)
    c.add('캐리지 판 + 관절 보스 일체 (알루 10t+보스 가공)', top, BUY, note='베어링 구멍 Ø28 H7 과 모터 파일럿 Ø22 동시 가공')
    rib = Part()
    for sx in (-1, 1):
        rib += cyl(22, -P['bush_lo_z'] - t - 4, sx * cx, cy, P['bush_lo_z'] + 4) - cyl(14.2, 70, sx * cx, cy, -65)
    rib += box(-6, 6, cy, -24, -36, -t) + cyl(16, 26, 0, cy, -36) - cyl(8, 50, 0, cy, -45)
    c.add('부시 보스 + 리브 (알루/3D프린트)', rib, MAKE)
    for sx in (-1, 1):
        c.add('무급유 플랜지 부시 Ø20 (회사재고)', Pos(sx * cx, cy, 4) * lib.oilless_bush20(), STOCK)
        c.add('무급유 플랜지 부시 Ø20 (회사재고)', Pos(sx * cx, cy, P['bush_lo_z']) * Rot(180, 0, 0) * lib.oilless_bush20(), STOCK)
    c.add('T8 안티백래시 너트 (Kobra)', Pos(0, cy, -36) * lib.t8_nut(), KOBRA)
    for jx in joints_x:
        c.add('관절 모터 (Kobra Z모터, 판 아래 직결)', Pos(jx, 0, -t) * lib.nema17_kobra(), KOBRA)
        bearing_stack(c, jx, -t + 4, bh - 1, up=True)
        c.add('축용 C형 멈춤링 S12 (구매, 슬리브 아래끝)', cyl(8.5, 1, jx, 0, -t + 3) - cyl(6, 3, jx, 0, -t + 2), BUY)
    # 어댑터 보드, 강압 모듈: 판 아래 (Z 방향으로만 움직이는 리본 끝)
    c.add('프린트헤드 어댑터 보드 (Kobra, E-CON 리본 끝 -> 끝단 10심 케이블)', Pos(-34, -45, -t) * Rot(180, 0, 0) * lib.adapter_board(), KOBRA)
    c.add('강압 모듈 24V->6.8V 5A (구매, 서보 전원)', Pos(34, -45, -t) * Rot(180, 0, 0) * lib.buck_module(), BUY)
    c.add('Z 원점 도그 (3D프린트)', box(22, 32, cy, cy + 10, 0, 20), MAKE)
    return c


def home_switch(jx, jy, ang, r=52.0, z=0.0, flip=False):
    """관절 원점 스위치: 관절축 (jx,jy) 에서 반경 r, 각도 ang. 레버가 축 쪽(반경 40~54)을 향함 -> 스톱 핑거(반경 26~41)가 누름"""
    s = lib.limit_switch()
    if flip:
        s = Rot(180, 0, 0) * s
    return Pos(jx + r * math.cos(math.radians(ang)), jy + r * math.sin(math.radians(ang)), z) * Rot(0, 0, ang + 180) * s


def hub_link(x0, x1, w, z0, z1, r_hub, r_end, slot=True):
    """링크 판: 허브 원판 + 팔 + 끝 원판, 가운데 경량 슬롯"""
    a = cyl(r_hub, z1 - z0, z=z0) + box(0, x1, -w / 2, w / 2, z0, z1) + cyl(r_end, z1 - z0, x1, 0, z0)
    if slot:                                             # 아래에서 포켓 (윗면 4 mm, 옆벽 6 mm 남김 = ㄷ자 단면)
        a -= box(r_hub + 10, x1 - r_end - 10, -w / 2 + 6, w / 2 - 6, z0 - 1, z1 - 4)
    a = holes(a, [(12 * math.cos(math.radians(q)), 12 * math.sin(math.radians(q))) for q in (45, 135, 225, 315)], 3.4, z0, z1)
    return a


def tip_wrist(body, z_bottom_of_link, motor_label, tag):
    """(5절) 끝단 손목: 링크 아래 U브래킷 + 모터(축 아래) + 원점 스위치. 반환 = 그리퍼 허브 윗면 z (축 14 mm 물림)"""
    L = C['motor_L']
    top = z_bottom_of_link
    face = top - 6 - L
    u = rbox(-25, 25, -25, 25, top - 6, top, 4)
    for sx in (-1, 1):
        for sy in (-1, 1):
            u += cyl(3.5, top - 6 - (face - 6), sx * 22, sy * 22, face - 6)
    bp = rbox(-25, 25, -25, 25, face - 6, face, 4) - cyl(11.5, 10, 0, 0, face - 8)
    bp = holes(bp, [(sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, face - 6, face)
    body.add('손목 모터 U브래킷 (3D프린트 PETG)', u + bp, MAKE)
    body.add(motor_label, Pos(0, 0, face) * Rot(180, 0, 0) * lib.nema17_kobra(), tag)
    body.add('손목 원점 스위치 (Kobra 리밋 스위치 #3, 브래킷 아래)', Pos(36, 0, face - 6) * Rot(0, 0, 180) * Rot(180, 0, 0) * lib.limit_switch(), KOBRA)
    return face - 2 - 22 + 14, face - 6 - 10


def build_tool(shaft_end_z, dog_z):
    """그리퍼 바디 (tool, jawL, jawR). 원점 = 끝단 축, z 는 캐리지 기준"""
    parts, zb = lib.gripper()
    tool = Body('tool'); jl = Body('jawL'); jr = Body('jawR')
    for k, (shp, tag) in parts.items():
        s = Pos(0, 0, shaft_end_z) * shp
        if '집게 L' in k or '패드 L' in k:
            jl.add(k, s, tag)
        elif '집게 R' in k or '패드 R' in k:
            jr.add(k, s, tag)
        else:
            tool.add(k, s, tag)
    tool.add('손목 원점 도그 (허브에서 반경 25까지, 3D프린트)', box(10, 25, -3, 3, dog_z - 1.5, dog_z), MAKE)
    return [tool, jl, jr], shaft_end_z + zb



# ====================================================================== 5절 링크
def fivebar():
    P = params_for('fivebar')
    d, L1, L2 = F['d'], F['L1'], F['L2']
    z0, z1 = F['prox_z']; dl0, dl1 = F['distL_z']; dr0, dr1 = F['distR_z']
    bh, ft = C['boss_h'], C['flange_t']
    car = build_carriage(P, [-d / 2, d / 2])
    for jx, stops, sw in ((-d / 2, F['stops_A'], F['home_A']), (d / 2, F['stops_B'], F['home_B'])):
        for a in stops:
            car.add('우레탄 스토퍼 C-USLH10 (관절 하드스톱, 회사재고)',
                    Pos(jx + F['stop_r'] * math.cos(math.radians(a)), F['stop_r'] * math.sin(math.radians(a)), 0) * lib.stopper_c_uslh10(), STOCK)
        car.add('XY 원점 스위치 (Kobra X/Y 리밋 스위치, 레버가 안쪽)', home_switch(jx, 0, sw), KOBRA)
    car.parts[0]['shape'] = holes(car.parts[0]['shape'], [(jx + F['stop_r'] * math.cos(math.radians(a)), F['stop_r'] * math.sin(math.radians(a)))
                                                          for jx, st in ((-d / 2, F['stops_A']), (d / 2, F['stops_B'])) for a in st], 4.2, -C['car_t'], 0)
    bodies = []
    for nm in ('proxA', 'proxB'):
        b = Body(nm)
        arm = hub_link(0, L1, F['prox_w'], z0, z1, 20, 15)
        arm -= cyl(9.5, 6, L1, 0, z0) + cyl(9.5, 6, L1, 0, z1 - 6) + cyl(3.5, 30, L1, 0, z0 - 5)
        arm += box(26, 41, -6, 6, 4, z0)                                      # 스톱 핑거 (팔 아래): 스토퍼에 닿고 원점 스위치 누름
        b.add(f'근위 링크 L1={L1:.0f} (알루 16t 가공, ㄷ자 포켓, 스톱 핑거 일체)', arm, MAKE)
        b.add('626ZZ 베어링 (팔꿈치, 구매)', Pos(L1, 0, z0) * lib.bearing_626(), BUY)
        b.add('626ZZ 베어링 (팔꿈치, 구매)', Pos(L1, 0, z1 - 6) * lib.bearing_626(), BUY)
        b.add('출력 슬리브 Ø12/Ø5 + 플랜지 (가공, 모터축 직결)', sleeve(-C['car_t'] + 2.5, bh + 0.5 + ft), MAKE)
        bodies.append(b)
    b = Body('distL')
    w2 = F['dist_w'] / 2
    link = cyl(w2 + 1, dl1 - dl0) + box(0, L2, -w2, w2, 0, dl1 - dl0) + cyl(w2 + 1, dl1 - dl0, L2, 0)
    link = Pos(0, 0, dl0) * (link - cyl(3, 30, 0, 0, -5) - cyl(3, 30, L2, 0, -5))
    b.add(f'원위 링크 L L2={L2:.0f} (알루 10t x 24 가공)', link, MAKE)
    b.add(f'힌지핀 Ø6 g7 (회사재고 E-SHCCG6-73, {dl1 - z0 + 3:.0f}mm로 절단)', Pos(0, 0, dl1) * lib.hinge_pin(dl1 - z0 + 3), STOCK,
          note='원위 링크에 압입, 근위 링크 626 2개 관통, 아래 멈춤링')
    b.add('와셔 C-WSSA20-6-5 x1 (팔꿈치 스페이서, 회사재고)', cyl(10, dl0 - z1, 0, 0, z1) - cyl(3, 100, 0, 0, -10), STOCK)
    b.add(f'힌지핀 Ø6 g7 (회사재고 E-SHCCG6-75, 끝단 {dr1 - dl0:.0f}mm로 절단)', Pos(L2, 0, dr1) * lib.hinge_pin(dr1 - dl0, ring=False), STOCK,
          note='원위L 끝에 압입(나사 고정), 원위R 626 관통, 위 플랜지로 고정')
    hub_top, dog_z = tip_wrist_on(b, L2, dl0)
    bodies.append(b)
    b = Body('distR')
    link = cyl(w2 + 1, dr1 - dr0) + box(0, L2, -w2, w2, 0, dr1 - dr0) + cyl(w2 + 1, dr1 - dr0, L2, 0)
    link = Pos(0, 0, dr0) * (link - cyl(3, 30, 0, 0, -5) - cyl(9.5, 7, L2, 0, 1) - cyl(3.5, 30, L2, 0, -5))
    b.add(f'원위 링크 R L2={L2:.0f} (알루 10t x 24 가공)', link, MAKE)
    b.add('626ZZ 베어링 (끝단, 구매)', Pos(L2, 0, dr0 + 1) * lib.bearing_626(), BUY)
    b.add(f'힌지핀 Ø6 g7 (회사재고 E-SHCCG6-73, {dr1 - z0 + 3:.0f}mm로 절단)', Pos(0, 0, dr1) * lib.hinge_pin(dr1 - z0 + 3), STOCK,
          note='원위 링크에 압입, 근위 링크 626 2개 관통, 아래 멈춤링')
    b.add('와셔 C-WSSA20-6-5 x3 (팔꿈치 스페이서, 회사재고)', cyl(10, 15, 0, 0, z1) - cyl(3, 100, 0, 0, -10), STOCK)
    b.add('팔꿈치 스페이서 Ø20 (3D프린트)', cyl(10, dr0 - z1 - 15, 0, 0, z1 + 15) - cyl(3, 100, 0, 0, -10), MAKE)
    b.add('끝단 스페이서 (3D프린트)', cyl(8, dr0 - dl1, L2, 0, dl1) - cyl(3.2, 100, L2, 0, -10), MAKE)
    bodies.append(b)
    tools, tip_z = build_tool(hub_top, dog_z)
    bodies += tools
    zc_min = math.ceil(C['tip_min'] - tip_z)     # 집게 끝 최저 = 베이스판 윗면 + 3
    zc_max = zc_min + C['z_stroke']
    base = build_base(P, zc_max)
    return [base, car] + bodies, dict(zc_min=zc_min, zc_max=zc_max, tip_z=tip_z, col_h=P['col_h'])


def tip_wrist_on(b, L2, link_bottom):
    sub = Body('tmp')
    z = tip_wrist(sub, link_bottom, '손목 모터 (Kobra X모터) 직결', KOBRA)
    for p in sub.parts:
        b.add(p['label'], Pos(L2, 0, 0) * p['shape'], p['tag'], note=p['note'])
    return z


# ====================================================================== 직렬
def serial():
    P = params_for('serial')
    L1, L2 = S['L1'], S['L2']
    a0, a1 = S['l1_z']; e0, e1 = S['elbow_boss_z']; b0, b1 = S['l2_z']
    bh, ft, t = C['boss_h'], C['flange_t'], C['car_t']
    car = build_carriage(P, [0.0])
    for a in S['stops_1']:
        car.add('우레탄 스토퍼 C-USLH10 (J1 하드스톱, 회사재고)',
                Pos(S['stop_r'] * math.cos(math.radians(a)), S['stop_r'] * math.sin(math.radians(a)), 0) * lib.stopper_c_uslh10(), STOCK)
    car.add('J1 원점 스위치 (Kobra X 리밋 스위치, 레버가 안쪽)', home_switch(0, 0, S['home_1']), KOBRA)
    car.parts[0]['shape'] = holes(car.parts[0]['shape'], [(S['stop_r'] * math.cos(math.radians(a)), S['stop_r'] * math.sin(math.radians(a))) for a in S['stops_1']], 4.2, -t, 0)
    # 링크1: 허브 + 팔 + 팔꿈치 보스 (베어링 2개, 아래에서 삽입) 일체
    l1 = Body('link1')
    arm = hub_link(0, L1, S['l1_w'], a0, a1, 22, 24, slot=False)   # 링크1은 비틀림을 받으므로 포켓 없는 통판 (ㄷ자 단면은 비틀림 강성이 1/14)
    arm += cyl(24, e1 - e0, L1, 0, e0)
    arm -= cyl(14, e1 - 5 - (e0 - 1), L1, 0, e0 - 1)       # Ø28 H7 베어링 구멍 21..47 (아래에서 2개 + 외륜 스페이서)
    arm -= cyl(12, 3.5, L1, 0, e1 - 5) + cyl(11.05, 2.5, L1, 0, e1 - 2)   # Ø24 단 47..50.5 (외륜 받침, 축용 멈춤링 공간) + 모터 파일럿 Ø22
    arm = holes(arm, [(L1 + sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, e0, e1)
    arm += box(26, 41, -6, 6, 4, a0)                                                    # J1 스톱 핑거 (팔 아래)
    l1.add(f'링크1 L1={L1:.0f} (허브 + 팔꿈치 보스 일체, 알루 16t 통판 가공)', arm, MAKE)
    l1.add('출력 슬리브 Ø12/Ø5 + 플랜지 (가공, 모터축 직결)', sleeve(-t + 2.5, bh + 0.5 + ft), MAKE)
    l1.add('J2 팔꿈치 모터 (Kobra Z모터 #2, 링크1 위 직결)', Pos(L1, 0, e1) * Rot(180, 0, 0) * lib.nema17_kobra(), KOBRA)
    bearing_stack(l1, L1, e0 + 1, e1 - 5, up=False)
    l1.add('축용 C형 멈춤링 S12 (구매, 슬리브 윗끝)', cyl(8.5, 1, L1, 0, e1 - 5) - cyl(6, 3, L1, 0, e1 - 6), BUY)
    l1.add('J2 범퍼 (TPU 3D프린트, 하드스톱 약 -160°)', box(L1 - 76, L1 - 64, -10, 10, 4, a0), MAKE)
    l1.add('J2 원점 스위치 (Kobra Y 리밋 스위치, 레버 -y, 약 -146°에서 눌림)',
           Pos(L1 - 50, 0, a0) * Rot(0, 0, -90) * Rot(180, 0, 0) * lib.limit_switch(), KOBRA)
    # 링크2 (프레임 = 팔꿈치 축): 링크1 아래, 끝에 손목 모터를 포켓에 얹음
    l2 = Body('link2')
    arm2 = hub_link(0, L2, S['l2_w'], b0, b1, 20, 26)
    wf = b0 + 9                                              # 손목 모터 장착면 (링크2 끝 포켓 바닥, 바닥 두께 9)
    arm2 -= box(L2 - 21.3, L2 + 21.3, -21.3, 21.3, wf, b1 + 1) + cyl(11.05, 3, L2, 0, wf - 2) + cyl(3, 30, L2, 0, b0 - 5)
    arm2 = holes(arm2, [(L2 + sx * 15.5, sy * 15.5) for sx in (-1, 1) for sy in (-1, 1)], 3.4, b0, wf)
    l2.add(f'링크2 L2={L2:.0f} (알루 15t 가공, ㄷ자 포켓, 끝단 모터 포켓)', arm2, MAKE)
    l2.add('출력 슬리브 Ø12/Ø5 + 플랜지 (가공, 모터축 직결)', sleeve(b1, e1 - 2.5, flange_at_top=False), MAKE)
    l2.add('손목 모터 (Kobra X모터) 링크2 끝 포켓에 직결', Pos(L2, 0, wf) * Rot(180, 0, 0) * lib.nema17_kobra(), KOBRA)
    l2.add('손목 원점 스위치 (Kobra 리밋 스위치 #3, 링크2 아래)', Pos(L2, 0, 0) * home_switch(0, 0, 0, r=36, z=b0, flip=True), KOBRA)
    hub_top = b0 - 1                                   # 그리퍼 허브 윗면 (링크2 아래 1 mm), 모터축 끝 = wf-24
    tools, tip_z = build_tool(hub_top, b0 - 10)
    zc_min = math.ceil(C['tip_min'] - tip_z)
    zc_max = zc_min + C['z_stroke']
    base = build_base(P, zc_max)
    return [base, car, l1, l2] + tools, dict(zc_min=zc_min, zc_max=zc_max, tip_z=tip_z, col_h=P['col_h'])


# ====================================================================== 내보내기
def export(name, bodies, info, pose):
    out = os.path.join(ROOT, 'out', name); stl = os.path.join(out, 'stl'); os.makedirs(stl, exist_ok=True)
    P = params_for(name)
    meta = {'robot': name, 'common': P, 'arm': F if name == 'fivebar' else S, 'info': info, 'bodies': {}}
    children = []; bom = {}
    for b in bodies:
        meta['bodies'][b.name] = []
        for i, p in enumerate(b.parts):
            fn = f'{b.name}_{i:02d}.stl'
            export_stl(p['shape'], os.path.join(stl, fn), tolerance=0.25, angular_tolerance=0.3)
            bb = p['shape'].bounding_box()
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


def pose_fivebar(info):
    import kinematics as K
    st = K.fivebar_ik(0.0, 170.0)
    zc = info['zc_min'] + 50
    L = lambda x, y, a=0: Location((x, y, zc), (0, 0, 1), a)
    return {'base': Location(), 'carriage': Location((0, 0, zc)),
            'proxA': L(-F['d'] / 2, 0, st['qA']), 'proxB': L(F['d'] / 2, 0, st['qB']),
            'distL': L(*st['EA'], st['phiL']), 'distR': L(*st['EB'], st['phiR']),
            'tool': L(0, 170, 0), 'jawL': L(0, 170, 0), 'jawR': L(0, 170, 0)}


def pose_serial(info):
    import kinematics as K
    st = K.serial_ik(0.0, 190.0)
    zc = info['zc_min'] + 50
    L = lambda x, y, a=0: Location((x, y, zc), (0, 0, 1), a)
    return {'base': Location(), 'carriage': Location((0, 0, zc)),
            'link1': L(0, 0, st['q1']), 'link2': L(*st['E'], st['q1'] + st['q2']),
            'tool': L(0, 190, 0), 'jawL': L(0, 190, 0), 'jawR': L(0, 190, 0)}



if __name__ == '__main__':
    which = sys.argv[1:] or ['fivebar', 'serial']
    if 'fivebar' in which:
        bodies, info = fivebar(); export('fivebar', bodies, info, pose_fivebar(info))
    if 'serial' in which:
        bodies, info = serial(); export('serial', bodies, info, pose_serial(info))
