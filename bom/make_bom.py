import csv, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

F = 'Arial'
def rd(p):
    with open(p, encoding='utf-8-sig') as f: return list(csv.DictReader(f))

def sub(item):
    s = item
    if re.search(r'어댑터 보드|강압 모듈', s): return '2 캐리지/관절'
    if re.search(r'서보|그리퍼|집게|랙|피니언|손목|끝단|626ZZ 베어링 \(끝단|힌지핀.*끝단', s): return '4 손목/그리퍼'
    if re.search(r'링크|팔꿈치|J2 범퍼|힌지핀|와셔|J2 ', s): return '3 링크'
    if re.search(r'캐리지|6001|슬리브|스페이서 Ø|멈춤링|관절 모터|원점 스위치|부시|우레탄 스토퍼 C-USLH10 \(관절|J1 하드|어댑터 보드|강압', s): return '2 캐리지/관절'
    if re.search(r'보드|팬|DIN|스탠드오프|비상정지|퓨즈|글랜드|인클로저|DDR', s): return '5 전장'
    return '1 베이스/컬럼'

def src_method(src, item):
    if src == 'Kobra': return 'Kobra 분해', '분해 재사용'
    if src == '회사재고': return '회사재고', '재고 사용' + (' (절단 가공)' if '절단' in item else '')
    if re.search(r'알루|가공\)|\(가공', item) and not re.search(r'3D프린트\)$', item):
        if '부시 보스' in item: return '알루 가공 외주', '알루 가공 (3D프린트 가능)'
        if '보드 마운트판' in item: return '3D프린트', 'PETG 3D프린트 (알루 3t 가능)'
        if '컬럼 상판' in item: return '알루 가공 외주', '알루 12t 가공'
        if 'Z 모터 브래킷' in item: return '3D프린트', 'PETG 3D프린트'
        return '알루 가공 외주', 'CNC 가공 (A6061)'
    if src == '구매': return '시판 구매', '구매'
    if 'TPU' in item or '패드' in item: return '3D프린트', 'TPU 3D프린트'
    return '3D프린트', 'PETG 3D프린트'

PRICE = [(r'Ø20 리니어 샤프트',25000),(r'베이스판',130000),(r'캐리지 판',200000),(r'근위 링크',70000),
 (r'원위 링크',45000),(r'링크1 ',135000),(r'링크2 ',80000),(r'출력 슬리브',15000),(r'(내륜|외륜) 스페이서',5000),
 (r'컬럼 상판',50000),(r'부시 보스',30000),(r'626ZZ',1500),(r'멈춤링',300),(r'DIN 레일',3000),(r'스탠드오프',2000),
 (r'강압 모듈',8000),(r'비상정지',8000),(r'퓨즈홀더',3000),(r'글랜드',3000)]
def price(src, item):
    if src in ('Kobra 분해','회사재고','3D프린트'): return 0
    for k,v in PRICE:
        if re.search(k, item): return v
    return 0

EXTRA_COMMON = [
 ('1 베이스/컬럼','AMR 고정 볼트 M8x20 접시머리 (베이스판 카운터싱크)','4개, 뒤쪽 2개는 인클로저 아래 → 베이스판 먼저 고정 후 인클로저 장착','시판 구매',4,500,'구매','AMR 상판 피치 124'),
 ('1 베이스/컬럼','샤프트 끝 고정 볼트 M6 (샤프트 끝 탭)','M6x16','시판 구매',4,200,'구매',''),
 ('1 베이스/컬럼','체결 나사 세트 (M3/M4/M5 볼트, 너트, 무두볼트)','모터 M3x8 x16, 플랜지 M3x10 x8, 리브·부시 M4, T8 너트 M3 등','시판 구매',1,15000,'구매','1식'),
 ('1 베이스/컬럼','열압입 인서트 M3 (3D프린트 부품용)','M3 x 5.7, 50개입','시판 구매',1,5000,'구매',''),
 ('5 전장','E-CON 리본 케이블 (Kobra 헤드 케이블)','보드 E-CON -> 캐리지 어댑터 보드, Z방향만 움직임','Kobra 분해',1,0,'분해 재사용','길이 부족 시 같은 핀 수 FFC 연장'),
 ('5 전장','모터 케이블 (Kobra 모터 케이블)','4핀 XH, 필요 시 연장','Kobra 분해',4,0,'분해 재사용',''),
 ('5 전장','끝단 10심 케이블 AWG24 (유연, 쉴드 없음)','손목모터 4 + 스위치 1 + 서보 신호 1 + 6.8V 2 + GND 2','시판 구매',1,10000,'구매','1.2 m (V3 링크 연장)'),
 ('5 전장','전원선 AWG18 2심','배터리 -> 퓨즈 -> DDR-240 -> 비상정지 -> 보드','시판 구매',1,4000,'구매','2 m'),
 ('5 전장','풀업 저항 1 kΩ + 수축튜브','서보 신호 (PG13 팬 출력)','시판 구매',1,500,'구매',''),
 ('5 전장','페룰 단자 / XH·JST 커넥터 키트','','시판 구매',1,5000,'구매',''),
 ('5 전장','스파이럴 튜브 + 케이블 클립','','시판 구매',1,3000,'구매',''),
 ('1 베이스/컬럼','PETG 필라멘트','약 0.6 kg 사용','시판 구매',1,15000,'구매','3D프린트 부품 재료비'),
 ('4 손목/그리퍼','TPU 필라멘트','패드, 범퍼용 소량','시판 구매',1,3000,'구매',''),
]
EXTRA_FIVE = [('3 링크','E형 멈춤링 E5 (Ø6 힌지핀 아래)','','시판 구매',3,300,'구매','')]

