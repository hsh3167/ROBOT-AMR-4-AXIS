from pathlib import Path
p=Path('sim'); s=(p/'v58.html').read_text()
s=s.replace('V5.8','V5.9').replace('V58','V59').replace('STL 31개','STL 34개').replace('기존 V5.7','이전 V5.8').replace('./v57.html','./v58.html').replace('SCARA_V59_Tap_Map.html','SCARA_V58_Tap_Map.html').replace('assembly58.md','assembly59.md')
s=s.replace('인서트 없는 PETG 시제 · 경제형 스페이서 반영','PETG 시제 · Astra Mini Pro 카메라 반영')
s=s.replace('M3×0.5 직접 탭 44곳 · M5 너트 포켓 5곳','기존 M3×0.5 직접 탭 44곳 · 카메라 M4×0.7 직접 탭 4곳 · M5 너트 포켓 5곳')
s=s.replace(' <small id="focusNote">',' <small id="focusNote">')
s=s.replace('<button id="wheels">Z 가이드</button>', '<button id="wheels">Z 가이드</button><button id="cameraFocus">카메라 확대</button>')
s=s.replace('<small id="focusNote">','<div class="row"><label for="camPitch">카메라 하향각</label><input id="camPitch" type="range" min="20" max="60" value="35" step="1"><span class="v" id="camPitchVal">35°</span></div><div class="row"><label style="width:auto"><input id="camFov" type="checkbox"> RGB 시야 개념선</label></div><small>Astra Mini Pro MX6000 · 80 mm M2 피치 · 근거리 RGB 초점/시야 실측 필요 · Depth 600 mm 이상. RGB 시야는 렌즈 중심 근사, 가림/왜곡 미반영.</small><br><small id="focusNote">')
s=s.replace("const [snap,delta]=await Promise.all([read('./v55.html').then(r=>r.text()),read('./v58.bin?rev=eclbu-20261221').then(r=>new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json())]);", "const [snap,delta,cameraDelta]=await Promise.all([read('./v55.html').then(r=>r.text()),read('./v58.bin?rev=eclbu-20261221').then(r=>new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json()),read('./v59_camera.bin?rev=astra-mini-v59').then(r=>new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json())]);")
s=s.replace('Object.assign(DATA.fivebar,delta.m);','Object.assign(DATA.fivebar,delta.m);\nObject.assign(STL.fivebar,cameraDelta.patch);\nObject.assign(DATA.fivebar,cameraDelta.m);')
s=s.replace("'Kobra 2 Max 재사용 · 고정축 간격 100 mm · 링크 170 / 230 mm'","'Astra Mini Pro · Kobra 2 Max 재사용 · 링크 170 / 230 mm'")
s=s.replace('const RF = buildRobot(\'fivebar\');', '''const RF = buildRobot('fivebar');
const cameraPivot=new THREE.Group(); cameraPivot.position.set(0,27,46); RF.bodies.base.add(cameraPivot);
for(const m of RF.meshes){const n=m.userData.part.name;if(n.startsWith('Astra Mini Pro')||n.startsWith('카메라 후면')||n.startsWith('체결 M2x5 - Astra')){cameraPivot.add(m);m.position.set(0,-27,-46);}}
const fovGeo=new THREE.BufferGeometry();const fovLine=new THREE.LineSegments(fovGeo,new THREE.LineBasicMaterial({color:0x33aaff,transparent:true,opacity:.8}));RF.bodies.base.add(fovLine);fovLine.visible=false;
function camAngle(){const a=+ui('camPitch').value;ui('camPitchVal').textContent=a+'°';cameraPivot.rotation.x=-(a-35)*rad;
  const r=-a*rad, pivot=new THREE.Vector3(0,27,46), axis=new THREE.Vector3(1,0,0), o=pivot.clone().add(new THREE.Vector3(0,29.264,0).applyAxisAngle(axis,r));const pts=[];const corners=[];
  for(const [x,z] of [[-1,-1],[1,-1],[1,1],[-1,1]]) {let v=new THREE.Vector3(x*Math.tan(62.7*rad/2),1,z*Math.tan(49*rad/2)).applyAxisAngle(axis,r);let t=v.z<-.001?(-32.6-o.z)/v.z:600/v.length();t=Math.min(t,600/v.length());const q=o.clone().addScaledVector(v,t);pts.push(o,q);corners.push(q);}
  for(let i=0;i<4;i++)pts.push(corners[i],corners[(i+1)%4]);fovGeo.setFromPoints(pts);fovLine.visible=ui('camFov').checked;renderer.inv?.();}
ui('camPitch').oninput=camAngle;ui('camFov').onchange=camAngle;camAngle();''')
s=s.replace('["M4×10 렌치볼트","00103-0410","12개"]','["M4×10 렌치볼트","00103-0410","16개"]')
s=s.replace('["M4 일반 육각너트","01411-0400","6개"]','["M4 일반 육각너트","01411-0400","8개"]')
s=s.replace('["손목 상판 M3 평와셔","WSSS6-3-1","4개"]];','["손목 상판 M3 평와셔","WSSS6-3-1","4개"],["카메라 피벗 M4×20","M4×20","2개"],["카메라 피벗 평와셔","M4 0.8t","2개"],["카메라 장착 M2×5 (깊이 실측)","M2×5","2개"],["Astra USB 2.0 DF13 하네스 (재고 확인)","Orbbec 호환","1개"]];')
s=s.replace('for(const key of [\'overview\',\'wrist\',\'elbow\',\'wheels\'])ui(key).onclick=()=>focus57(key);', '''for(const key of ['overview','wrist','elbow','wheels'])ui(key).onclick=()=>focus57(key);
function cameraFocus(){if(R!==RF)setRobot('fivebar');clearSel();controls.target.set(0,27,46);camera.position.set(170,245,151);controls.update();ui('focusNote').textContent='Astra Mini Pro · 베이스 전방 · 피벗 Z46 mm · 35° 기본';renderer.inv?.();}
ui('cameraFocus').onclick=cameraFocus;if(h.includes('camera'))cameraFocus();''')
s=s.replace('V5.7에서 출력 부품 12개를 변경했습니다.','V5.8 출력 부품 중 04 베이스판만 변경하고 34~36 카메라 마운트를 추가했습니다.')
s=s.replace(' · <a href="./SCARA_Fivebar_V59_CAD.zip" download>STEP · 소스</a>',' · <a href="./SCARA_Fivebar_V59_CAD.zip" download>STEP · 소스</a>')
assert 'cameraDelta.patch' in s and 'camAngle()' in s and 'v59_camera.bin' in s
s=s.replace('STL 34개 · 시험편 · 조립 안내</a>','STL 34개 · 시험편 · 조립 안내</a> &nbsp; <a href="./SCARA_Fivebar_V59_Camera_Update.zip" download>변경분 4개만</a>'); (p/'v59.html').write_text(s)
(p/'index.html').write_text('<!doctype html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="0; url=./v59.html"><title>SCARA V5.9 최신 시뮬레이션</title></head><body><a href="./v59.html">최신 V5.9 시뮬레이션 열기</a> · <a href="./v58.html">이전 V5.8</a></body></html>')
