# SCARA V4 저가형: 직렬 / 5절 링크 2가지, 구조 전부 3D프린트 (구매 직렬 39,500원 · 5절 47,200원), Kobra 2 Max 재활용 + 회사재고, AMR 탑재

작성: 2026-12-06 · 상태: **V4 저가형 상세 설계 (간섭 0건 검증), 실측 전** · 예산 50,000원 이하
검토 문서: `analysis/design_review_v4.md` (처짐 개선·AMR 넘어짐 포함) · 조립·출력 점검: `analysis/assembly_review_v4.md` · BOM: `bom/SCARA_V4_BOM.xlsx`
- 끝 처짐 (200 g): 직렬 0.51 mm, 5절 0.77 mm (보수적). AMR은 앞으로 넘어지지 않음 (감속 6 m/s² 이상 필요). 뒤 캐스터 들림 방지용 Kobra 베드판 균형추 3 kg 포함.
- 직렬 SCARA는 V4 저가형입니다 (링크·허브·브래킷·베이스·인클로저 PETG 3D프린트, 관절축 = 회사재고 숄더볼트 Ø12 + 6001 2개, Z = Kobra 프로파일 + V휠).
- 5절 링크도 V4 저가형입니다 (같은 관절 모듈, 두 모터는 공용 브리지 브래킷에 거꾸로, 팔꿈치·끝단은 힌지핀 Ø6 + 626).
- 다시 생성: `python3 cad/build_v4.py` (5절+직렬) → `python3 analysis/check_interference.py fivebar` / `serial` → `python3 bom/make_bom_v4.py` → `python3 sim/build_sim.py`
- **웹 시뮬레이션**: https://hsh3167.github.io/ROBOT-AMR-4-AXIS/ (설치 없이 브라우저에서 바로 열림)
- 공개 저장소 버전: 제조사 STEP 원본(`cad/vendor/`), 회사 재고 보유 수량, 라이선스가 불분명한 부품 사진은 뺐습니다. 각 폴더의 README 참고.
- V3 (알루 외주가공, 약 74만 원)는 PC의 `_v3_old/`에 있습니다. 아래는 V3 때 작성한 설명이며 작업영역·링크 길이·배선은 V4도 같습니다.

---

# SCARA V3: 작업영역 확장 (AMR 앞 범퍼 밖까지), 5절 링크 병렬 / 직렬 2가지 버전 (Kobra 2 Max 재활용 + 회사재고, AMR 탑재)

작성: 2026-12-06 · 상태: **상세 설계 V3 (V2 관절 모듈 그대로, 작업영역 확장, 간섭 전수 검증 완료), 실측 전**
검증 결과: `analysis/design_review_v3.md` (V3 변경), `analysis/design_review_v2.md` (V2 관절 모듈)
모터 토크, 보드 PCB 치수, 서보 치수는 가정값입니다. 실측 후 `cad/params.py`, `cad/lib.py`를 고치고 다시 생성하세요.
V2는 PC의 `_v2_old/`에 있습니다.

## 바로 보기
- **시뮬레이션**: `sim/index.html`을 더블클릭해 크롬이나 엣지로 엽니다. 인터넷 없이 동작합니다(three.js 내장).
  - 위쪽 탭: **① 5절 링크 병렬 SCARA**, **② 직렬 SCARA**, **비교표**. 오른쪽 위 **🌙 다크모드** 버튼 (선택이 저장됨).
  - **부품 클릭**: 3D에서 부품을 누르면 이름, 출처(회사재고/Kobra/구매/제작), 소속, 수량, 외형 크기, 비고를 보여 주고 같은 품목을 모두 강조합니다. "이 부품만 보기 / 숨기기 / 모두 보이기", Esc = 해제. 오른쪽 부품 목록 줄을 눌러도 됩니다.
  - **단면 보기**: 패널의 "단면 켜기" → X/Y/Z 평면, 위치 슬라이더, ⇄(남기는 쪽 바꾸기), J1 축 / J2 축 / Z 컬럼 / 끝단 바로가기, "정면에서 보기". 잘린 면은 부품 색을 어둡게 칠해 보여 줍니다.
  - 빈 바닥을 클릭하면 끝단이 그 위치로 갑니다. "픽앤플레이스 데모": AMR 앞 받침대에서 집어 (직렬) 상판 오른쪽 자리에 / (5절) 받침대 다른 곳에 내려놓습니다.
  - 빨간 점선 = AMR 앞 범퍼(y 338), 회색 점선 = 상판 앞 가장자리(y 300), 회색 상자 = 예시 받침대(상판과 같은 높이).
- **3D 모델 (홈자세 조립체, 단위 mm, 원점 = 로봇 원점: AMR 상판 중심에서 앞으로 200 mm)**
  - `out/fivebar/fivebar_scara_assembly.step`, `out/serial/serial_scara_assembly.step`
  - 부품별 STL: `out/<버전>/stl/`, 부품표: `out/<버전>/bom.csv`, BOM 엑셀: `bom/SCARA_V3_BOM.xlsx`
