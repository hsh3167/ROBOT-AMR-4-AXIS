"""로봇 질량·무게중심 추정 (STL 부피 x 재질 밀도, 구매품은 카탈로그/가정 질량).
python analysis/mass_props.py [fivebar|serial]  -> 바디별 질량, 무게중심 (바디 자기 좌표)"""
import json, os, sys, re
import numpy as np, trimesh
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
PETG = 1.27e-6 * 0.6        # kg/mm3 x 평균 채움 (벽 + 40% 채움 가정)
FIXED = [  # (라벨 정규식, kg) - 구매품·분해품 가정 질량
    (r'모터.*Kobra|Kobra.*모터|손목 모터', 0.28), (r'6001', 0.022), (r'626', 0.008), (r'35kg 디지털 서보', 0.065),
    (r'Kobra PSU', 1.0), (r'AC 인렛', 0.1), (r'메인보드', 0.15), (r'보드 커넥터', 0.03), (r'팬 80', 0.08), (r'비상정지', 0.08), (r'퓨즈', 0.02),
    (r'강압 모듈', 0.04), (r'어댑터 보드', 0.02), (r'리밋 스위치|원점 스위치|필라멘트 센서', 0.01), (r'POM V휠', 0.012),
    (r'T8 안티', 0.02), (r'커플러', 0.03), (r'우레탄 스토퍼', 0.004)]
DENS = [(r'바닥판: Kobra 베드', 2.7e-6), (r'알루 프로파일|Kobra Z축 알루', 2.7e-6 * 0.55), (r'숄더볼트|^로크너트|힌지핀|리드스크루|클램프 볼트|스페이서 / 편심|와셔 C-', 7.85e-6)]


def part_mass(name, tag, vol):
    for rx, m in FIXED:
        if re.search(rx, name): return m, 'fixed'
    for rx, d in DENS:
        if re.search(rx, name): return vol * d, 'dens'
    if tag == '제작': return vol * (1.27e-6 * 1.0 if 'TPU' in name else PETG), 'print'
    return vol * 1.0e-6, "guess"


def bodies(robot, skip=None):
    d = json.load(open(os.path.join(ROOT, 'out', robot, 'bodies.json'), encoding='utf-8'))
    out = {}
    for b, ps in d['bodies'].items():
        M = 0.0; S = np.zeros(3); rows = []
        for p in ps:
            if skip and re.search(skip, p['name']): continue
            m_ = trimesh.load(os.path.join(ROOT, 'out', robot, 'stl', p['file']))
            vol = abs(m_.volume); c = m_.center_mass if vol > 1 else m_.bounds.mean(axis=0)
            m, how = part_mass(p['name'], p['tag'], vol)
            M += m; S += m * np.array(c); rows.append((p['name'], m, how))
        out[b] = dict(m=M, c=S / max(M, 1e-9), rows=rows)
    return out, d


if __name__ == '__main__':
    robot = sys.argv[1] if len(sys.argv) > 1 else 'serial'
    B, _ = bodies(robot)
    tot = 0
    for b, v in B.items():
        tot += v['m']; print(f'{b:9s} {v["m"]:.3f} kg  cg {np.round(v["c"], 0)}')
    print(f'합계 {tot:.2f} kg')
