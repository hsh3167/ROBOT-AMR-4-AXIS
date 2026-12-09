"""V5 보강판 직렬 / 5절 SCARA BOM 엑셀 (예산 확인). 실행: python bom/make_bom_v5.py (먼저 python cad/build_v5.py)"""
import csv, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import purchase_v5 as PV
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import FormulaRule
from openpyxl.utils import get_column_letter
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
F = 'Arial'
BUDGET = 80000   # V5.5: 사용자 2026-12-10 결정 (볼트 쉬멕스 구매, 약 7만 원대 허용). 처음 기준은 5만

def sub(s):
    if re.search(r'서보|그리퍼|집게|랙|피니언|손목', s): return '4 손목/그리퍼'
    if re.search(r'링크|J2|팔꿈치|근위|원위|힌지핀|625|626|끝단', s): return '3 링크/팔꿈치'
    if re.search(r'캐리지|6001|스페이서|와셔|로크너트|숄더볼트|J1|휠|T8 안티|어댑터 보드|강압|랜드|브리지|관절|XY 원점|클램프', s): return '2 캐리지/관절'
    if re.search(r'보드|팬|DIN|비상정지|퓨즈|부싱|인클로저|DDR|PSU|인렛', s): return '5 전장'
    return '1 베이스/Z 컬럼'

SRC = {'Kobra': 'Kobra 분해', '회사재고': '회사재고', '구매': '시판 구매', '제작': '3D프린트'}
EXTRA = [
 ('5 전장', 'E-CON 리본 케이블 (Kobra 헤드 케이블)', '보드 -> 캐리지 어댑터 보드', 'Kobra 분해', 1, 0, '분해 재사용', '', ''),
 ('5 전장', 'AC 전원 코드 (Kobra 순정)', 'AC 인렛용', 'Kobra 분해', 1, 0, '분해 재사용', '', ''),
 ('5 전장', '모터·스위치 케이블, 전원선 (Kobra)', '모터 XH 케이블, 리밋 케이블, PSU/베드 전원선 AWG18', 'Kobra 분해', 1, 0, '분해 재사용', '', ''),
 ('5 전장', '끝단 케이블 (Kobra 모터·리밋·팬 선 이어 씀)', '손목모터 4선 = Kobra X모터 케이블, 스위치 = 리밋 케이블, 서보 3선 = 헤드 하네스 팬/히터 선', 'Kobra 분해', 1, 0, '분해 재사용', '움직이는 구간이라 끊어지면 미스미 E-GR1000-TRVV 0.2mm2 x 10C (약 1만 원)로 교체', ''),
 ('5 전장', '케이블타이 / 스파이럴 튜브 (Kobra 분해분)', '', 'Kobra 분해', 1, 0, '분해 재사용', '', ''),
 ('1 베이스/Z 컬럼', '필라멘트 PETG 약 1.6 kg (TPU 부품 없음 - TPU 프린터 없음)', '모든 구조 부품', '3D프린트', 1, 0, '사용자 기준 무료', '프린트 비용 0으로 계산', ''),
]
ORDER = ['시판 구매', '회사재고', 'Kobra 분해', '3D프린트']


