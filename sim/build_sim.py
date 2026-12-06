"""out/fivebar, out/serial (bodies.json + stl) 과 out/amr_lite.* 를 묶어 단일 HTML 시뮬레이션(sim/index.html) 생성.
실행: python sim/build_sim.py   (먼저 python cad/build.py, python cad/amr_reduce.py <amr_current.glb> out)"""
import base64, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'out')
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
meta, stl = {}, {}
for name in ('fivebar', 'serial'):
    m = json.load(open(os.path.join(OUT, name, 'bodies.json'), encoding='utf-8'))
    meta[name] = m
    stl[name] = {p['file']: b64(os.path.join(OUT, name, 'stl', p['file'])) for parts in m['bodies'].values() for p in parts}
amr = None
if os.path.exists(os.path.join(OUT, 'amr_lite.json')):
    amr = {'meta': json.load(open(os.path.join(OUT, 'amr_lite.json'))), 'bin': b64(os.path.join(OUT, 'amr_lite.bin'))}
tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
V = os.path.join(HERE, 'vendor')
du = lambda fn: 'data:text/javascript;base64,' + b64(os.path.join(V, fn))
imap = json.dumps({'imports': {'three': du('three.module.min.js'),
                               'three/addons/controls/OrbitControls.js': du('OrbitControls.js'),
                               'three/addons/loaders/STLLoader.js': du('STLLoader.js')}})
html = (tpl.replace('/*__IMPORTMAP__*/', imap)   # three.js r160 (MIT) 내장 -> 오프라인 동작
           .replace('/*__META__*/null', json.dumps(meta, ensure_ascii=False))
           .replace('/*__STL__*/null', json.dumps(stl))
           .replace('/*__AMR__*/null', json.dumps(amr)))
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(html)
print('index.html', len(html) // 1024, 'KB')
