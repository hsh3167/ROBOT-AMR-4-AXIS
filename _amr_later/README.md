# 나중 AMR 탑재 검토 자료 (2026-12-06 보관)
사용자 결정: 먼저 AMR 없이 책상 위 단독형으로 구현하고, AMR 탑재는 나중에 다시 검토.

- `amr_tipover.py`, `amr_tipover_result.txt`: V4를 AMR Pro Rev17f 상판에 올렸을 때의 넘어짐·뒤 캐스터 들림 계산 (로봇 원점 = 상판 중심 앞 200 mm).
  결론: 앞으로 넘어짐은 안전(6 m/s² 이상), 뒤 캐스터는 팔을 뻗고 제동하면 0.1~0.9 m/s²에서 들림 → 뒤 균형추 3 kg + 이동 자세 + 제동 0.5 m/s² 이하가 필요했음.
  다시 쓰려면 `cad/params.py`의 `AMR_LATER`(mount_y 등)를 COMMON에 합치고 AMR 장착 베이스판(M8 x4 피치 124)을 되살려야 함.
- `amr_reduce.py`, `amr_lite.*`: AMR GLB(`C:\AI_Work\amr_project\cad-output\amr_current.glb`)를 시뮬레이션용으로 줄이는 스크립트와 결과.
- AMR 전원 계획(배터리 7S → 퓨즈 10A → DDR-240B-24 회사재고 → 비상정지)은 `electrical/wiring_design.md` 4절 끝에 남겨 둠.