- **배선도**: `electrical/wiring_diagram.png` / `.svg` (실물 사진판은 `electrical/img/README.md`대로 사진을 받은 뒤 `wiring_illustrated.py`로 생성)

## 두 버전 요약 (V3)
| 항목 | ① 5절 링크 병렬 | ② 직렬 |
|---|---|---|
| 링크 (V2 → V3) | d 100, L1 120 → **170**, L2 200 → **230** mm | L1 150 → **175**, L2 150 → **175** mm |
| 로봇 위치 | AMR 상판 중심에서 **앞으로 200 mm** (베이스판이 뒤로 AMR 볼트까지 연장) | 같음 |
| 권장 작업영역 (로봇 좌표) | 300 × 185 mm (x ±150, y 95~280) | 300 × 170 mm (x ±150, y 110~280) + 상판 오른쪽 내려놓는 자리 60 × 100 |
| AMR 앞 범퍼 밖 도달 | **142 mm** (상판 앞 가장자리 밖 180 mm) | **142 mm** |
| 집은 물건을 AMR 상판에 내려놓기 | 불가 (작업영역이 앞쪽뿐) | **가능** (상판 오른쪽, AMR x 150~210, y 160~260) |
| 집는 높이 (바닥 기준) | 집게 끝 약 299~399 mm (상판 +13~+113) | 같음 |
| 작업영역 최악 자세 최대 가속 (200 g, 0.2 Nm 가정, 마진 2배) | 0.93 → **0.69 m/s²** | 0.36 → **0.31 m/s²** |
| 끝 처짐 (알루, 200 g) | 0.23 mm (보수적) | 0.18 mm |
| 베이스판 | 270 × 370 mm | 270 × 360 mm |
| 컬럼 높이, Z 범위 | 300 mm, 150~250 | 295 mm, 145~245 |

## V2에서 줄이고 없앤 것
- **베어링홀더 BGHK, 플렉시블 커플러, Ø12 출력축, 세로 관절판, 모터 브래킷, 직렬 팔꿈치 타워**를 모두 없앴습니다.
- 대신 **관절 모듈 하나를 공통으로** 씁니다: 캐리지 판(직렬은 링크1 팔꿈치 끝)에 보스를 일체로 가공하고 6001 베어링 2개를 압입합니다. 모터는 판에 바로 붙이고, Ø12 **출력 슬리브**가 모터축 Ø5를 직접 물고 플랜지에 링크를 볼트로 고정합니다.
- 6001 베어링은 회사재고 BGHK 홀더 4개에서 빼서 씁니다(빼기 어려우면 6001ZZ 구매).
- Z 모터를 컬럼 아래로 내려 위쪽 모터가 없어졌고, 리드스크루 하부 가이드도 없앴습니다.
- 프린트헤드 어댑터 보드와 서보용 강압 모듈은 **캐리지 아래**로 옮겼습니다. 끝단까지는 10심 유연 케이블 하나로 연결합니다.
- 직렬 손목 모터는 링크2 끝 포켓 위에 얹어, 공구가 매달리는 길이를 줄였습니다.
- 링크 보강: 직렬 링크1 16t 통판(비틀림), 링크2 15t ㄷ자, 5절 근위 16t ㄷ자, 원위 10t × 24. **링크는 알루 가공**이 전제입니다(처짐 계산 근거는 검증 보고서).

## 구조 (공통)
| 축 | 구동 | 모터 |
|---|---|---|
| J1, J2 | 직결 1:1. 모터(판 아래) → 출력 슬리브 → 6001 2개 (보스 압입) | Kobra Z모터 #1, #2 |
| J3 Z | 캐리지 승강, 컬럼 아래 모터 + 5-8 커플러 + T8 리드 8 mm, Ø20 샤프트 2개 + 무급유 부시 Ø20 4개(회사재고), 하단 금형스프링 완충(회사재고) | Kobra Z모터 #3 |
| J4 손목 | 끝단 모터 직결 1:1 | Kobra X모터 |
| 그리퍼 | 피니언 Ø24 + 좌우 랙, 평행 조, 열림 0~20 mm | 35kg 디지털 서보 (회사재고) |

- 하드스톱: 회사재고 우레탄 스토퍼 C-USLH10 (M5 나사, 판에 탭). 링크 팔 아래 스톱 핑거가 닿고, 그 직전에 같은 핑거가 원점 스위치 레버를 누릅니다.
- 직렬 J2 하드스톱은 링크1 아래 TPU 범퍼입니다.
- 집게 끝 최저 높이는 베이스판 윗면 + 3 mm (AMR 상판 + 13 mm)입니다. 베이스판 앞 가장자리와 집게가 부딪히지 않게 하려는 것입니다.

