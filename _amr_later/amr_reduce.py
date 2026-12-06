"""AMR(Pro Rev17f) GLB를 시뮬레이션용 경량 메쉬로 줄인다 (색별 병합 + 데시메이션).
입력: C:\\AI_Work\\amr_project\\cad-output\\amr_current.glb (m, Y-up)
출력: out/amr_lite.bin + out/amr_lite.json (mm, Z-up, AMR 좌표 그대로)
"""
import json, sys, os, numpy as np, trimesh, fast_simplification
src = sys.argv[1]; out_dir = sys.argv[2]
sc = trimesh.load(src)
groups = {}
for node in sc.graph.nodes_geometry:
    T, gname = sc.graph[node]
    g = sc.geometry[gname]
    if not hasattr(g, 'faces') or len(g.faces) == 0: continue
    m = g.copy(); m.apply_transform(T)
    try:
        c = m.visual.material.baseColorFactor[:3] if hasattr(m.visual, 'material') else m.visual.face_colors[0][:3]
    except Exception:
        c = np.array([180, 180, 180])
    c = np.array(c, dtype=float); c = c / 255 if c.max() > 1.0 else c
    key = tuple(np.round(c * 8) / 8)
    groups.setdefault(key, []).append(m)
parts = []; blob = bytearray()
for key, ms in groups.items():
    m = trimesh.util.concatenate(ms)
    v = m.vertices * 1000.0
    v = np.c_[v[:, 0], -v[:, 2], v[:, 1]]           # glTF Y-up(m) -> CAD Z-up(mm)
    f = m.faces
    if len(f) > 3000:
        v, f = fast_simplification.simplify(v.astype(np.float32), f.astype(np.int32), target_reduction=0.93)
    v = v.astype(np.float32); f = f.astype(np.uint32)
    parts.append({'color': [round(x, 3) for x in key], 'vofs': len(blob), 'nv': int(len(v)), 'fofs': len(blob) + v.nbytes, 'nf': int(len(f))})
    blob += v.tobytes() + f.tobytes()
json.dump({'parts': parts, 'note': 'AMR Pro Rev17f amr_current.glb, simplified'}, open(os.path.join(out_dir, 'amr_lite.json'), 'w'))
open(os.path.join(out_dir, 'amr_lite.bin'), 'wb').write(blob)
print(len(parts), 'groups', sum(p['nf'] for p in parts), 'faces', len(blob) // 1024, 'KB')
