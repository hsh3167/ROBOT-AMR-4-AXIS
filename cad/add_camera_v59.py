"""V5.9 camera retrofit over exact V5.8 released base. No other printable geometry changes.
Usage: python cad/add_camera_v59.py --camera-zip ../amr/cad/vendor/AstraMiniPro_3D_V0.1_20221012.stp.gz
Coordinates mm, original V5.8 robot basis. OEM STEP stays unmodified; fits based on V1.2 80 mm rear pitch.
"""
from pathlib import Path
import argparse,base64,csv,gzip,io,json,math,struct,zipfile,hashlib
import numpy as np
from build123d import *
ROOT=Path(__file__).resolve().parents[1]; SIM=ROOT/'sim'; WORK=ROOT/'.camwork'; OUT=WORK/'v59'; OUT.mkdir(parents=True,exist_ok=True)
parser=argparse.ArgumentParser();parser.add_argument('--camera-zip',type=Path,required=True);parser.add_argument('--assembly',action='store_true');parser.add_argument('--reuse-camera-mesh',action='store_true');args=parser.parse_args()
PIVOT=(0.,27.,46.); ANGLE=35.; HOLES=[(x,y) for x in (-56.,56.) for y in (10.,44.)]
def box(x0,x1,y0,y1,z0,z1):return Pos(x0,y0,z0)*Box(x1-x0,y1-y0,z1-z0,align=(Align.MIN,Align.MIN,Align.MIN))
def vz(x,y,z,r,h):return Pos(x,y,z)*Cylinder(r,h,align=(Align.CENTER,Align.CENTER,Align.MIN))
def vx(x,y,z,r,h):return Pos(x,y,z)*Rot(0,90,0)*Cylinder(r,h,align=(Align.CENTER,Align.CENTER,Align.MIN))
def vy(x,y,z,r,h):return Pos(x,y,z)*Rot(-90,0,0)*Cylinder(r,h,align=(Align.CENTER,Align.CENTER,Align.MIN))
def norm(s):return Compound(children=s) if isinstance(s,ShapeList) else s
def bb(s):
 b=s.bounding_box();return [round(v,3) for v in (*b.min,*b.max)]
def normal(s):return Pos(*(-s.bounding_box().min))*s

def write_stl(s,path,tol=.06,ang=.23):
 export_stl(s,str(path),tolerance=tol,angular_tolerance=ang)
 assert path.stat().st_size>84,path

def printable(s,name):
 assert s.is_valid and len(s.solids())==1,(name,len(s.solids()))
 s=normal(s);write_stl(s,OUT/(name+'.stl'));export_step(s,str(OUT/(name+'.step')))
 return s

def b64mesh(s,name,tol=.06,ang=.23):
 p=OUT/name;write_stl(s,p,tol,ang);return base64.b64encode(p.read_bytes()).decode()

def pivot_transform(a):return Pos(*PIVOT)*Rot(-a,0,0)
# Exact old normalized base, then undo print translation.
with zipfile.ZipFile(SIM/'SCARA_Fivebar_V58_CAD.zip') as z:
 (WORK/'base58.step').write_bytes(z.read('STEP/04_base_plate.step'))
base0=Pos(-135,-248,-10)*import_step(str(WORK/'base58.step'))
base=base0
for x,y in HOLES:
 base=base-vz(x,y,-8,1.65,8.1)  # M4x0.7 blind tap pilot, NOT through the bed plate
assert abs((base0.volume-base.volume)-4*math.pi*1.65**2*8)<.1
# Support bridge with two wide feet and rear tie-bar. Fixed supports separated from rotating tabs.
stand=box(-65,65,4,16,0,4)+box(-65,-47,4,50,0,4)+box(47,65,4,50,0,4)
for x0,x1 in [(-63,-54.5),(54.5,63)]:
 stand=stand+box(x0,x1,17,37,3.9,54)
 # thick upright foot knee blocks (remain outside of moving ears)
 stand=stand+box(x0,x1,13,41,3.9,15)
 stand=stand-vx(x0-1,27,46,2.25,x1-x0+2)
