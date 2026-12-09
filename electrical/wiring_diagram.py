import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
plt.rcParams['font.family']=['NanumGothic','Malgun Gothic']
plt.rcParams['svg.fonttype']='none'
fig,ax=plt.subplots(figsize=(17,10.5)); ax.set_xlim(0,170); ax.set_ylim(0,105); ax.axis('off')
C=dict(stock='#fdebd3',stockE='#e8892b',kobra='#dbe8fb',kobraE='#3b7dd8',buy='#fde2e2',buyE='#d64545',board='#eef0f3',boardE='#475467',opt='#f4f4f5')
def bx(x,y,w,h,title,lines=(),kind='kobra',fs=10.5,ls='-'):
    fc={'stock':C['stock'],'kobra':C['kobra'],'buy':C['buy'],'board':C['board'],'opt':C['opt']}[kind]
    ec={'stock':C['stockE'],'kobra':C['kobraE'],'buy':C['buyE'],'board':C['boardE'],'opt':'#98a2b3'}[kind]
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.4,rounding_size=1.2',fc=fc,ec=ec,lw=1.6,ls=ls))
    ax.text(x+1.2,y+h-1.6,title,fontsize=fs,fontweight='bold',va='top')
    for i,l in enumerate(lines): ax.text(x+1.2,y+h-5-i*2.9,l,fontsize=8.8,va='top',color='#344054')
def ln(pts,color='#344054',lw=2,label=None,lpos=None,ls='-'):
    xs,ys=zip(*pts); ax.plot(xs,ys,color=color,lw=lw,ls=ls,solid_capstyle='round')
    if label: ax.text(*lpos,label,fontsize=8.3,color=color,ha='center',va='bottom',bbox=dict(fc='white',ec='none',pad=0.5))
RED='#c01048'; BLU='#2f6fdb'; GRN='#12805c'; GRY='#667085'; ORG='#b54708'

ax.text(1,103,'SCARA V4 단독형 배선도 (최종) · 5절 링크 / 직렬 공통 · 보드 1장 = 4축 + 서보 그리퍼',fontsize=15,fontweight='bold',va='top')
ax.text(1,98.8,'파랑 = Kobra 2 Max · 주황 = 회사재고 · 빨강 = 추가 구매 · 회색 = 예비/벤치 · 직렬: X=J1 어깨, Y=J2 팔꿈치 · 핀 순서 실물 확인',fontsize=9.5,color=GRY,va='top')

# power chain
bx(1,87,13,6.5,'AC 220V',['Kobra 전원 코드'],kind='kobra',fs=10)
bx(19,87,21,6.5,'Kobra AC 인렛',['스위치 + 퓨즈, 프린트 홀더'],kind='kobra',fs=10)
ln([(14.4,90),(18.6,90)],'#7a2e0e',3)
ln([(28.5,86.6),(28.5,84.5),(11,84.5),(11,81.8)],'#7a2e0e',3)
ax.text(30,84.9,'AC L/N/PE',fontsize=8,color='#7a2e0e',ha='left')
bx(1,70,20,11,'Kobra PSU 24V 500W',['213.9 × 113 × 50 mm','인클로저 뒤, 단자 커버'],kind='kobra',fs=10)
bx(42,70,17,8,'비상정지 + 릴레이',['A165E-S-03U (재고) NC x2 직렬','-> G2R-1-E DC24 코일, NO 16A로 24V 차단'],kind='stock')
ln([(21.4,74),(41.6,74)],RED,3)
ax.text(31.5,74.6,'AWG18 · 뒷벽 TPU 부싱',fontsize=8,color=RED,ha='center')
ln([(59.4,74),(64,74),(64,63)],RED,3); ln([(64,63),(68,63)],RED,3)
ax.text(64.8,66,'24V 버스',fontsize=9,color=RED,rotation=90)
bx(1,56,20,12,'(나중) AMR 탑재 시',['DDR-240B-24 (회사재고)','배터리 7S → 24V, PSU 대신'],kind='opt',ls=(0,(4,3)))
bx(1,38,20,12,'PC',['파이썬 GUI, IK, 궤적','보드와 Wi-Fi 통신','(보드 USB는 PC 연결 불가)'],kind='opt')
ln([(21,46),(66,46)],GRY,1.5,ls=(0,(4,3))); ax.text(43,46.6,'Wi-Fi (보드 A)',fontsize=8.5,color=GRY,ha='center')