def load_rows(robot):
    rows = []
    with open(os.path.join(ROOT, 'out', robot, 'bom.csv'), encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            it = r['품목']
            if '외형 근사' in it or '랜드' in it: continue
            s = SRC[r['출처']]; pv = PV.match(it, robot) if s == '시판 구매' else None
            p = pv['price'] if pv else 0
            code = f"{pv['code']} ({pv['maker']})" if pv else ''
            memo = (pv['spec'] + (f" · 출하 {pv['ship']}" if pv.get('ship') else '')) if pv else ''
            meth = {'Kobra 분해': '분해 재사용', '회사재고': '재고 사용', '시판 구매': '구매', '3D프린트': 'TPU 3D프린트' if 'TPU' in it else 'PETG 3D프린트'}[s]
            rows.append((sub(it), it, r['비고'], s, int(r['모델 개수']), p, meth, memo, code))
    rows += EXTRA
    for q in PV.for_robot(robot):
        if q['model'] is None:
            rows.append((PV.SUB[q['sub']], q['item'], q['spec'], '시판 구매', q['qty'], q['price'], '구매', '', f"{q['code']} ({q['maker']})"))
    rows.sort(key=lambda x: (ORDER.index(x[3]), x[0], x[1]))
    return rows


thin = Side(style='thin', color='BFBFBF'); B = Border(left=thin, right=thin, top=thin, bottom=thin)
HF = PatternFill('solid', fgColor='1F3864'); YF = PatternFill('solid', fgColor='FFF2CC')
FILL = {'회사재고': 'E2EFDA', 'Kobra 분해': 'DDEBF7', '시판 구매': 'FFFFFF', '3D프린트': 'EDE7F6'}
NUM = '#,##0;-#,##0;"-"'
wb = Workbook()
ws0 = wb.active; ws0.title = '요약'
HDR = ['No', '서브어셈블리', '품목', '사양 / 비고', '출처', '수량', '단가 (원, 미스미=로그인 VAT 포함 / 시판=추정)', '금액 (원)', '제작 / 조달', '메모', '미스미 형번 / 구매처']
W = [5, 16, 56, 46, 12, 7, 14, 12, 18, 34, 40]
r0 = 5


def bom_sheet(title, head, rows):
    ws = wb.create_sheet(title)
    ws['A1'] = head; ws['A1'].font = Font(name=F, bold=True, size=14)
    ws['A2'] = '파란 글씨 = 입력값 (수량·단가), 노란 칸 = 구매 단가 (추정, 구매 전 확인). 금액 = 수량 x 단가 수식. 3D프린트는 사용자 기준 무료.'
    ws['A2'].font = Font(name=F, size=9, italic=True, color='595959')
    for i, h in enumerate(HDR, 1):
        c = ws.cell(4, i, h); c.font = Font(name=F, bold=True, color='FFFFFF'); c.fill = HF; c.border = B
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True); ws.column_dimensions[get_column_letter(i)].width = W[i - 1]
    for n, (sa, it, spec, s, q, p, meth, memo, code) in enumerate(rows):
        r = r0 + n
        for i, v in enumerate([n + 1, sa, it, spec, s, q, p, f'=F{r}*G{r}', meth, memo, code], 1):
            c = ws.cell(r, i, v); c.border = B; c.fill = PatternFill('solid', fgColor=FILL[s])
            c.font = Font(name=F, size=10, color='0000FF' if i in (6, 7) else '000000'); c.alignment = Alignment(vertical='center', wrap_text=i in (3, 4, 10, 11))
        if p > 0: ws.cell(r, 7).fill = YF
        ws.cell(r, 7).number_format = NUM; ws.cell(r, 8).number_format = NUM
    last = r0 + len(rows) - 1
    ws.cell(last + 2, 3, '합계 (현금 지출)').font = Font(name=F, bold=True)
    c = ws.cell(last + 2, 8, f'=SUM(H{r0}:H{last})'); c.font = Font(name=F, bold=True); c.number_format = '#,##0'
    ws.freeze_panes = 'C5'; ws.auto_filter.ref = f'A4:K{last}'
    return last


rows_s, rows_f = load_rows('serial'), load_rows('fivebar')
last_s = bom_sheet('직렬 V5 BOM', '직렬 SCARA V5 보강판 부품표 (구조 부품 전부 3D프린트, 예산 8만 원 이하 - 2026-12-10 볼트 구매로 5만에서 조정)', rows_s)
last_f = bom_sheet('5절 V5 BOM', '5절 링크 SCARA V5 보강판 부품표 (구조 부품 전부 3D프린트, 예산 8만 원 이하 - 2026-12-10 볼트 구매로 5만에서 조정)', rows_f)
rows = rows_s + rows_f

ws0['A1'] = 'Kobra 재활용 SCARA V5 보강판 BOM 요약 (직렬 / 5절 링크, 각각 한 대 기준)'; ws0['A1'].font = Font(name=F, bold=True, size=14)
ws0['A2'] = '현금 지출은 시판 구매품만입니다. 회사재고, Kobra 분해 부품, 3D프린트는 0원으로 계산했습니다.'; ws0['A2'].font = Font(name=F, size=9, italic=True, color='595959')
for i, h in enumerate(['출처', '직렬 품목 수', '직렬 금액 (원)', '5절 품목 수', '5절 금액 (원)'], 1):
    c = ws0.cell(4, i, h); c.font = Font(name=F, bold=True, color='FFFFFF'); c.fill = HF; c.border = B; c.alignment = Alignment(wrap_text=True, horizontal='center')