def rows_for(path, extra):
    out = []
    for r in rd(path):
        item = r['품목'].replace('8심','10심')
        if '보드 커넥터/부품' in item: continue
        s, m = src_method(r['출처'], item)
        out.append((sub(item), item, r['비고'], s, int(r['모델 개수']), price(s,item), m, ''))
    out += extra
    out.sort(key=lambda x: (x[0], ['회사재고','Kobra 분해','알루 가공 외주','시판 구매','3D프린트'].index(x[3]), x[1]))
    return out

thin = Side(style='thin', color='BFBFBF'); B = Border(left=thin,right=thin,top=thin,bottom=thin)
HF = PatternFill('solid', fgColor='1F3864'); YF = PatternFill('solid', fgColor='FFF2CC')
SRCFILL = {'회사재고':'E2EFDA','Kobra 분해':'DDEBF7','알루 가공 외주':'FCE4D6','시판 구매':'FFFFFF','3D프린트':'EDE7F6'}
HDR = ['No','서브어셈블리','품목','사양 / 비고','출처','수량','단가 (원, 추정)','금액 (원)','가공 / 제작 방법','메모']
W = [5,16,58,46,14,7,15,14,26,30]

wb = Workbook()
def bom_sheet(title, rows, head):
    ws = wb.create_sheet(title)
    ws['A1'] = head; ws['A1'].font = Font(name=F, bold=True, size=14)
    ws['A2'] = '파란 글씨 = 입력값 (수량·단가). 노란 칸 = 견적 받아 고칠 단가. 금액은 수식 (수량 x 단가). 단가는 모두 추정치이며 견적 필요.'
    ws['A2'].font = Font(name=F, size=9, italic=True, color='595959')
    for i,h in enumerate(HDR,1):
        c = ws.cell(4,i,h); c.font = Font(name=F,bold=True,color='FFFFFF'); c.fill = HF
        c.alignment = Alignment(horizontal='center',vertical='center',wrap_text=True); c.border = B
        ws.column_dimensions[get_column_letter(i)].width = W[i-1]
    r0 = 5
    for n,(sa,item,spec,src,q,p,meth,memo) in enumerate(rows):
        r = r0+n
        vals = [n+1, sa, item, spec, src, q, p, f'=F{r}*G{r}', meth, memo]
        for i,v in enumerate(vals,1):
            c = ws.cell(r,i,v); c.font = Font(name=F, size=10, color=('0000FF' if i in (6,7) else '000000'))
            c.border = B; c.alignment = Alignment(vertical='center', wrap_text=i in (3,4,10))
            c.fill = PatternFill('solid', fgColor=SRCFILL[src])
        if p > 0: ws.cell(r,7).fill = YF
        ws.cell(r,7).number_format = '#,##0;-#,##0;"-"'; ws.cell(r,8).number_format = '#,##0;-#,##0;"-"'
    last = r0+len(rows)-1
    t = last+2
    ws.cell(t,3,'합계 (추정 구매·외주 비용)').font = Font(name=F,bold=True)
    ws.cell(t,6,f'=SUM(F{r0}:F{last})').font = Font(name=F,bold=True)
    c = ws.cell(t,8,f'=SUM(H{r0}:H{last})'); c.font = Font(name=F,bold=True); c.number_format = '#,##0'
    ws.freeze_panes = 'C5'; ws.auto_filter.ref = f'A4:J{last}'
    return ws, r0, last

