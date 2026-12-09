# Illustrated wiring diagram (V2) with real part photos.
# Photos of Kobra parts: 1coderookie "Kobra2MaxInsights" (github.com/1coderookie/Kobra2MaxInsights), servo: user's stock photo.
import os
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
from PIL import Image

plt.rcParams['font.family'] = ['NanumGothic', 'Malgun Gothic']
plt.rcParams['svg.fonttype'] = 'none'
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'img')
W, H = 280, 182
fig = plt.figure(figsize=(28, 18.2))
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')

C = dict(x='#1f6feb', y='#1a7f37', z='#d97706', e='#8250df', p='#cf222e', g='#24292f', s='#bf3989', v='#e36209')

def img(name, x, y, w, border='#57606a', crop=None):
    im = Image.open(os.path.join(D, name)).convert('RGB')
    if crop: im = im.crop(crop)
    h = w * im.height / im.width
    ax.imshow(im, extent=(x, x + w, y, y + h), zorder=2, interpolation='antialiased')
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=border, lw=1.0, zorder=3))
    return h

def cap(x, y, title, lines=(), ha='left', fs=10.5):
    ax.text(x, y, title, fontsize=fs, fontweight='bold', ha=ha, va='top', zorder=5)
    for i, l in enumerate(lines):
        ax.text(x, y - 2.6 - i * 2.3, l, fontsize=8.6, ha=ha, va='top', color='#424a53', zorder=5)

def zone(x, y, w, h, title, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0,rounding_size=2', fc=color, ec='#8c959f', lw=1.2, zorder=0))
    ax.text(x + 2, y + h - 1.5, title, fontsize=13, fontweight='bold', va='top', color='#24292f', zorder=1)

def wire(pts, color, label=None, at=None, lw=3.0, ls='-', fs=9, rot=0):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=lw, ls=ls, solid_capstyle='round', solid_joinstyle='round', zorder=4)
    ax.plot([xs[-1]], [ys[-1]], 'o', color=color, ms=6, zorder=4)
    if label:
        ax.text(*at, label, fontsize=fs, color=color, ha='center', va='center', rotation=rot, fontweight='bold',
                bbox=dict(fc='white', ec=color, lw=0.8, boxstyle='round,pad=0.25'), zorder=6)

def tag(x, y, t, color):
    ax.text(x, y, t, fontsize=8.5, color='white', ha='center', va='center', fontweight='bold',
            bbox=dict(fc=color, ec='none', boxstyle='round,pad=0.25'), zorder=7)

# ---------- title ----------
ax.text(3, 179, 'Kobra 재활용 SCARA V4 단독형 배선도 (최종, 실물 사진판)', fontsize=22, fontweight='bold', va='top')
ax.text(3, 173.2, '5절 링크 / 직렬 SCARA 공통. 보드 1장(Trigorilla Spe A)으로 스테퍼 4축 + 서보 그리퍼.  '
        '선 색 = 보드 커넥터.  핀 순서·선 색은 분해할 때 실물로 확인 (실측 전 설계안, 2026-12-06)',
        fontsize=10.5, va='top', color='#424a53')

# ---------- zones ----------
zone(120, 90, 157, 76, '① 전장 인클로저 (로봇 뒤, 책상 위 단독형)', '#f6f8fa')
zone(3, 90, 112, 76, '② Z 캐리지 (위아래로 움직임)', '#eef6ff')
zone(3, 3, 112, 82, '④ 끝단 (손목 + 그리퍼)', '#fbefff')
zone(120, 3, 70, 82, '③ 컬럼', '#fff8e6')
zone(195, 3, 82, 82, '⑤ 참고: 보드 커넥터 핀 배치 / 채널 할당', '#ffffff')

# ---------- board ----------
BX, BW = 128, 92
bh = img('mainboard_K2Pro_labeled_web.jpg', BX, 104, BW, border='#24292f')
BT = 104 + bh
def bp(px, py):
    return (BX + px / 1142 * BW, BT - py / 643 * bh)
cap(158, 102.5, '메인보드 Trigorilla Spe A V1.0.0  (Kobra 보드 A)', ['TMC2209 x4 → 독립 채널 X / Y / Z / E', 'ZL과 ZR은 같은 Z 드라이버. 보드 B는 예비'])

