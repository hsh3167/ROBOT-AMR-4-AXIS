"""V5 구매품 목록 (사용자 2026-12-09 "추가구매가 너무 많다" -> 나사·케이블·타이는 Kobra 분해품으로) (미스미 형번). make_bom_v5.py 와 sim/build_sim.py 가 같이 씀.
model = 모델(bom.csv) 품목 이름에 들어 있는 글자 -> 그 줄에 형번·단가를 붙임 (모델 개수 사용).
model 이 None 이면 모델에 없는 추가 구매 줄 (qty 사용).
robots = 'both' / 'serial' / 'fivebar'.
단가 = 국내 소매 추정 (원). 미스미 코리아 가격은 로그인·수량에 따라 다르므로 구매 전 확인.
'확인' 이 붙은 형번은 미스미 사이트에서 호칭·사양을 다시 확인할 것."""

SUB = {'1': '1 베이스/Z 컬럼', '2': '2 캐리지/관절', '3': '3 링크/팔꿈치', '4': '4 손목/그리퍼', '5': '5 전장'}

PURCHASE = [
    # --- 모델에 있는 구매품
    dict(model='평와셔 M10', code='C-WSSA20-10-2', maker='미스미', price=300,
         spec='외경 20, M10용, 두께 2, 저탄소강 3가 크로메이트', robots='both'),
    dict(model='6001ZZ 베어링', code='B6001ZZ', maker='미스미', price=2500,
         spec='깊은 홈 볼베어링 12x28x8 양쪽 실드. 관절 2개 x 2 (회사재고 BGHK 홀더에서는 분해 불가 - 사용자 확인 2026-12-09)', robots='both'),
    dict(model='체결 M3x30 (구매)', code='CB3-30', maker='미스미', price=150,
         spec='육각 구멍붙이 볼트 M3x30 강 흑색 (그리퍼 하우징, Kobra 에 이 길이 없음)', robots='both'),
    dict(model='체결 M3x20 + 너트 (구매)', code='CB3-20 + HNT3-ST3W-M3', maker='미스미', price=200,
         spec='M3x20 볼트 1 + M3 너트 1 (그리퍼 허브 클램프)', robots='both'),
    dict(model='강압 모듈', code='시판 XL4015 5A 모듈', maker='시판 (미스미는 TDK i3A 등 고가품만)', price=8000,
         spec='24V -> 6.8V 가변, 5A, 54x26 mm', robots='both'),
    dict(model='비상정지 버섯', code='시판 Ø22 버섯형 1b 10A (LA38 계열) / 미스미 EBB2201 (정격 확인)', maker='시판 또는 미스미', price=5000,
         spec='Ø22 장착, NC, 누르면 잠기고 돌려서 복귀. 24V 주전원을 직접 끊으므로 DC 24V 5 A 이상 정격', robots='both'),
    dict(model='M5 핀 볼트', code='CB5-40 / CB5-60 / CB5-80 각 1', maker='미스미', price=500,
         spec='5절 팔꿈치 2·끝단 1 관절 핀 (육각 구멍붙이 볼트 M5 강). Kobra V휠 볼트는 짧아서 이 길이는 없음', robots='fivebar'),
    # --- 모델에 없는 추가 구매
    dict(model=None, sub='1', item='열압입 인서트 M3 x60 + M5 x7', code='시판 황동 열압입 인서트 M3 (외경 4, 길이 5) + M5', maker='시판 (미스미는 압입식만: 일본 드라이브잇 HL형)', qty=1, price=5000,
         spec='프린트 부품 체결, 우레탄 스토퍼 M5. 너트 매립으로 바꾸면 0원', robots='both'),
    dict(model=None, sub='5', item='풀업 저항 1 kΩ + 수축튜브', code='시판', maker='시판', qty=1, price=500,
         spec='서보 신호', robots='both'),
]


def for_robot(robot):
    return [p for p in PURCHASE if p['robots'] in ('both', robot)]


def match(label, robot):
    """모델 품목 이름 -> 구매 정보 (없으면 None)"""
    for p in for_robot(robot):
        if p['model'] and p['model'] in label:
            return p
    return None