ws0 = wb.active; ws0.title = '요약'
r5 = rows_for(os.path.join(ROOT, 'out', 'fivebar', 'bom.csv'), EXTRA_COMMON+EXTRA_FIVE)
rs = rows_for(os.path.join(ROOT, 'out', 'serial', 'bom.csv'), EXTRA_COMMON)
_, a0, a1 = bom_sheet('5절 BOM', r5, '5절 링크 SCARA V3 부품표 (BOM)')
_, b0, b1 = bom_sheet('직렬 BOM', rs, '직렬 SCARA V3 부품표 (BOM)')

ws0['A1'] = 'Kobra 재활용 SCARA V3 BOM 요약 (작업영역 확장)'; ws0['A1'].font = Font(name=F,bold=True,size=14)
ws0['A2'] = '작성 2026-12-06. 출처별 품목 수와 추정 비용. 단가는 추정치이므로 외주 가공·구매 전 견적으로 고쳐 주세요 (각 BOM 시트의 노란 칸).'
ws0['A2'].font = Font(name=F,size=9,italic=True,color='595959')
hd = ['출처','5절 품목 수','5절 수량','5절 추정 금액 (원)','직렬 품목 수','직렬 수량','직렬 추정 금액 (원)']
for i,h in enumerate(hd,1):
    c = ws0.cell(4,i,h); c.font = Font(name=F,bold=True,color='FFFFFF'); c.fill = HF; c.border = B
    c.alignment = Alignment(horizontal='center',wrap_text=True)
srcs = ['회사재고','Kobra 분해','알루 가공 외주','시판 구매','3D프린트']
for k,s in enumerate(srcs):
    r = 5+k
    ws0.cell(r,1,s)
    ws0.cell(r,2,f"=COUNTIF('5절 BOM'!$E${a0}:$E${a1},$A{r})")
    ws0.cell(r,3,f"=SUMIFS('5절 BOM'!$F${a0}:$F${a1},'5절 BOM'!$E${a0}:$E${a1},$A{r})")
    ws0.cell(r,4,f"=SUMIFS('5절 BOM'!$H${a0}:$H${a1},'5절 BOM'!$E${a0}:$E${a1},$A{r})")
    ws0.cell(r,5,f"=COUNTIF('직렬 BOM'!$E${b0}:$E${b1},$A{r})")
    ws0.cell(r,6,f"=SUMIFS('직렬 BOM'!$F${b0}:$F${b1},'직렬 BOM'!$E${b0}:$E${b1},$A{r})")
    ws0.cell(r,7,f"=SUMIFS('직렬 BOM'!$H${b0}:$H${b1},'직렬 BOM'!$E${b0}:$E${b1},$A{r})")
    for i in range(1,8):
        c = ws0.cell(r,i); c.font = Font(name=F,color=('008000' if i>1 else '000000')); c.border = B
        c.fill = PatternFill('solid', fgColor=SRCFILL[s])
        if i in (4,7): c.number_format = '#,##0;-#,##0;"-"'
r = 10
ws0.cell(r,1,'합계').font = Font(name=F,bold=True)
for i in range(2,8):
    c = ws0.cell(r,i,f'=SUM({get_column_letter(i)}5:{get_column_letter(i)}9)'); c.font = Font(name=F,bold=True); c.border = B
    if i in (4,7): c.number_format = '#,##0'
notes = ['메모',
 '- 회사재고와 Kobra 분해 부품은 비용 0으로 계산했습니다.',
 '- 3D프린트 부품은 개별 비용 0이고, 재료비는 PETG/TPU 필라멘트 줄에 묶었습니다.',
 '- 가장 큰 비용은 알루 가공 외주(캐리지 판+보스, 링크)입니다. 링크는 PETG로 바꾸면 끝단 처짐이 4~5 mm라 알루 가공을 권장합니다.',
 '- 6001 베어링은 회사재고 BGHK6001DD-30 홀더에서 분해해 씁니다. 분해가 어려우면 6001ZZ 4개 구매 (약 2,500원/개).',
 '- 공개 저장소 버전: 회사 재고 보유 수량 시트는 뺐습니다.']
for k,t in enumerate(notes):
    c = ws0.cell(12+k,1,t); c.font = Font(name=F,bold=(k==0),size=10)
for i,w in enumerate([16,12,10,18,12,10,18],1): ws0.column_dimensions[get_column_letter(i)].width = w

# (공개 저장소 버전: 회사 재고 보유 수량 시트는 뺐습니다)
wb.save(os.path.join(ROOT, 'bom', 'SCARA_V3_BOM.xlsx'))
print(len(r5), len(rs))