rng = lambda sh, last, col: f"'{sh}'!${col}${r0}:${col}${last}"
for k, s in enumerate(ORDER):
    r = 5 + k
    ws0.cell(r, 1, s)
    for j, (sh, last) in enumerate((('직렬 V5 BOM', last_s), ('5절 V5 BOM', last_f))):
        ws0.cell(r, 2 + 2 * j, f'=COUNTIF({rng(sh, last, "E")},$A{r})')
        ws0.cell(r, 3 + 2 * j, f'=SUMIFS({rng(sh, last, "H")},{rng(sh, last, "E")},$A{r})').number_format = NUM
    for i in range(1, 6):
        c = ws0.cell(r, i); c.border = B; c.fill = PatternFill('solid', fgColor=FILL[s]); c.font = Font(name=F, color='008000' if i > 1 else '000000')
ws0.cell(9, 1, '합계').font = Font(name=F, bold=True)
for i in (2, 3, 4, 5):
    c = ws0.cell(9, i, f'=SUM({get_column_letter(i)}5:{get_column_letter(i)}8)'); c.font = Font(name=F, bold=True); c.border = B
    if i in (3, 5): c.number_format = '#,##0'
ws0['A11'] = '예산 (원, 한 대)'; ws0['B11'] = BUDGET; ws0['B11'].font = Font(name=F, color='0000FF'); ws0['B11'].number_format = '#,##0'
ws0['A12'] = '남는 금액'; ws0['C12'] = '=$B$11-C9'; ws0['E12'] = '=$B$11-E9'
ws0['A13'] = '판정'; ws0['C13'] = '=IF(C9<=$B$11,"예산 안","예산 초과")'; ws0['E13'] = '=IF(E9<=$B$11,"예산 안","예산 초과")'
for col in ('C', 'E'):
    ws0[f'{col}12'].number_format = '#,##0;[Red]-#,##0'
    ws0.conditional_formatting.add(f'{col}13', FormulaRule(formula=[f'${col}$9<=$B$11'], fill=PatternFill('solid', fgColor='C6EFCE')))
    ws0.conditional_formatting.add(f'{col}13', FormulaRule(formula=[f'${col}$9>$B$11'], fill=PatternFill('solid', fgColor='FFC7CE')))
for a_ in ('A11', 'A12', 'A13', 'C12', 'C13', 'E12', 'E13'): ws0[a_].font = Font(name=F, bold=a_ in ('A13', 'C13', 'E13'))
notes = ['메모',
 '- 6001ZZ 4개는 구매 (미스미 B6001ZZ). 회사재고 BGHK 홀더에서는 베어링을 뺄 수 없음 (사용자 확인 2026-12-09).',
 '- V5.2: 모든 체결 나사·너트를 모델에 넣었고 BOM 의 "체결 ..." 줄이 용도별 수량입니다 (analysis/check_fasteners.py 로 구멍·머리 자리 검사). Kobra 분해 나사 호칭별 합계는 "Kobra 분해 목록" 시트.',
 '- 5절 팔꿈치·끝단 수동 관절 = Kobra 여분 V휠에서 뺀 625ZZ 6개 + 쉬멕스 M5 나이론너트 + 미스미 M5 볼트 CB5-40/60/80 (쉬멕스는 10~50개 포장이라 3개만 필요한 이 길이는 미스미가 쌈) (Kobra V휠 볼트는 짧음. 회사재고 힌지핀 Ø6은 626 구매가 필요해 쓰지 않음). 직렬과 5절을 둘 다 만들면 공통 전장품을 한 번만 사면 됩니다.',
 '- V5.5 (사용자 2026-12-10): Kobra 분해 나사는 길이를 확인할 수 없어 전부 쉬멕스(eshopshemeks.com) 니켈도금 렌치볼트(12.9)·철니켈 육각너트로 구매. 소포장(50~200개) 단가라 길이를 M3 6/10/20, M4 10, M5 20/30 으로 통일 (모델 구멍·보스 수정, 체결 검사 문제 0). 모델의 "체결" 줄은 0원, 금액은 "쉬멕스 ... 포장" 줄. 배송비 미기재 (장바구니에서 확인). 리밋 스위치 M2.5 나사만 Kobra 분해.',
 '- 끝단 케이블·케이블타이는 Kobra 2대 분해품으로 0원 처리. 끝단 케이블이 끊어지면 미스미 10심 로봇 케이블로 교체.',
 '- 구매품 형번은 미스미 (misumi-ec.com) 기준: CB = 육각 구멍붙이 볼트 강, HNT3 = 육각 너트, C-WSSA = 평와셔. "(확인)" 표시는 주문 전에 사양을 다시 볼 것. 열압입 인서트·강압 모듈·저항은 미스미에 맞는 값싼 품목이 없어 시판품.',
 '- V5.4: 미스미 품목 단가 = EGO-LITE 로그인 단가 (2026-12-09 조회, 1개, VAT 포함). 메모 칸에 출하일. 미스미가 훨씬 비싼 비상정지(EBB2201 32,462원)·황동 인서트(MBIS 개당 780원)는 시판품 추정 단가. 노란 칸을 바꾸면 합계·판정이 자동으로 바뀝니다.',
 '- 공개 저장소 버전: 회사 재고 보유 수량 시트는 뺐습니다.']