for x,y in HOLES:stand=stand-vz(x,y,-1,2.25,6)
# Camera ears made as two mirror parts, M2 pads against nominal rear plane y=5.
# Horizontal 3.2x2.4 slots allow 80 ±0.30 mm hole pitch and print tolerance.
wing=box(35.5,47.5,2,5,-6,6)+box(46.8,53.5,-8,5,-8,8)
wing=wing-vx(46,0,0,2.25,9)
wing=wing-(vy(39.6,1,-0.,1.2,5)+vy(40.4,1,0.,1.2,5)+box(39.6,40.4,1,6,-1.2,1.2))
wing=norm(wing);wing_l=norm(mirror(wing,about=Plane.YZ));stand=norm(stand);base=norm(base)
print('solid validity',[(n,s.is_valid,len(s.solids()),bb(s)) for n,s in [('base',base),('stand',stand),('wingR',wing),('wingL',wing_l)]],flush=True)
parts_print=[('04_base_plate',base),('34_camera_stand',stand),('35_camera_ear_R',wing),('36_camera_ear_L',wing_l)]
for name,s in parts_print:print('printed',name,bb(printable(s,name)),flush=True)
# Camera bare module: keep exact OEM envelope; optical +Z -> robot local +Y, height Y -> +Z.
raw=WORK/'camera.step';raw.write_bytes(gzip.decompress(args.camera_zip.read_bytes()));cam_raw=import_step(str(raw)); b=cam_raw.bounding_box();
# geometric transform: rear plane local y=5, x/z centered. Optical axis maps +Y.
cam_local=Pos(0,5,-(b.min.Y+b.max.Y)/2)*Rot(0,0,180)*Rot(90,0,0)*Pos(-(b.min.X+b.max.X)/2,0,-b.min.Z)*cam_raw
# correcting raw height after rotation: Y->Z; translated by -center height
print('camera OEM bbox',bb(cam_raw),'local bbox',bb(cam_local),flush=True)
assert abs(cam_local.bounding_box().min.Y-5)<1e-3
T=pivot_transform(ANGLE);cam=norm(T*cam_local); wr=norm(T*wing);wl=norm(T*wing_l)
# Model fastener envelopes (thread form omitted). M2x5 only after stock thread depth confirmed.
fast=[]
for x,y in HOLES:
 fast.append(('체결 M4x10 - 카메라 지지대 → 베이스 M4 직접 탭',vz(x,y,-6,2,10)+vz(x,y,4,3.5,4)))
for sign in (-1,1):
 # pivot screws head at outboard face, nut on inboard side. 20 mm shaft + M4 nut.
 # 0.8t washer provides camera edge clearance; M4 nut seated on moving ear x=46.8.
 shaft=vx(43.8,27,46,2,20)+vx(63.8,27,46,3.5,4)
 washer=vx(63,27,46,4.5,.8)-vx(62.8,27,46,2.2,1.2)
 nut=(Pos(43.6,27,46)*Rot(0,90,0)*extrude(RegularPolygon(7/math.sqrt(3),6),3.2))-vx(43.5,27,46,2,3.4)
 if sign<0: shaft=norm(mirror(shaft,about=Plane.YZ));washer=norm(mirror(washer,about=Plane.YZ));nut=norm(mirror(nut,about=Plane.YZ))
 fast.append(('체결 M4x20 - 카메라 각도 피벗',shaft));fast.append(('체결 M4 평와셔 0.8t - 카메라 피벗',washer));fast.append(('체결 M4 일반너트 - 카메라 각도 피벗',nut))
 # local screw shaft through 3t ear, nominal 2 mm engagement. rear screw head accessible.
 fast.append(('체결 M2x5 - Astra 후면 M2 (실물 깊이 확인)',T*(vy(sign*40,2,0,1,5)+vy(sign*40,.2,0,1.9,1.8))))
# Conservative clearance check against all V5.8 motion based on aggregate part bboxes and arbitrary wrist yaw.
old=json.load(gzip.open(SIM/'v58.bin','rt'));m=old['m']; bds=m['bodies']; zmin=m['info']['zc_min']; ws=m['arm']['ws_y'];
min_high=min(p['bbox'][2]+zmin for n in ('carriage','proxA','proxB','distL','distR') for p in bds[n]);
rad=0
for n in ('tool','jawL','jawR'):
 for p in bds[n]:
  b=p['bbox']; ext=12 if n.startswith('jaw') else 0
  rad=max(rad,math.hypot(max(abs(b[0]),abs(b[3]))+ext,max(abs(b[1]),abs(b[4]))))
# camera module+mount+fasteners occupy y<=~60 and z<=~60 over angle range 20..60. Use transformed bbox corners (exact conservative).
def rotbb(b,a):
 t=math.radians(a); c,s=math.cos(t),math.sin(t); x0,y0,z0,x1,y1,z1=b
 v=np.array([(x,PIVOT[1]+y*c+z*s,PIVOT[2]-y*s+z*c) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)])
 return [*v.min(axis=0),*v.max(axis=0)]
