from pathlib import Path
import zipfile,csv,io,json,math,struct,hashlib
import numpy as np
R=Path('.'); S=R/'sim'; W=R/'.camwork'; O=W/'v59'; report=json.loads((W/'camera_check.json').read_text())
oldprint=S/'SCARA_Fivebar_V58_Print.zip'; oldcad=S/'SCARA_Fivebar_V58_CAD.zip'; oldbuy=S/'SCARA_Fivebar_V58_Purchase_BOM.csv'; newbuy=S/'SCARA_Fivebar_V59_Purchase_BOM.csv'
files={'04_base_plate':'베이스판 270×328×10 · 카메라 M4 파일럿 Ø3.3 깊이8 네 곳 추가','34_camera_stand':'카메라 고정 지지대 PETG · M4 피벗','35_camera_ear_R':'Astra 후면 오른쪽 회전 귀 · M2 슬롯','36_camera_ear_L':'Astra 후면 왼쪽 회전 귀 · M2 슬롯'}
def readcsv(b):return list(csv.reader(io.StringIO(b.decode('utf-8-sig'))))
def writecsv(rows):
 f=io.StringIO();csv.writer(f).writerows(rows);return f.getvalue().encode('utf-8-sig')
def stlinfo(p):
 raw=p.read_bytes();n=struct.unpack_from('<I',raw,80)[0];assert len(raw)==84+50*n
 t=np.frombuffer(raw,dtype=np.dtype([('norm','<f4',3),('xyz','<f4',(3,3)),('att','<u2')]),offset=84)['xyz'].astype(float)
 v=t.reshape(-1,3); sz=v.max(0)-v.min(0); vol=abs(np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)/1000
 q=np.rint(v*10000).astype(np.int64);_,ids=np.unique(q,axis=0,return_inverse=True); f=ids.reshape(-1,3);e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]);e=np.sort(e,axis=1);_,cnt=np.unique(e,axis=0,return_counts=True); non=int(np.count_nonzero(cnt!=2));return sz,vol,non
info={k:stlinfo(O/(k+'.stl')) for k in files};print('mesh checks',info,flush=True)
# ensure no changed mesh is silently delivered with a gap. V58 machining and bracket slots all closed.
assert all(v[2]==0 for v in info.values()),info
old=readcsv(oldbuy.read_bytes());
for row in old[1:]:
 if row[2]=='00103-0410':row[3]='16개';row[8]+=' · 카메라 지지대 4개 추가 (기존 구매팩 사용)'
 if row[2]=='01411-0400':row[3]='8개';row[8]+=' · 카메라 피벗 2개 추가 (기존 구매팩 사용)'