pE, pX, pY, pZ = bp(14, 230), bp(14, 395), bp(185, 625), bp(300, 625)
pPow, pFan = bp(700, 60), bp(502, 42)
for p, t, c in [(pE, 'E', C['e']), (pX, 'X', C['x']), (pY, 'Y', C['y']), (pZ, 'ZL', C['z'])]:
    ax.add_patch(Circle(p, 1.6, fc=c, ec='white', lw=1.2, zorder=6))

# fan
ax.add_patch(Circle((166, 161), 3.0, fc='#57606a', ec='#24292f', zorder=3))
ax.add_patch(Circle((166, 161), 1.0, fc='#d0d7de', ec='none', zorder=3))
ax.text(170.5, 161, '보드 팬 80 mm 24V (Kobra) → MB-FAN', fontsize=8.6, va='center', zorder=5)
wire([pFan, (pFan[0], 158.2), (166, 158.2)], C['g'], lw=1.6)

# ---------- power chain ----------
# battery (outside enclosure)
ax.add_patch(FancyBboxPatch((226, 168), 48, 10, boxstyle='round,pad=0,rounding_size=1', fc='#2d333b', ec='#24292f', zorder=3))
ax.text(250, 174.8, 'AC 220V 콘센트', color='white', fontsize=10, ha='center', fontweight='bold', zorder=4)
ax.text(250, 171, 'Kobra 순정 전원 코드', color='#d0d7de', fontsize=8.6, ha='center', zorder=4)
# fuse
ax.add_patch(Rectangle((236, 152), 14, 5, fc='#f6f8fa', ec='#57606a', lw=1.2, zorder=3))
ax.add_patch(Rectangle((239, 153.2), 8, 2.6, fc='#fff1c2', ec='#9a6700', zorder=3))
ax.text(252, 154.5, 'Kobra AC 인렛\n+ 스위치 + 퓨즈', fontsize=8.6, va='center', zorder=5)
# DDR-240B-24
ax.add_patch(Rectangle((232, 124), 22, 22, fc='#c9ced4', ec='#424a53', lw=1.4, zorder=3))
for i in range(4):
    ax.add_patch(Rectangle((234 + i * 4.8, 142.5), 3.2, 2.4, fc='#2da44e', ec='#1a7f37', zorder=4))
    ax.add_patch(Rectangle((234 + i * 4.8, 125.2), 3.2, 2.4, fc='#2da44e', ec='#1a7f37', zorder=4))
ax.text(243, 137.5, 'Kobra PSU', fontsize=8, ha='center', fontweight='bold', zorder=5)
ax.text(243, 133.8, '24V 500W', fontsize=8.6, ha='center', fontweight='bold', zorder=5)
ax.text(243, 130.4, 'AC 220V\nOUT 24V 21A', fontsize=7, ha='center', va='center', zorder=5)
ax.text(256, 137, 'SMPS (재사용)\n213.9×113×50 mm\n인클로저 뒤, 단자 커버', fontsize=8.6, va='center', zorder=5)
# E-stop
ax.add_patch(Rectangle((236, 101), 14, 14, fc='#ffd33d', ec='#9a6700', lw=1.2, zorder=3))
ax.add_patch(Circle((243, 108), 5.0, fc='#cf222e', ec='#82071e', lw=1.5, zorder=4))
ax.add_patch(Circle((243, 108), 3.2, fc='#e5534b', ec='none', zorder=4))
ax.text(252, 108, '비상정지\n버섯 NC\n(뚜껑, 구매)', fontsize=8.6, va='center', zorder=5)
# power wires
wire([(243, 168), (243, 157)], C['p'], 'AC', (231, 162.5), fs=8)
wire([(243, 152), (243, 146)], C['p'])
wire([(243, 124), (243, 115)], C['p'], '24V AWG18', (229, 119.5), fs=8)
wire([(236, 108), (226, 108), (226, 160), (pPow[0], 160), pPow], C['p'], '24V → POWER (+/−)', (205, 160), fs=9)
ax.text(203, 156.6, '순정 MOSFET 보드 없이 직결, 극성 확인', fontsize=8, color=C['p'], ha='center', zorder=6)