local_bbs=[bb(cam_local),bb(wing),bb(wing_l)]; moving=[rotbb(b,a) for a in range(20,61) for b in local_bbs]; static=[bb(stand)]+[bb(s) for n,s in fast if 'M2' not in n]
allb=moving+static; ymax=max(v[4] for v in allb); zmax=max(v[5] for v in allb); zcam_min=min(b[2] for b in moving)
# Cable/hardware clearance is not certified; hard stops outside 20..60 not modelled.
report={'pivot_world_mm':PIVOT,'pitch_down_default_deg':ANGLE,'pitch_range_checked_deg':[20,60],'base_pilots':{'positions':HOLES,'diameter':3.3,'depth':8},'rear_pitch':80,'oem_bbox':bb(cam_raw),'camera_bbox_default':bb(cam),'stand_bbox':bb(stand),'camera_mount_ymax':ymax,'camera_mount_zmax':zmax,'rotating_assembly_min_z':zcam_min,'links_and_carriage_min_z':min_high,'vertical_clearance_conservative':min_high-zmax,'tool_xy_radius_conservative':rad,'tool_low_z_forward_clearance_conservative':ws[0]-rad-ymax,'workspace_y':ws,'z_upper_jaw_min':m['info']['zc_max']+m['info']['tip_z']}
print('CHECK',json.dumps(report,ensure_ascii=False,indent=2),flush=True)
assert report['vertical_clearance_conservative']>0 and report['tool_low_z_forward_clearance_conservative']>0 and zcam_min>4
# viewer overlay applied on top of V58 data; original V58 delta kept byte-for-byte.
patch={};metadata=json.loads(json.dumps(m,ensure_ascii=False));metadata['version']='V5.9 PETG + Astra Mini Pro';md=metadata['bodies']['base'];md[48]['note']+=' · 카메라 M4×0.7 직접 탭 4곳 (Ø3.3 깊이 8), 바닥판 가공 불필요'
patch['base_48.stl']=b64mesh(base,'base_48.stl')
add=[('Astra Mini Pro MX6000 A V1.2 · 회사재고 (원본 V0.1 STEP)','회사재고',cam,'RAW','84.9×20×24.264 STEP envelope; 2D V1.2 19.92d; Depth 600mm 이상, 근거리 RGB 검증 필요'),('카메라 지지대 PETG','제작',stand,'STAND','베이스 M4×10 네 곳, 피벗 M4×20'),('카메라 후면 우측 귀 PETG','제작',wr,'EAR_R','M2 슬롯 3.2×2.4, 80mm 피치'),('카메라 후면 좌측 귀 PETG','제작',wl,'EAR_L','M2 슬롯 3.2×2.4, 80mm 피치')]+[(n,'구매',s,'FASTENER','실물 M2 체결 깊이 및 피벗 조임 확인') for n,s in fast]
for i,(name,tag,shape,kind,note) in enumerate(add,start=len(md)):
 fn=f'base_{i:02d}.stl';print('mesh',fn,name,flush=True)
 # coarse full OEM triangulation; manufacturing geometry maintained in STEP, mesh is only visual.
 patch[fn]=base64.b64encode((WORK/'camera_mesh_cached.stl').read_bytes()).decode() if kind=='RAW' and args.reuse_camera_mesh else b64mesh(shape,fn,.16 if kind=='RAW' else .06,.45 if kind=='RAW' else .23)
 md.append({'name':name,'tag':tag,'file':fn,'note':note,'bbox':bb(shape)})
(SIM/'v59_camera.bin').write_bytes(gzip.compress(json.dumps({'m':metadata,'patch':patch},ensure_ascii=False,separators=(',',':')).encode(),compresslevel=9,mtime=0))
(WORK/'camera_check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
# Add-on CAD (camera, base, brackets and fasteners, all in original world coordinates).
# Full assembly optional: replace only the original base solid, append camera module (preserve all old solids).
assy=Compound(children=[base,stand,wr,wl,cam,*[norm(s) for _,s in fast]])
export_step(assy,str(OUT/'SCARA_V59_Camera_Module.step'))
if args.assembly:
 with zipfile.ZipFile(SIM/'SCARA_Fivebar_V58_CAD.zip') as z:(WORK/'old_assembly.step').write_bytes(z.read('SCARA_V58_Assembly.step'))
 a=import_step(str(WORK/'old_assembly.step'));solids=a.solids(); match=[i for i,q in enumerate(solids) if max(abs(x-y) for x,y in zip(bb(q),bb(base0)))<.02 and abs(q.volume-base0.volume)<.1]
 assert len(match)==1,match
 whole=Compound(children=[q for i,q in enumerate(solids) if i!=match[0]]+[base,stand,wr,wl,cam,*[norm(s) for _,s in fast]])
 export_step(whole,str(OUT/'SCARA_V59_Assembly.step'))
print('DONE',flush=True)
