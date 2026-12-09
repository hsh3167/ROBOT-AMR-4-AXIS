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

txt = '\n'.join(out)
print(txt)
open(os.path.join(HERE, 'strength_v5_result.txt'), 'w', encoding='utf-8').write(txt + '\n')