for k, t in enumerate(notes):
    ws0.cell(15 + k, 1, t).font = Font(name=F, bold=(k == 0), size=10)
for i, w in enumerate([18, 12, 14, 12, 14], 1): ws0.column_dimensions[get_column_letter(i)].width = w

# --- Kobra 분해 목록 시트
import kobra_disassembly_v5 as KD
wk = wb.create_sheet('Kobra 분해 목록')
wk['A1'] = 'Kobra 2 Max 2대에서 분해할 것 (부위 순서대로)'; wk['A1'].font = Font(name=F, bold=True, size=14)
wk['A2'] = '보유 = 2대 합계 (메모에 추정 표시). 직렬·5절 칸 = 한 대 만들 때 필요한 수. 0이면 그 로봇에는 필요 없음.'; wk['A2'].font = Font(name=F, size=9, italic=True, color='595959')
KH = ['No', 'Kobra 부위', '부품', '보유 (2대)', '직렬', '5절', '로봇에서 쓰는 곳', '분해 요령 / 주의']
KW = [5, 26, 40, 10, 7, 7, 36, 52]
for i, h in enumerate(KH, 1):
    c = wk.cell(4, i, h); c.font = Font(name=F, bold=True, color='FFFFFF'); c.fill = HF; c.border = B
    c.alignment = Alignment(horizontal='center', wrap_text=True); wk.column_dimensions[get_column_letter(i)].width = KW[i - 1]
for n, k in enumerate(KD.all_rows()):
    r = 5 + n
    for i, v in enumerate([n + 1, KD.AREAS[k['area']], k['part'], k['have'] if k['have'] is not None else '분해분', k['serial'], k['fivebar'], k['use'], k['note']], 1):
        c = wk.cell(r, i, v); c.border = B; c.font = Font(name=F, size=10)
        c.fill = PatternFill('solid', fgColor='DDEBF7' if k['area'] % 2 == 0 else 'FFFFFF'); c.alignment = Alignment(vertical='center', wrap_text=i in (2, 3, 7, 8))
r = 6 + len(KD.all_rows())
wk.cell(r, 2, '분해 안 해도 되는 것').font = Font(name=F, bold=True); wk.cell(r, 3, KD.SKIP).font = Font(name=F, size=10)
wk.merge_cells(start_row=r, start_column=3, end_row=r, end_column=8); wk.cell(r, 3).alignment = Alignment(wrap_text=True); wk.row_dimensions[r].height = 30
wk.freeze_panes = 'C5'

# (공개 저장소 버전: 회사 재고 보유 수량 시트는 뺐습니다)
out = os.path.join(ROOT, 'bom', 'SCARA_V5_BOM.xlsx'); wb.save(out); print(out, len(rows))
