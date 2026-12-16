# 콜로니 워즈: 벤전스 (플레이스테이션 북미판) 한글 패치

Colony Wars: Vengeance 의 시험 단계(v0.9) 한글 패치입니다. 배포 묶음(xdelta)은 릴리즈에 있습니다.

- 적용 대상: Colony Wars - Vengeance (USA) 의 트랙 1
- 원본 md5: `1D1F9A564AB93974E8891065FB5F2CB5`

## 바뀌는 것

- 메뉴·작전 브리핑·결과 보고·임무 목표·HUD 등 게임 안 글자
- 비행 중 무전 글, 원래 화면에 글이 없던 전투 중 외침 자막
- 동영상 26편 자막(영상 다시 인코드)

## 폴더

- `tools/` — 글 추출·빌드(`build_disc.py`)·한글 출력 훅(`hook.py`·`build_game.py`·`build_front.py`)·흉내 검산(`sim_*.py`)·동영상 자막(`mv_sub.py`)·배포(`make_dist.py`)
- `docs/` — 조사·작업 기록

원본 게임 데이터(ROM·그림·음성·영상)와 게임 원문은 들어 있지 않습니다.
