"""Kobra 2 Max 2대에서 분해해서 쓸 것 (V5). make_bom_v5.py(엑셀 시트) 와 sim/build_sim.py(시뮬 표) 가 같이 씀.
area  = Kobra 의 어느 부위에서 빼는지 (분해 순서대로)
have  = Kobra 2대 합계 보유 수 (확인됨 / 추정 표시는 note 에)
serial, fivebar = 로봇마다 필요한 수
use   = 로봇에서 쓰는 곳,  note = 분해 요령 / 주의"""

AREAS = ['1 전장 박스 (본체 아래)', '2 Z축 (좌우 세로 기둥)', '3 갠트리 (X빔 양끝 Z 캐리지)', '4 X축 · 프린트헤드',
         '5 센서', '6 베드', '7 배선 · 나사']

KOBRA = [
    # --- 1 전장 박스
    dict(area=0, part='메인보드 Trigorilla Spe A', have=2, serial=1, fivebar=1, use='제어 (X->J1, Y->J2, Z->Z, E->손목)',
         note='커넥터 위치 사진 찍어 두고 뺄 것. 구멍 간격 실측 118.27/117.73 x 75.15. 남는 1장은 예비'),
    dict(area=0, part='PSU 24V 500W (Chengliang P500W24V)', have=2, serial=1, fivebar=1, use='24V 주전원, 인클로저 뒤에 세워서',
         note='AC 선 분리 전에 반드시 코드 뽑고 5분 대기 (콘덴서 방전)'),
    dict(area=0, part='보드 냉각팬 80x80 24V', have=2, serial=1, fivebar=1, use='인클로저 보드 냉각', note=''),
    dict(area=0, part='AC 인렛 + 스위치 + 퓨즈 모듈 (링 단자 선 포함)', have=2, serial=1, fivebar=1, use='뒤판 전원 입력',
         note='L/N/PE 링 단자 선째로 떼기. PE 선은 바닥판 접지에 다시 씀'),
    dict(area=0, part='바닥 발 (본체 바닥 모서리 4개, 원래 나사 포함)', have=8, serial=4, fivebar=4, use='바닥판(베드 알루판) 모서리 미끄럼 방지 발',
         note='V5.4: TPU 프린터가 없어 TPU 발 대신. 모델은 Ø30 x 12, M4 가정 -> 실물 치수 확인. 고무가 굳었으면 바닥에 고무판 조각 덧댐'),
    dict(area=0, part='AC 전원 코드', have=2, serial=1, fivebar=1, use='AC 인렛', note=''),
    # --- 2 Z축
    dict(area=1, part='Z 모터 (35 mm급 스테퍼)', have=4, serial=3, fivebar=3, use='직렬 J1·J2·Z / 5절 관절 A·B·Z',
         note='커플러 그대로 붙여서 빼면 편함. 남는 1개 예비'),
    dict(area=1, part='T8x8 리드스크루 (약 600 mm)', have=4, serial=1, fivebar=1, use='Z 승강',
         note='아래 Ø5 저널 쪽을 살려 자름 (직렬 228 / 5절 256 mm). 휜 것 말고 곧은 것 고르기'),
    dict(area=1, part='강성 커플러 5-5', have=4, serial=1, fivebar=1, use='Z 모터 - 리드스크루', note=''),
    dict(area=1, part='T8 안티백래시 너트 (+ M3 나사 2)', have=4, serial=1, fivebar=1, use='Z 캐리지', note='갠트리 양끝 Z 캐리지에 붙어 있음'),
    dict(area=1, part='세로 기둥 알루 프로파일 2040 V슬롯', have=4, serial=1, fivebar=1, use='Z 기둥',
         note='직렬 298 / 5절 325 mm로 절단, 끝면 직각. 휠 닿는 면 흠집 없는 것'),
    dict(area=1, part='프로파일 T너트 M5', have=8, serial=4, fivebar=4, use='기둥 - 컬럼 발 고정', note='보유 수 추정 (프레임 조립부에서)'),
    # --- 3 갠트리
    dict(area=2, part='POM V휠 Ø24 (625ZZ 2개 들어 있음) + 볼트', have=12, serial=4, fivebar=4, use='Z 캐리지 휠',
         note='1대에 6개 (편심 2). 휠 상태 좋은 것 4개'),
    dict(area=2, part='편심너트 + 휠 스페이서', have=4, serial=4, fivebar=4, use='Z 캐리지 휠 예압', note='편심너트 2개는 꼭 필요'),
    dict(area=2, part='625ZZ (여분 V휠 3개에서 빼냄)', have=16, serial=0, fivebar=6, use='5절 팔꿈치 4 + 끝단 2',
         note='휠 옆에서 육각렌치로 밀어 빼기. 휠은 버려도 됨'),
    dict(area=2, part='M5 나일론 너트', have=12, serial=0, fivebar=2, use='5절 팔꿈치 핀 볼트 (볼트는 CB5 구매)', note='V휠 볼트에서'),
    # --- 4 X축 · 헤드
    dict(area=3, part='X 모터', have=1, serial=1, fivebar=1, use='손목 직결', note='사용자 확인: 1개뿐. 케이블째로'),
    dict(area=3, part='프린트헤드 어댑터 보드 PrintHead_V1.0.1', have=2, serial=1, fivebar=1, use='캐리지 판 아래, E-CON 리본 -> 끝단 케이블',
         note='헤드 커버 열고 커넥터만 뽑기'),
    dict(area=3, part='E-CON 리본 케이블 (보드 - 헤드)', have=2, serial=1, fivebar=1, use='보드 -> 캐리지 어댑터 보드', note='양끝 커넥터 다치지 않게'),
    dict(area=3, part='헤드 하네스 선 (팬·히터 선)', have=2, serial=1, fivebar=1, use='서보 3선 (24V->강압 6.8V, 신호)', note='선만 필요, 히터 카트리지는 버림'),
    # --- 5 센서
    dict(area=4, part='리밋 스위치 모듈 (X·Y, 원래 나사 포함)', have=4, serial=4, fivebar=4, use='직렬 J1·J2·손목·Z / 5절 A·B·손목·Z 원점',
         note='사용자 확인: 여유 충분 (보유 4는 Kobra 2대 기준 최소값). 레버 휘지 않게. 케이블째로'),
    dict(area=4, part='필라멘트 센서 케이블', have=2, serial=1, fivebar=1, use='Z 원점 스위치 선 연장 / FILAMENT 커넥터', note='센서 본체는 안 씀 (Z 원점은 리밋 스위치로 변경)'),
    # --- 6 베드
    dict(area=5, part='베드 알루판 3t 430x430', have=2, serial=1, fivebar=1, use='바닥판 (넘어짐 방지)',
         note='히터 시트·자석 시트는 떼어 냄. 베이스판 M5 x6만 추가 드릴'),
    # --- 7 배선·나사
    dict(area=6, part='모터 케이블 (XH)', have=8, serial=4, fivebar=4, use='모터 4개', note='모터에 붙은 채로'),
    dict(area=6, part='리밋 케이블', have=4, serial=4, fivebar=4, use='원점 스위치 4개', note=''),
    dict(area=6, part='PSU/베드 전원선 AWG18', have=2, serial=1, fivebar=1, use='PSU -> 비상정지 -> 보드', note='베드 히터 선 길이가 넉넉함'),
    dict(area=6, part='케이블타이 / 스파이럴 튜브', have=1, serial=1, fivebar=1, use='배선 정리', note='남는 것 전부'),
]

