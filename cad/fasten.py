"""체결 나사·너트 모델 + 위치 기록 (V5.2, 사용자 2026-12-09 "볼트는 모델링을 왜 안 넣었나", "센서 체결 구멍이 없는 게 있다").
put() 으로 넣은 나사는 바디에 실제 형상(머리 + 몸통, 필요하면 너트)으로 들어가고, REG 에 위치·방향·호칭이 남아
analysis/check_fasteners.py 가 '구멍 없음 / 머리 간섭 / 몸통이 아무것도 안 잡음' 을 자동으로 검사한다.
규약: p = 머리 아랫면 중심, n = 몸통 방향 (머리 -> 끝). 길이 L = 머리 아래 길이."""
import math
from build123d import *
from lib import cyl, KOBRA, BUY, STOCK

HEAD = {2: (3.8, 2.0), 2.5: (4.5, 2.5), 3: (5.5, 3.0), 4: (7.0, 4.0), 5: (8.5, 5.0), 6: (10.0, 6.0)}   # 육각 구멍붙이 머리 (지름, 높이)
PAN = {2: (4.0, 1.6), 2.5: (5.0, 1.8), 3: (5.6, 2.1)}                                                  # 접시/냄비 머리 (셀프탭)
NUT = {2.5: (5.0, 2.0), 3: (5.5, 2.4), 4: (7.0, 3.2), 5: (8.0, 4.0)}                                   # 맞변, 높이
NYLOC = {3: 4.0, 4: 5.0, 5: 5.0}

REG = []          # dict(body, label, p, n, d, L, head, nut, kind)


def _loc(p, n):
    """원점 -> p, 로컬 -z -> n"""
    n = Vector(*n).normalized()
    z = -n
    a = Vector(1, 0, 0) if abs(z.X) < 0.9 else Vector(0, 1, 0)
    x = a.cross(z).normalized(); y = z.cross(x)
    return Location(Plane(origin=Vector(*p), x_dir=x, z_dir=z))


def _cham(shape, sel, c):
    try:
        return chamfer(sel(shape), c)
    except Exception:
        return shape


def screw_shape(d, L, head='sh'):
    """V5.4 상세: 머리 윗모서리 모따기, 육각 구멍 (맞변 = 렌치 호칭, CB 규격), 나사 끝 모따기, 머리 아래 R"""
    hd, hh = (HEAD if head == 'sh' else PAN)[d]
    hdd = cyl(hd / 2, hh)
    hdd = _cham(hdd, lambda s: s.edges().group_by(Axis.Z)[-1], 0.08 * hd if head == 'sh' else 0.25 * hh)
    shank = cyl(d / 2 * 0.98, L, z=-L)
    shank = _cham(shank, lambda s: s.edges().group_by(Axis.Z)[0], 0.12 * d)
    s = hdd + shank
    if head == 'sh':
        wr = {2: 1.5, 2.5: 2.0, 3: 2.5, 4: 3.0, 5: 4.0, 6: 5.0}.get(d, 0.8 * d)        # 육각 렌치 맞변 (JIS B 1176)
        s -= Pos(0, 0, hh - 0.6 * d) * extrude(RegularPolygon(wr / math.sqrt(3), 6), 0.6 * d + 0.1)
    else:
        s -= Pos(0, 0, hh - 1.0) * (Box(hd * 0.7, 0.6, 1.2) + Box(0.6, hd * 0.7, 1.2))      # + 홈
    return s


def nut_shape(d, nyl=False, h_over=None):
    """V5.4 상세: 육각 너트 양면 모따기 (원뿔 2개와 교차 -> 꼭짓점만 깎임). 나일론 너트는 끝 쪽(-z)에 나일론 링.
    원점 = 자리면 (머리 쪽), 너트는 -z 로"""
    s, hh = NUT[d]
    hh = h_over or hh
    A = (Align.CENTER, Align.CENTER, Align.MIN)
    hexp = Pos(0, 0, -hh) * extrude(RegularPolygon(s / math.sqrt(3), 6), hh)
    k = hh * 1.2
    c1 = Pos(0, 0, -hh) * Cone(s / 2, s / 2 + k, hh, align=A)
    c2 = Pos(0, 0, -hh) * Cone(s / 2 + k, s / 2, hh, align=A)
    try:
        hexp = hexp & c1 & c2
    except Exception:
        pass
    h = hh
    if nyl:
        h = NYLOC.get(d, hh * 1.4)
        hexp = hexp + cyl(s / 2 * 0.9, h - hh + 0.01, z=-h)
    return hexp - cyl(d / 2, h + 2, z=-h - 1)


def put(body, d, L, p, n, use, tag=KOBRA, head='sh', nut=None, kind='insert', note='', src=None):
    """나사 1개 (+ 너트) 를 body 에 넣는다.
    nut = None 또는 (머리 아랫면에서 너트 자리면까지 거리 = 조이는 두께, nylon 여부). 너트는 그 자리면에서 몸통 방향(끝 쪽)으로 놓임.
    kind = insert(열압입 인서트) / tap(프린트에 직접 탭·셀프탭) / nut / thread(상대 부품 암나사)"""
    src = src or {KOBRA: 'Kobra 분해', BUY: '구매', STOCK: '회사재고'}[tag]
    hn = '셀프탭 ' if head == 'pan' else ''
    lab = f'체결 {hn}M{d:g}x{L:g}{" + 너트" if nut else ""} ({src}) - {use}'
    T = _loc(p, n)
    body.add(lab, T * screw_shape(d, L, head), tag, note=note)
    nd = nh = 0.0
    if nut:
        dist, nyl, hov = (tuple(nut) + (None,))[:3] if isinstance(nut, tuple) else (nut, False, None)
        nd, nh = dist, (NYLOC.get(d, NUT[d][1] * 1.4) if nyl else (hov or NUT[d][1]))
        thin = ' 3종(얇은)' if hov else ''
        body.add(f'체결 너트 M{d:g}{" 나일론" if nyl else ""}{thin} ({src}) - {use}', T * Pos(0, 0, -dist) * nut_shape(d, nyl, hov), tag)
    REG.append(dict(body=body.name, label=lab, p=[float(v) for v in p], n=[float(v) for v in Vector(*n).normalized()],
                    d=d, L=L, head=head, nut=bool(nut), nut_d=nd, nut_h=nh, nut_s=NUT[d][0] if nut else 0, kind=kind))


def hole(d, depth, p, n, extra=1.0):
    """p 에서 n 방향으로 depth 깊이 구멍 (p 뒤로 extra 만큼 더 뚫음). 반환 = 빼낼 원기둥"""
    return _loc(p, n) * cyl(d / 2, depth + extra, z=-depth)


def cbore(d, depth, p, n, out=20.0):
    """머리 자리: p(머리 아랫면)에서 n 반대쪽(머리 쪽)으로 out 만큼 지름 d 로 판다"""
    return _loc(p, n) * cyl(d / 2, out)


def reset():
    REG.clear()
