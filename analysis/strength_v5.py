"""V5 보강 강도 점검: 그리퍼(집게·기어·체결), 손목 브래킷, 관절 캡, 끝 처짐 (그리퍼 무게 반영).
실행: python analysis/strength_v5.py  -> analysis/strength_v5_result.txt
재료: PETG 인장강도 약 50 MPa (레이어 안쪽 방향), 레이어 사이 약 25~30 MPa 가정. 하중은 35 kg·cm 서보 정지 토크 (6.8 V)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'cad'))
import deflection_v4 as D
import gripper_v5 as G

out = []
P = lambda s='': out.append(s)
g = 9.81
T_SERVO = 35 * g / 100                      # 35 kg·cm -> 3.43 N·m
S_IN, S_X = 50.0, 27.0                      # PETG 레이어 안쪽 / 레이어 사이 (MPa)

P('== 그리퍼: 서보 정지 토크 3.43 N·m가 그대로 집게에 걸릴 때 (최악) ==')
for name, r, b_f, t_f, lever, inlayer in (('V4', 12.0, 18.0, 8.0, 62.0, False), ('V5', G.RP, 20.0, 12.0, G.Z_ROOT[0] - (G.Z_TIP + 2), True)):
    F = T_SERVO / (2 * r / 1000)             # 피니언 하나가 랙 둘을 밂 -> 집게 하나 힘
    Z = b_f * t_f ** 2 / 6
    sig = F * lever / Z
    allow = S_IN if inlayer else S_X
    P(f'  {name}: 집게 힘 {F:.0f} N, 손가락 뿌리 {t_f:.0f}x{b_f:.0f} mm, 팔 {lever:.0f} mm -> 굽힘 {sig:.0f} MPa '
      f'({"레이어 안쪽" if inlayer else "레이어 사이 (랙 일체라 세워서 출력)"}, 안전율 {allow / sig:.1f})')
F = T_SERVO / (2 * G.RP / 1000)
Y = 0.296                                    # 루이스 치형계수 z16
sig_t = F / (10 * G.GM * Y)
P(f'  V5 기어 이뿌리 (루이스, m{G.GM} z{G.GZ}, 폭 10): {sig_t:.0f} MPa (안전율 {S_IN / sig_t:.1f}). V4는 피니언(z -75..-68)과 랙(z -88..-78)이 높이가 달라 맞물리지 않았음')
M = F * ((G.Z_TIP + 2) * -1 + (G.Z_RACK[0] + G.Z_RACK[1]) / 2) / 1000
P(f'  V5 집게 -> 랙 체결: 모멘트 {M:.1f} N·m. 뿌리 블록(길이 22)이 하우징 바닥을 밀어 대부분 받음 -> 받침 힘 약 {M / 0.022:.0f} N (면압 {M / 0.022 / (22 * 6):.1f} MPa)')
P(f'    볼트 M3 x2 (간격 12)가 모두 받는다고 쳐도 인장 {M / 0.012:.0f} N -> M3 인서트 뽑힘 강도(약 600~900 N)와 비슷. 그래서 아래 권장 집기 힘 제한')
grip_need = 1.0 * g * 2 / (2 * 0.4)
P(f'  권장: 집기 힘은 서보 명령으로 제한 (물건 1 kg, 마찰 0.4, 안전율 2 -> 집게당 {grip_need:.0f} N 이면 충분). '
  f'이때 손가락 {grip_need / F * (F * (G.Z_ROOT[0] - (G.Z_TIP + 2)) / (20 * 144 / 6)):.1f} MPa, 기어 {grip_need / F * sig_t:.1f} MPa')
P('  V4 랙 가이드 블록: 벽 2.5, 바닥·천장 1.0 mm, 서보 브래킷과 연결 없음 -> V5 하우징 바닥 5 / 벽 5·8 / 뚜껑 4.5, 프레임 양옆 벽 8 mm에 M3x30 x4')
P('  V4 손목 허브: 슬릿이 지름 전체를 갈라 두 반쪽이 윗판 1 mm에 붙어 있음, 클램프 볼트 없음 -> V5 반쪽 슬릿 + 클램프 귀 + M3 볼트·너트 + D컷 면')

P('\n== 손목 브래킷 ==')
m_tip = 0.28 + 0.041 + 0.225 + 1.0
F_w = m_tip * g * 2                          # 1 kg 물건 + 2g (충격 여유)
P(f'  V4: 기둥 Ø7 x 4개 (길이 34), 링크 체결 나사 없음, 스위치가 브래킷 밖에 떠 있음')
I_post = math.pi * 7 ** 4 / 64
I_wall = 54 * 5.5 ** 3 / 12
P(f'  V5: 양옆 벽 5.5 x 54 (단면 2차 모멘트 기둥 하나 {I_post:.0f} -> 벽 하나 {I_wall:.0f} mm4, 약한 방향), 윗판 M3 x4 (원 r15) -> 링크')
P(f'      하중 {F_w:.0f} N (끝 질량 {m_tip:.2f} kg x 2g) -> 볼트 하나 {F_w / 4:.0f} N 인장 (M3 인서트 여유 충분)')

P('\n== 관절 클램프 캡 ==')
P('  V4: M3 x4 (원 r16.5), 플랜지 Ø39 -> 구멍 바깥 벽 1.3 mm. V5: M3 x3 (r17, 팔 반대쪽 60/180/300°), 플랜지 Ø46 (팔 쪽 x>19.5만 자름) -> 벽 4.3 mm')
P('  V4 와셔: PETG 1 mm (로크너트 아래, 크리프로 풀림). V5: 강 평와셔 M10 2t')

P('\n== 끝 처짐 (그리퍼 무게 반영) ==')
D.TIP = 0.28 + 0.041 + 0.225                # 손목모터 + C브래킷 + 그리퍼 전체 (analysis/mass_props.py)
P(f'  끝 질량 {D.TIP:.3f} kg (V4 계산은 0.534 kg 가정)')
for pay in (0.2, 0.5):
    n = D.serial(pay); f = D.fivebar(pay)
    P(f'  페이로드 {pay * 1000:.0f} g: 직렬 {n["straight"]:.2f} mm (비틀림 {n["twist"]:.2f}), 5절 (보수적) {f["total"]:.2f} mm')

# V5.5 병합 전 검토 (사용자 2026-12-10 "강도 너무 약한 곳 있는지"): 팔 무게가 모이는 곳
P()
P('== V5.5 검토: 팔 모멘트가 지나가는 곳 (직렬, 팔을 앞으로 다 편 자세, 질량은 mass_props 값) ==')
m_l1, r_l1, m_l2, r_l2, m_tool, r_tool, pay, off = 0.706, 0.142, 1.652, 0.341, 0.804, 0.350, 0.5, 0.085
M_j1 = g * (m_l1 * r_l1 + m_l2 * r_l2 + m_tool * r_tool + pay * r_tool)
M_w = M_j1 + g * (m_l1 + m_l2 + m_tool + pay) * off
P(f'  J1 축 굽힘 모멘트 {M_j1:.1f} N·m (페이로드 500 g), Z 휠 줄 기준 {M_w:.1f} N·m. 동적 (가감속·충격) 2배로 봄')
Fb = M_j1 / 0.015
P(f'  J1 6001 두 개 (중심 간격 15): 반경 하중 {Fb:.0f} N -> 프린트 허브 구멍 면압 {Fb / (28 * 8):.1f} MPa (동적 {2 * Fb / (28 * 8):.1f}). PETG 압축 항복 약 55 -> 여유. 장기 크리프 때문에 압입은 0.05 정도 억지로')
def _sec(rects):
    A = sum(w * h for w, h, y0 in rects); yc = sum(w * h * (y0 + h / 2) for w, h, y0 in rects) / A
    I = sum(w * h ** 3 / 12 + w * h * (y0 + h / 2 - yc) ** 2 for w, h, y0 in rects)
    return I / max(max(abs(y0 - yc), abs(y0 + h - yc)) for w, h, y0 in rects)
Fw = M_w / 0.066                              # 휠 위아래 간격 66
Mr = Fw * 58                                  # 위 휠 (z 58) -> 판 뿌리 (z 0)
for nm, rc in (('V5.4 (리브 4x14, 길이 12 x2)', [(84, 10, 0), (4, 12, 10), (4, 12, 10)]), ('V5.5 (바깥 두 쪽 x 21~42 를 뒤로 6 두껍게 10 -> 16)', [(84, 10, 0), (42, 6, 10), (4, 6, 16), (4, 6, 16)])):
    Z = _sec(rc); sg = Mr / Z
    P(f'  Z 휠 판 뿌리 (캐리지 판과 L 이음) {nm}: 위 휠 줄 힘 {Fw:.0f} N, 굽힘 {sg:.1f} MPa (동적 {2 * sg:.1f}) -> 안전율 레이어 안쪽 {S_IN / 2 / sg:.1f} / 레이어 사이 {S_X / 2 / sg:.1f}')
P('  -> V5.5 에서 휠 판 바깥 두 쪽을 두껍게 함 (가운데는 J1 모터 기둥 발판, 리브를 키우면 J1 원점 스위치와 겹침). L 자를 옆으로 눕혀 출력하면 이 응력은 레이어 안쪽 방향')
P(f'  컬럼 발: 프로파일이 발 안에 50 mm 꽂힘 -> 모멘트 {2 * M_w:.0f} N·m 일 때 면압 {2 * M_w * 1000 / (50 ** 2 / 6 * 40):.1f} MPa (여유)')
P('  T8 너트 자리: 캐리지 판의 Ø4.2 여유 구멍과 가운데 구멍 사이 살 0.9 mm (깊이 15). 너트 플랜지가 판 아랫면 전체로 받으므로 하중 경로 아님 (그대로 둠)')

txt = '\n'.join(out)
print(txt)
open(os.path.join(HERE, 'strength_v5_result.txt'), 'w', encoding='utf-8').write(txt + '\n')
