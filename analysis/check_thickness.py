"""V5: 프린트 부품(제작) 살 두께 자동 검사 - STL 표면에서 안쪽으로 광선을 쏴 두께 < thr 인 곳 비율. 실행: python analysis/check_thickness.py serial 3"""
import sys, json, os, numpy as np, trimesh
root=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out', sys.argv[1]); thr=float(sys.argv[2]) if len(sys.argv)>2 else 3.0
meta=json.load(open(root+'/bodies.json'))
for b,parts in meta['bodies'].items():
    for p in parts:
        if p['tag']!='제작': continue
        m=trimesh.load(root+'/stl/'+p['file'])
        if len(m.faces)<4: continue
        pts,fi=trimesh.sample.sample_surface_even(m,4000,seed=1)
        n=m.face_normals[fi]; o=pts-n*0.02
        loc,ri,_=m.ray.intersects_location(o,-n,multiple_hits=False)
        d=np.full(len(pts),np.inf); d[ri]=np.linalg.norm(loc-o[ri],axis=1)
        thin=d<thr
        if thin.mean()>0.03:
            P=pts[thin]
            print(f"{b:9s} {p['file']:16s} thin<{thr}: {thin.mean()*100:4.0f}%  min {d.min():.2f}  bbox_thin {P.min(0).round(0)}..{P.max(0).round(0)}  {p['name'][:60]}")