SKIP = ('Y 모터 (사용 안 함), 핫엔드·익스트루더 (팬 선만 씀), 화면, 베드 히터, 프레임 가로 프로파일, '
        'X·Y 벨트·풀리, 베드 자석 시트. 위 목록 외에는 분해할 필요 없음')


# V5.4 (사용자 2026-12-09 "볼트들이 정말 코브라에서 분해해서 사용이 가능한지 한번 더 확인"):
# 공개 자료로 확인되는 것은 지름까지 (공식 설명서의 렌치 크기 + Kobra2MaxInsights 분해 사진). 길이별 수량은 어디에도 없음.
SCREW_SRC = {
    'M2.5': ('리밋 스위치 원래 셀프탭 (스위치마다 2개)', '확인: 스위치 모듈 사진에 나사 2개'),
    'M3': ('모터 고정 (Z 4개 x4, X·Y·E 모터), 헤드 고정 (설명서: 2.5 mm 렌치), 보드·팬·어댑터 보드·T8 너트(2개씩)', '지름 확인, 길이별 수량 미확인'),
    'M4': ('운송 고정판 4개·필라멘트 홀더 (설명서: 3 mm 렌치), 대각 지지대 (렌치 + 스패너 = 너트), PSU 고정', '지름 확인, 길이 미확인'),
    'M5': ('갠트리-베이스 고정 (설명서: 4 mm 렌치), V휠 볼트 + 나일론 너트 (분해 사진), 프레임 T너트', '지름 확인, 길이 미확인'),
}


def _src(k):
    import re
    d = re.search(r'M([\d.]+)', k)[1]
    return SCREW_SRC.get('M' + d, ('', ''))


def _screws():
    """out/<robot>/bom.csv 의 '체결 ... (Kobra 분해)' 줄을 호칭별로 모음 (V5.2: 나사를 모델에 다 넣었으므로 수량은 모델 기준)"""
    import csv, os, re
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out')
    cnt, use = {}, {}
    for robot in ('serial', 'fivebar'):
        f = os.path.join(root, robot, 'bom.csv')
        if not os.path.exists(f):
            continue
        for r in csv.DictReader(open(f, encoding='utf-8-sig')):
            m = re.match(r'체결 (셀프탭 )?(너트 M[\d.]+( 나일론)?|M[\d.]+x\d+)( \+ 너트)? \(Kobra 분해\) - (.*)', r['품목'])
            if r['출처'] != 'Kobra' or not m:
                continue
            k = (m[1] or '') + m[2]
            cnt.setdefault(k, {'serial': 0, 'fivebar': 0})[robot] += int(r['모델 개수'])
            use.setdefault(k, set()).add(m[5].split(' (')[0])
    key = lambda k: (('너트' in k), float(re.search(r'M([\d.]+)', k)[1]), int(re.search(r'x(\d+)', k)[1]) if 'x' in k else 0)
    out = []
    for k in sorted(cnt, key=key):
        u = sorted(use[k]); txt = ', '.join(u[:4]) + (f' 외 {len(u) - 4}곳' if len(u) > 4 else '')
        out.append(dict(area=6, part=('나사 ' if '너트' not in k else '') + k, have=None, serial=cnt[k]['serial'], fivebar=cnt[k]['fivebar'],
                        use=txt, note=f'Kobra 출처: {_src(k)[0]} [{_src(k)[1]}]. 같은 길이가 없으면 한 단계 긴 것을 머리 자리 깊이로 맞추거나 미스미 CB 로 보충'))
    return out


def all_rows():
    return KOBRA + _screws()


def for_robot(robot):
    return [dict(k, area=AREAS[k['area']], need=k[robot], have=k['have'] if k['have'] is not None else '분해분') for k in all_rows() if k[robot] > 0]