newrows=[['M4×20 렌치볼트','M4×20','2개','기존 재고 우선','','','','카메라 피벗, 실물 볼트 길이 확인'],['M4 평와셔','M4 / 0.8t','2개','기존 재고 우선','','','','카메라 피벗, 0.8t 두께 확인'],['M2×5 렌치볼트','M2×5','2개','회사 재고 우선','','','','카메라 후면 3t 브래킷 + 나사 진입 nominal 2mm, 실물 탭 깊이 확인 후 선택'],['Astra Mini Pro USB 하네스','Orbbec 호환 DF13→USB 2.0','1개','회사 재고 우선','','','','정확한 커넥터 핀 배열 확인 후 사용, 재고 없을 때만 구매']]
for i,r in enumerate(newrows,31):old.append([str(i)]+r+['','','미견적 / 재고 확인'])
newbuy.write_bytes(writecsv(old))
intro='''# PETG 5절 SCARA V5.9 — Astra Mini Pro 카메라 추가 (2026-12-21)

**출력 안내:** V5.8에서 바뀐 기존 출력물은 **04 베이스판 하나만**이다. 출력 완료한 다른 V5.8 STL은 그대로 사용한다. 신규 34 카메라 지지대, 35 우측 귀, 36 좌측 귀를 각각 1개 추가한다. 총 34개 STL. 열압입 인서트 없음. 기존 V5.8 탭 44개 위치도는 계속 유효하다. 카메라 모듈 자체는 출력하지 않는다.

- 카메라: 회사 재고 Orbbec Astra Mini Pro MX6000 A V1.2. AMR 프로젝트 BOM 및 원본 제조사 `AstraMiniPro_3D_V0.1_20221012.stp.gz` 참고. [원본 STEP](https://github.com/hsh3167/amr_project/blob/main/cad/vendor/AstraMiniPro_3D_V0.1_20221012.stp.gz). 2D 깊이 19.92 vs 3D 24.264mm, 실제 체결면과 M2 유효 깊이를 실측해야 한다. 카메라를 M2x5로 체결할 때 3t 귀를 제외한 공칭 진입은 2mm이며, 길이가 맞지 않으면 조정한다. 공급 STEP에 나사산이 없는 점을 반영하여 브래킷만 모델링했다.
- 위치: 베이스 전방 중앙. 피벗 X0, Y27, Z46mm (베이스 윗면 기준). 35° 하향이 초기자세, 20~60° 범위에서 조절할 수 있다. 34번 PETG 지지대 + 35/36번 후면 좌/우 귀: 양쪽 M4로 피벗을 조이고 카메라 M2 홀을 80mm 피치로 맞춘다. M2 슬롯 3.2×2.4, 실제 홀 위치와 케이블/DF13 방향을 먼저 확인한다.
- 베이스 Ø3.3 깊이 8mm 막힌 파일럿 4개: 로봇 좌표 (X,Y)=(-56,10),(-56,44),(56,10),(56,44). **04번 STL 슬라이서 이동 전 좌표** (79,258),(79,292),(191,258),(191,292), 상면 Z10. M4×0.7 절삭 탭을 사용한다. M4×10 네 개로 4t 받침을 조이면 공칭 6mm 진입한다. 바닥판까지 뚫지 않는다. 깊이 제한 및 실물 측정 필요. 기존 M3 파일럿에 M4 탭을 내지 않는다.
- 피벗 M4×20 2개 + M4 평와셔 0.8t 2개 + M4 너트 2개. 바깥쪽에서 볼트/와셔를 끼우고 안쪽 너트를 잡아준다. 카메라 양 끝 나사와 너트 여유를 실측한다. 과체결 금지. 피벗에는 각도 스토퍼가 없으므로 20~60° 이외로 돌리지 않는다.
- 전장: RGB와 Depth는 PC에 연결하는 DF13/USB 하네스 필요. Depth 600mm 이상이므로 이 자리에서는 Depth를 보장하지 않음. 근거리 RGB 초점·작업 영역 커버리지·조명·좌표보정을 검증한다. 광학 중심을 근사한 웹 시야선은 왜곡/가림을 계산하지 않는다.
- 검산: 기존 V5.8 각 바디 bbox와 손목 전 회전 보수적 원형 외형, 20~60° 카메라 bbox로 계산. 권장 XY X±150/Y120~280 내에서 저점 그리퍼 전후 최소 보수 여유 6.29mm; 링크/캐리지 높이 여유 46.69mm. 케이블·공차·유연 변형·실물·권장 밖 경로는 미검증이다. 권장 밖 XY 이동/홈 복귀 전 Z축을 위쪽으로 올려 간섭을 확인한다. 모든 가동 전 무동력 점검. 카메라 탈착 여부와 안전 경계는 제어 SW에서 별도 관리한다.

### V5.8의 나머지 기존 조립 안내 (변경 없음)
'''
assembly=(S/'assembly58.md').read_text(); (S/'assembly59.md').write_text(intro+'\n'+assembly)
report['print_mesh_validation']={n:{'size_mm':v[0].tolist(),'volume_cm3':v[1],'nonmanifold_edges':v[2]} for n,v in info.items()}; (S/'camera59_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
with zipfile.ZipFile(oldprint) as z:
 oldfiles={n:z.read(n) for n in z.namelist()}
 pr=readcsv(oldfiles['PRINT_LIST.csv']);
 for row in pr[1:]:
  if row[0]=='04_base_plate.stl':
   sz,vol,non=info['04_base_plate'];row[1]=files['04_base_plate'];row[6]=f'{vol:.2f}';row[12]+=' · M4 파일럿 4곳 추가'
 for k in list(files)[1:]:
  sz,vol,non=info[k];pr.append([k+'.stl',files[k],'1',*(f'{x:.2f}' for x in sz),f'{vol:.2f}','지지대 발판 아래 / 귀는 넓은 측면 아래, 홀 정리','V59 CAD',str(non),'1','40~50% + 충분한 외벽','닫힌 메시 · M2 슬롯 및 피벗 실측'])
 sr=readcsv(oldfiles['STOCK_LIST.csv']);sr.append(['Orbbec Astra Mini Pro MX6000 A V1.2 + DF13 USB 하네스','1','회사재고, 실물 라벨/체결홀/케이블 확인'])
 pu=readcsv(oldfiles['PURCHASE_LIST.csv']);
 for row in pu[1:]:
  if len(row)<11:continue
  if row[2]=='00103-0410':row[4]='16개';row[10]+=' · 카메라 4개 증가'
  if row[2]=='01411-0400':row[4]='8개';row[10]+=' · 카메라 2개 증가'
 for r in newrows:pu.append(['재고 확인',r[3],r[1],r[0],r[2],'필요시','','','미견적','',r[-1]])
 bom=readcsv(oldfiles['bom.csv']);bom.extend([['회사재고','Orbbec Astra Mini Pro MX6000 A V1.2',1,'원본 STEP 참조, 실제 나사 및 케이블 확인'],['제작','카메라 지지대 PETG',1,'M4 볼트 4개'],['제작','카메라 우측 귀 PETG',1,'M2 슬롯'],['제작','카메라 좌측 귀 PETG',1,'M2 슬롯'],['구매','체결 M4x10 - 카메라 지지대',4,'기존 구매팩'],['구매','체결 M4x20 - 카메라 각도 피벗',2,'재고 확인'],['구매','M4 일반너트 - 카메라 피벗',2,'기존 구매팩'],['구매','M4 평와셔 0.8t - 카메라 피벗',2,'재고 확인'],['구매','M2x5 - Astra 후면',2,'실물 나사 깊이 확인']]);
 for k in files:oldfiles['STL/'+k+'.stl']=(O/(k+'.stl')).read_bytes()
 oldfiles.update({'PRINT_LIST.csv':writecsv(pr),'STOCK_LIST.csv':writecsv(sr),'PURCHASE_LIST.csv':writecsv(pu),'README_KR.md':(S/'assembly59.md').read_bytes(),'bom.csv':writecsv(bom),'SCARA_Fivebar_V59_Purchase_BOM.csv':newbuy.read_bytes(),'camera59_check.json':(S/'camera59_check.json').read_bytes()});oldfiles.pop('SCARA_Fivebar_V58_Purchase_BOM.csv',None)
 with zipfile.ZipFile(S/'SCARA_Fivebar_V59_Print.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
  for n,b in oldfiles.items():out.writestr(n,b)
 # Small delta package for user already printing V58. Only new/changed files.
 with zipfile.ZipFile(S/'SCARA_Fivebar_V59_Camera_Update.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
  for k in files:
   out.write(O/(k+'.stl'),'STL/'+k+'.stl');out.write(O/(k+'.step'),'STEP/'+k+'.step')
  for n in ['PRINT_LIST.csv','PURCHASE_LIST.csv','STOCK_LIST.csv','README_KR.md','SCARA_Fivebar_V59_Purchase_BOM.csv','camera59_check.json']:out.writestr(n,oldfiles[n])
 # full assembly plus updated base/ear STEP and generator (old CAD remains linkable separately)
 with zipfile.ZipFile(S/'SCARA_Fivebar_V59_CAD.zip','w',zipfile.ZIP_DEFLATED,compresslevel=9) as out:
  out.write(O/'SCARA_V59_Assembly.step','SCARA_V59_Assembly.step');out.write(R/'cad/add_camera_v59.py','cad/add_camera_v59.py')
  for k in files:out.write(O/(k+'.step'),'STEP/'+k+'.step')
  for n in ['README_KR.md','bom.csv','SCARA_Fivebar_V59_Purchase_BOM.csv','camera59_check.json']:out.writestr(n,oldfiles[n])
  out.writestr('BUILD.md','Use V5.8 release ZIPs in sim/ + AMR OEM AstraMiniPro_3D_V0.1_20221012.stp.gz. Run python cad/add_camera_v59.py --camera-zip PATH --assembly. Python 3.12 / build123d 0.10.0. The old 27 unchanged print STLs and older source remain in V5.8 release. The full 34-piece updated print ZIP includes all print geometry.\n')
for name in ['SCARA_Fivebar_V59_Print.zip','SCARA_Fivebar_V59_Camera_Update.zip','SCARA_Fivebar_V59_CAD.zip']:
 with zipfile.ZipFile(S/name) as z: assert z.testzip() is None; print(name,(S/name).stat().st_size,len(z.namelist()),flush=True)
