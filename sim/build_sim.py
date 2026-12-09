"""out/fivebar, out/serial (bodies.json + stl) 를 묶어 단일 HTML 시뮬레이션(sim/index.html) 생성.
실행: python sim/build_sim.py   (먼저 python cad/build_v4.py)"""
import base64, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
OUT = os.path.join(ROOT, 'out')
sys.path.insert(0, os.path.join(ROOT, 'bom'))
import purchase_v5 as PV
import kobra_disassembly_v5 as KD
b64 = lambda p: base64.b64encode(open(p, 'rb').read()).decode()
meta, stl = {}, {}
for name in ('fivebar', 'serial'):
    m = json.load(open(os.path.join(OUT, name, 'bodies.json'), encoding='utf-8'))
    for parts in m['bodies'].values():
        for p in parts:
            q = PV.match(p['name'], name) if p.get('tag') == '구매' else None
            if q: p['misumi'] = f"{q['code']} · {q['maker']}"
    m['purchase'] = [dict(item=(q['item'] if q['model'] is None else q['model']), code=q['code'], maker=q['maker'], spec=q['spec'],
                          price=q['price'], qty=q.get('qty')) for q in PV.for_robot(name)]
    m['kobra'] = KD.for_robot(name); m['kobraSkip'] = KD.SKIP
    meta[name] = m
    stl[name] = {p['file']: b64(os.path.join(OUT, name, 'stl', p['file'])) for parts in m['bodies'].values() for p in parts}
tpl = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
V = os.path.join(HERE, 'vendor')
du = lambda fn: 'data:text/javascript;base64,' + b64(os.path.join(V, fn))
imap = json.dumps({'imports': {'three': du('three.module.min.js'),
                               'three/addons/controls/OrbitControls.js': du('OrbitControls.js'),
                               'three/addons/loaders/STLLoader.js': du('STLLoader.js')}})
html = (tpl.replace('/*__IMPORTMAP__*/', imap)   # three.js r160 (MIT) 내장 -> 오프라인 동작
           .replace('/*__META__*/null', json.dumps(meta, ensure_ascii=False))
           .replace('/*__STL__*/null', json.dumps(stl)))
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(html)
print('index.html', len(html) // 1024, 'KB')