# ---------- carriage ----------
# adapter board
ah = img('head_K2Plus_distri-pcb_labeled_web.jpg', 60, 136, 50, border=C['e'])
cap(60, 135, '프린트헤드 어댑터 보드 (Kobra)', ['E-CON 리본을 모터/팬/LEVEL/히터로 분기', '캐리지 판 아래 장착'])
wire([pE, (117, pE[1]), (117, 148), (110, 148)], C['e'], 'E-CON 24핀 리본 ~0.5 m', (117, 156), fs=8.6, rot=90)
# buck
bkh = img('PSU_StepDown_web.jpg', 8, 148, 24, border=C['v'])
cap(33.5, 160.6, '강압 모듈 24V → 6.8V', ['5A급 (XL4016 계열, 구매)', '사진은 같은 형태 예시(LM2596)', '캐리지 판 아래'], fs=9.6)
wire([(60, 140), (52, 140), (52, 146), (20, 146), (20, 148)], C['v'], 'HEATER 24V', (36, 143.4), lw=2.2, fs=8)

# J1 motor + switch (right lower)
mh = img('axes_K2Pro_X-motor_web.jpg', 62, 104, 19)
cap(62, 102.6, 'J1 모터 (Kobra Z모터 #1)', ['5절: 왼쪽 qA / 직렬: 어깨'], fs=9.6)
sh = img('axes_K2Pro_X-limit-switch_frontview_web.jpg', 89, 106, 11)
cap(85, 102.6, 'J1 원점 스위치', ['Kobra X 리밋'], fs=9.6)
wire([pX, (113, pX[1]), (113, 120), (81, 120), (81, 113)], C['x'], None, lw=3)
wire([(100, 120), (100, 117)], C['x'], lw=1.8)
tag(105, 124.5, 'X-CON 14핀 리본 ~0.55 m', C['x'])

# J2 motor + switch (left lower)
img('axes_K2Pro_X-motor_web.jpg', 8, 104, 19)
cap(8, 102.6, 'J2 모터 (Kobra Z모터 #2)', ['5절: 오른쪽 qB', '직렬: 팔꿈치, 링크1 끝 (+0.2 m)'], fs=9.6)
img('axes_K2Pro_X-limit-switch_frontview_web.jpg', 33, 106, 11)
cap(33, 102.6, 'J2 원점 스위치', ['Kobra Y 리밋'], fs=9.6)
wire([pY, (pY[0], 97), (118.5, 97), (118.5, 93), (46, 93), (46, 124), (27, 124), (27, 117.5)], C['y'], None, lw=3)
wire([(46, 124), (38.5, 124), (38.5, 116.5)], C['y'], lw=1.8)
tag(80, 93, 'Y-CON 7핀 XH ~0.55 m', C['y'])

# ---------- column ----------
zh = img('zmotor.jpg', 123, 8, 36)
cap(161, 30, 'Z 모터 (Kobra Z모터 #3)', ['컬럼 아래, 축 위 (밀어 올림)', '커플러 5-8 + T8 리드스크루', 'ZR 커넥터는 비움'], fs=9.6)
wire([pZ, (pZ[0], 8 + zh)], C['z'], 'ZL 4핀 XH ~0.3 m', (pZ[0], 44), fs=8.6, rot=90)
fh = img('fil-sens-front_web.jpg', 123, 52, 20)
cap(156, 68, 'Z 원점 센서', ['Kobra 리밋 스위치 #4', '컬럼 위, 도그가 레버를 밈'], fs=9.6)
wire([(113, 124), (115.5, 124), (115.5, 62), (123, 62)], C['x'], 'X-CON FILAMENT', (115.5, 74), lw=1.8, ls='--', fs=8, rot=90)

# ---------- tip ----------
wh = img('axes_K2Pro_X-motor_web.jpg', 8, 40, 30)
cap(8, 38.5, '손목 모터 (Kobra X모터)', ['5절: U브래킷 / 직렬: 링크2 끝', '어댑터 EXTRUDER 출력'], fs=9.6)
img('axes_K2Pro_X-limit-switch_frontview_web.jpg', 44, 42, 16)
cap(42, 38.5, '손목 원점 스위치', ['Kobra 리밋 #3', '어댑터 LEVEL 입력'], fs=9.6)
svh = img('servo.jpg', 68, 36, 19)
cap(66, 34.5, '35kg 디지털 서보', ['회사재고, 그리퍼 구동', '6.8V / 신호 PWM'], fs=9.6)
# 10-core trunk
wire([(60, 137), (56, 137), (56, 88), (56, 82)], C['s'], None, lw=4.5)
wire([(20, 146), (20, 141), (56, 141)], C['v'], '6.8V', (38, 138.6), lw=2.2, fs=8)
tag(56, 87.5, '10심 AWG24 유연 케이블 ~0.9 m', C['s'])
wire([(56, 82), (56, 72), (23, 72), (23, 40 + wh)], C['s'], None, lw=3)
wire([(52, 72), (52, 42 + 16 * 258 / 272)], C['s'], lw=1.8)
wire([(56, 72), (77, 72), (77, 36 + svh)], C['s'], lw=2.4)