## 보드, 전장 인클로저, AMR 장착
- **보드 모델**: 웹에서 Trigorilla Spe A의 공개 3D 모델은 찾지 못했습니다(사진과 핀 설명만 있음). 그래서 **PCB 200 × 115 mm 가정**으로 주요 커넥터(X-CON, Y-CON, ZL/ZR, E-CON, POWER, USB, TMC2209 4개)를 배치한 근사 모델을 만들었습니다. 실측하면 `cad/lib.py`의 `trigorilla_board()`만 고치면 됩니다.
- **인클로저** (컬럼 뒤, 270 × 118 × 150 mm, PETG 3t): 뒤벽에 보드 마운트판 + 스탠드오프 + 보드, 앞쪽 오른편 DIN 레일에 **DDR-240B-24(회사재고)**, 왼쪽 벽 Kobra 80 mm 팬, 앞쪽 왼편 퓨즈홀더, 뚜껑에 비상정지와 케이블 글랜드 3개.
- **AMR 장착 (V3)**: AMR Pro Rev17f(`C:\AI_Work\amr_project`) 상판(Z286) 중앙의 로봇 인터페이스 M8 × 4 (피치 124 mm, 아래 155 × 155 보강판)에 베이스판(알루 10t)을 **접시머리 볼트**로 고정합니다. 로봇은 이 인터페이스보다 200 mm 앞에 있고, 베이스판이 뒤로 연장되어 볼트 4개를 받습니다. 뒤쪽 볼트 일부가 인클로저 아래에 오므로 베이스판을 먼저 고정하고 인클로저를 얹습니다.
- 전원: AMR 배터리 7S → 퓨즈 10A → DDR-240B-24 → 비상정지 → 보드. 벤치에서는 Kobra SMPS.
- 자세한 내용: `electrical/wiring_design.md`, `electrical/wiring_diagram.png`, `electrical/robot_pins.cfg`.

## 폴더
| 경로 | 내용 |
|---|---|
| `cad/params.py` | 모든 치수 (COMMON, FIVEBAR, SERIAL) |
| `cad/lib.py` | 부품 라이브러리 (회사 STEP 래퍼, Kobra 모터, 서보, 그리퍼, 보드, 전장품) |
| `cad/build.py` | 두 버전 조립체 생성 → `out/fivebar`, `out/serial` |
| `analysis/check_interference.py`, `check_homing.py`, `deflection.py` | 간섭 전수 검사, 원점/하드스톱 순서, 처짐 |
| `analysis/design_review_v3.md` | V3 작업영역 확장 검증 |
| `analysis/v3_study.py` | V3 링크 길이·관절 범위 검토 |
| `analysis/design_review_v2.md` | V2 검증 보고 (발견 문제 20건과 수정) |
| `bom/` | BOM 엑셀 (`make_bom.py`로 재생성) |
| `cad/kinematics.py` | 5절/직렬 역기구학 |
| `cad/amr_reduce.py` | AMR GLB를 시뮬레이션용으로 줄임 → `out/amr_lite.*` |
| `cad/vendor/` | 제조사 STEP (공개 저장소에는 없음, 직접 받기: `cad/vendor/README.md`) |
| `sim/build_sim.py`, `sim/template.html` | 시뮬레이션 생성 |
| `electrical/` | 배선 설계, 배선도(`wiring_diagram.py`로 재생성), 핀 설정 초안 |
| `analysis/` | V0 초기 링크 길이/토크 계산 |

## 다시 생성하는 방법
```
pip install build123d numpy trimesh fast_simplification python-fcl manifold3d
python cad/build.py                                   # 약 10초
python cad/amr_reduce.py ..\amr_project\cad-output\amr_current.glb out   # AMR 바뀔 때만
python sim/build_sim.py                               # sim/index.html
python analysis/check_interference.py                 # 간섭 검사 (약 1분)
```

## 확인이 필요한 것 (TBD)
- 모터 실제 토크(현재 0.2 Nm 가정). 측정 후 시뮬레이션 "모터 토크" 슬라이더에 넣으면 가속 한계가 다시 계산됩니다.
- Trigorilla Spe A PCB 외형과 구멍 위치.
- 35kg 서보 모델과 치수(현재 40.5 × 20 × 38 mm 표준 크기 가정), 신호를 파트팬 출력에서 낼 수 있는지.
- 5절 힌지핀 절단 길이, E-CON 리본 실제 길이.
- AMR 배터리 분기 위치와 AMR 비상정지 연동.

## 이전 버전
- V1 전체는 `scara_v1_package.zip`에 있습니다.

## V0에서 바뀐 것
- `cad/robot_cad.py`, `out/stl/`, `out/bodies.json`, `out/fivebar_scara_v0_home.step`, `sim/screenshot_demo.png`는 **V0 파일이라 더 이상 쓰지 않습니다**(V1은 `cad/build.py`와 `out/fivebar`, `out/serial`).
- 그리퍼: SG90 → 회사재고 35kg 서보. 보드 B는 예비.