# board A
bx(68,30,34,50,'보드 A: Trigorilla Spe A',['TMC2209 x4 (UART 공유 PE4/PE5)','sense 0.075 Ω','핫베드/서미스터 미연결'],kind='board',fs=11.5)
conns=[('X-CON 14p 리본',71,BLU),('Y-CON 7p XH',62.5,BLU),('ZL 4p XH  (ZR 비움)',54,BLU),('E-CON 24p 리본',45.5,BLU),('MB-FAN 2p',37,GRY),('CALIBRATION 2p (예비)',32.5,GRY)]
for name,y,c in conns:
    ax.text(100.5,y,name,fontsize=9,ha='right',va='center',color=c,fontweight='bold')
ax.text(70,63,'◀ POWER 24V',fontsize=9,color=RED,va='center')

# right side devices
X0=112
bx(X0,82,56,16,'J1 왼쪽 XY 모터  ← X 채널 (addr 0)',['Kobra Z모터 #1, 직결 · run 0.5 A 시작','+ J1 원점: Kobra X 리밋 스위치 (X LIMIT, PE8)','+ J3 Z 원점: Kobra 필라멘트 센서 #1 (FILAMENT, 핀 TBD)','  → 컬럼 상단, 캐리지가 올라가 누름'])
ln([(102,71),(106,71),(106,90),(X0,90)],BLU,2.5,'약 0.55~0.67 m',(106,78))
bx(X0,64,56,14,'J2 오른쪽 XY 모터  ← Y 채널 (addr 3)',['Kobra Z모터 #2, 직결 · run 0.5 A 시작','+ J2 원점: Kobra Y 리밋 스위치 (LIMIT, PE13)','  DIR 방향은 시험으로 확정'])
ln([(102,62.5),(108,62.5),(108,71),(X0,71)],BLU,2.5)
bx(X0,50,56,11,'J3 Z 승강 모터  ← Z 채널 (addr 1)',['Kobra Z모터 #3 + T8 리드스크루 · run 0.6 A','컬럼 상판 위, 약 0.64 m'])
ln([(102,54),(X0,54)],BLU,2.5)
bx(X0,26,56,21,'프린트헤드 어댑터 보드 (Kobra, 캐리지 아래)',['E-CON 리본은 캐리지까지 (Z만), 끝단은 10심 유연 케이블','• J4 손목 모터: Kobra X모터 ← E 채널 (addr 2)','   run 0.4 A 시작, ±180° 제한','• J4 원점: 스위치 → LEVEL 입력 (풀업/전압 확인)','• 히터 출력 = 서보 전원, 파트팬 출력 = 서보 신호'])
ln([(102,45.5),(X0,45.5)],BLU,2.5)
ln([(102,37),(106,37),(106,19),(X0,19)],GRY,1.5)
bx(X0,15,24,8,'보드 팬 (Kobra)',['MB-FAN, PG10'],fs=9.5)

# board B (pending)
bx(68,3,34,22,'보드 B: Trigorilla Spe A #2',['예비 (서보 그리퍼 채택으로 불필요)','원본 KobraOS 그대로 보관'],kind='opt',ls=(0,(4,3)))
bx(X0,2,56,11,'그리퍼: 35kg 디지털 서보 (회사재고)',['전원: 히터선 24V → 강압 6.8V 5A (캐리지) → 10심 2+2','신호: 파트팬 PG13 + 1k 풀업 → 반전 PWM (TBD)'],kind='stock')
ln([(140,26),(140,13)],ORG,2.5,'어댑터 보드에서',(147,18.5))

ax.text(1,30,'주의',fontsize=10,fontweight='bold',color=ORG,va='top')
for i,t in enumerate(['• 순정 전류(X 1.4 / Y 1.8 / Z 1.8 A)를 그대로 쓰지 말 것',
                      '• 모터 6핀 커넥터는 코일 쌍(약 4 Ω)을 측정해 A1-A2 / B1-B2로',
                      '• 핫베드 MOSFET 보드는 빼고 24V → 보드 직결',
                      '• PSU 24V 출력엔 퓨즈가 없음 → PSU-릴레이-보드 배선은 AWG18로 짧게 (A165E 접점에 주전류 금지)',
                      '• 비상정지 시 Z가 내려올 수 있음 → 하단 금형스프링 완충',
                      '• 보드 루팅/쓰기 전 원본 이미지 백업']):
    ax.text(1,26.5-i*3.3,t,fontsize=9,va='top',color='#344054')
plt.savefig('./wiring_diagram.png',dpi=110,bbox_inches='tight')
plt.savefig('./wiring_diagram.svg',bbox_inches='tight')
