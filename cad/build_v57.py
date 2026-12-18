"""PETG parallel SCARA R5.7. Run with Python + build123d and V5 sources in cad/."""
import json,sys,os,inspect,math
from pathlib import Path
from build123d import *
import build_v5 as V
from lib import cyl,box,BUY,MAKE
ROOT=Path(__file__).resolve().parents[1]
dst=ROOT/'out/fivebar57'
(dst/'stl').mkdir(exist_ok=True,parents=True)
# Stock bumper envelope. The STEP is not in the public CAD set.
V.lib.stopper_c_uslh10=lambda:cyl(5,17)+cyl(2.5,7,z=-7)
def norm(x):
 return Compound(children=x) if isinstance(x,ShapeList) else x
def wrap(f):
 return lambda *a,**kw:norm(f(*a,**kw))
for n,f in list(vars(V.lib).items()):
 if inspect.isfunction(f) and f.__module__==V.lib.__name__:setattr(V.lib,n,wrap(f))
V.mirror=wrap(V.mirror)
bs,info,P=V.fivebar4()
print('baseline generated',flush=True)
D={b.name:b for b in bs}
def part(k,i):return D[k].parts[i]
def change(k,i,s,name=None,tag=None):
 p=part(k,i)
 p.update(shape=norm(s))
 if name:p.update(label=name,note='')
 if tag:p.update(tag=tag)
def ring(x,z,h,od=7.5,id=5.1):return cyl(od/2,h,x,0,z)-cyl(id/2,h+2,x,0,z-1)
def pin(x,z,l):return cyl(4.25,5,x,0,z)+cyl(2.5,l,x,0,z-l)
def nut():
 return extrude(Pos(0,0,13)*RegularPolygon(8/math.sqrt(3),6),5)-cyl(2.55,7,z=12)
for k in ('proxA','proxB','distR'):
 x,z,h=(230,77,8) if k=='distR' else (170,25,18)
 change(k,0,part(k,0)['shape']-cyl(4.25,h+2,x,0,z-1))
 D[k].add('625 내륜 금속 슬리브 ID5.1 OD7.5 L%d'%h,ring(x,z,h),BUY)
for i,x in [(21,-50),(28,50)]:
 change('carriage',i,ring(x,8.5,7,16,12.1),'6001 내륜 금속 슬리브 ID12.1 OD16 L7',BUY)
for k,i,z,l in [('distL',1,69,60),('distR',3,90,80)]:
 change(k,i,pin(0,z,l),'팔꿈치 M5×%d 원통머리 볼트'%l,BUY)
 change(k,i+1,ring(0,48,z-66),'팔꿈치 외부 금속 슬리브 ID5.1 OD7.5 L%d'%(z-66),BUY)
 D[k].add('팔꿈치 M5 나일론 너트',nut(),BUY)
 D[k].add('625 내륜 금속 와셔 ID5.1 OD7.5 L2',ring(0,18,2),BUY)
change('distR',5,ring(230,69,3),'끝단 외부 금속 슬리브 ID5.1 OD7.5 L3',BUY)
change('distL',3,pin(230,92,40),'끝단 M5×40 원통머리 볼트 + 내륜 와셔 별도',BUY)
D['distL'].add('625 내륜 금속 와셔 ID5.1 OD7.5 L2',ring(230,90,2),BUY)
# Side feed from +Y. Recess front pilot without opening the full width of the bottom deck.
s=part('distL',6)['shape']-box(226.5,233.5,0,30,4,12)-box(218.3,241.7,0,30,8.6,12)
s-=box(208.51,251.49,-28,28,44.9,45.9)
change('distL',6,s,'손목 C 브래킷 PETG · +Y 삽입 홈 7 / 파일럿 23.4 / 상부 여유 0.9')
for i in range(9,13):
 p=part('distL',i);change('distL',i,Pos(0,0,1)*p['shape'])
 x,y,_=p['shape'].bounding_box().center()
 D['distL'].add('손목 상판 M3 평와셔 ID3.2 OD6 L1',Pos(x,y,0)*ring(0,65,1,6,3.2),BUY)
# Two straight spacers per side. Horizontal adjustment through short slots, retaining hex nut flats.
wp=part('carriage',45)['shape'];deck=part('carriage',36)['shape']
for z in (-8,58):
 x=-29.8
 wp-=box(x-.45,x+.45,-89,-83.6,z-2.6,z+2.6)
 for dx in (-.45,.45):
  wp-=Pos(x+dx,-86,z)*Rot(90,0,0)*Cylinder(2.6,6)
  wp-=Pos(x+dx,-83.7,z)*Rot(-90,0,0)*Rot(0,0,30)*extrude(RegularPolygon(8.1/math.sqrt(3),6),11.5)
 if z<0:
  wp-=box(x-4.5,x+4.5,-83.7,-78.4,-21,z)
  deck-=Pos(x,-78.6,z)*Rot(-90,0,0)*cyl(3.35,5.2)
change('carriage',45,wp,'Z 휠판 · 좌측 축간 조절 ±0.45 mm, 직선 스페이서')
change('carriage',36,deck)
for i in (47,49,51,53):change('carriage',i,part('carriage',i)['shape'],'직선 V휠 스페이서 Ø8 × 6.4 (재사용 선별)')
# Fuse each PSU foot separately. build123d may preserve disjoint additions as a compound.
parts=part('base',97)['shape'].solids()
supports=[]
for sign in (-1,1):
 group=[p for p in parts if p.center().X*sign>0]
 u=group[0].fuse(*group[1:]) if len(group)>1 else group[0]
 assert len(u.solids())==1
 supports.append(u)
change('base',97,Compound(children=supports))
print('changes ready',flush=True)
for b in bs:
 for p in b.parts:
  p['shape']=norm(p['shape'])
  if not p['shape'].is_valid:print('INVALID',b.name,p['label'])
  if '편심너트' in p['label']:p['label']=p['label'].replace('스페이서/편심너트','직선 스페이서')
  if '편심너트' in p['note']:p['note']='좌측 장공 조절, 직선 스페이서'
  if '인서트' in p['label'] and '브래킷 윗판' in p['label']:p['note']='M3 와셔 1t 추가'
V.ROOT=str(ROOT)
V.export('fivebar57',bs,info,P,V.pose_fivebar(info),arm=dict(V.F,ws_y=[120,280]))
m=json.loads((dst/'bodies.json').read_text())
m.update(robot='fivebar',version='V5.7 PETG')
m.pop('fasteners',None)
(dst/'bodies.json').write_text(json.dumps(m,ensure_ascii=False,indent=1))