# 10-core table
tx, ty = 90, 80
ax.text(tx, ty, '10심 케이블 심선 배정', fontsize=10, fontweight='bold', va='top')
rows = [('1-4', '손목 모터 A1 A2 B1 B2'), ('5', '손목 스위치 (LEVEL)'), ('6', '서보 신호 ← 파트팬 출력'),
        ('', '+ 1 kΩ 풀업, PWM 반전 (확인 필요)'), ('7-8', '서보 +6.8V (2심 병렬)'), ('9-10', 'GND (2심 병렬)')]
for i, (a, b) in enumerate(rows):
    ax.text(tx, ty - 3.4 - i * 2.4, a, fontsize=8.6, va='top', fontweight='bold', color=C['s'])
    ax.text(tx + 5, ty - 3.4 - i * 2.4, b, fontsize=8.6, va='top')

# notes in tip zone
notes = ['· 움직이는 구간(컬럼, 팔꿈치)은 링크에 클립 고정, 관절마다 루프',
         '· 손목은 ±180° 이내로 제한 (케이블 꼬임 방지)',
         '· 서보 24V는 E-CON의 핫엔드 히터 선 → 펌웨어로 서보 전원 차단 가능',
         '· 히터·서미스터·핫베드·가속도센서는 연결하지 않음']
for i, t in enumerate(notes):
    ax.text(6, 18 - i * 3.2, t, fontsize=9, va='top', color='#424a53')

# ---------- reference ----------
ph = img('mobo_K2Pro_pinout_labeled_web.jpg', 198, 44, 76, border='#8c959f')
tab = [('보드 채널', '5절 링크', '직렬 SCARA'),
       ('X  (X-CON)', 'J1 왼쪽 qA', 'J1 어깨'),
       ('Y  (Y-CON)', 'J2 오른쪽 qB', 'J2 팔꿈치'),
       ('Z  (ZL)', 'Z 승강', 'Z 승강'),
       ('E  (E-CON)', '손목', '손목'),
       ('파트팬 / 히터', '서보 신호 / 전원', '서보 신호 / 전원')]
cols = [198, 222, 247]
for r, row in enumerate(tab):
    for c, t in enumerate(row):
        ax.text(cols[c], 40 - r * 3.3, t, fontsize=9.2, va='top', fontweight='bold' if r == 0 or c == 0 else 'normal',
                color=[C['g'], C['x'], C['y'], C['z'], C['e'], C['s']][r] if c == 0 else '#24292f')
ax.plot([198, 274], [36.8, 36.8], color='#8c959f', lw=0.8)
ax.text(198, 18.5, '원점: J1 = X LIMIT, J2 = Y LIMIT, Z = FILAMENT (X-CON), 손목 = LEVEL (어댑터).\n'
        'FILAMENT·LEVEL의 MCU 핀 이름은 공개 자료에 없음 → 보드에서 확인 (TBD).\n'
        '드라이버 전류 시작값: J1/J2 0.5 A, Z 0.6 A, 손목 0.4 A (RMS).',
        fontsize=8.4, va='top', color='#424a53', linespacing=1.5)
ax.text(198, 7.5, '사진 출처: 보드·어댑터·모터·스위치·센서·강압모듈 = 1coderookie "Kobra2MaxInsights"\n'
        '(Kobra 2 Pro/Plus 동일 부품 사진). 서보 = 회사재고 실물 사진.',
        fontsize=7.6, va='top', color='#6e7781', linespacing=1.4)

out = os.path.dirname(os.path.abspath(__file__))
fig.savefig(os.path.join(out, 'wiring_illustrated.png'), dpi=110)
fig.savefig(os.path.join(out, 'wiring_illustrated.pdf'))
fig.savefig(os.path.join(out, 'wiring_illustrated.svg'))
print('ok')
