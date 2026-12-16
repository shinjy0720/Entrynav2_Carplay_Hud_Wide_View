# EntryNav2 CarPlay HUD Wide View

CarPlay HUD Wide View(NBT EVO용, [carplay-hud-wide-view](https://github.com/shinjy0720/carplay-hud-wide-view))를 **EntryNav2(MINI F5x)** HUD 에 옮긴 것.
CarPlay 길안내를 HUD 교차로 칸(250×116)에 **한 장의 그림**으로 그립니다: 화살표, 거리, 도로명, 도착시간·남은 거리, 차선, 회전 직전 깜빡임.

## 구조
- 그리기: MINI 커스텀 CarPlay HUD와 같은 소스(nbtevo-carplay-advanced 1.6.5 + MINI 패치) 위에 Wide View 그림(`device/hud_wide.py`, 고정 태그).
- 전송: 설치앱의 EntryNav2 전송(`tools/en2hud`: OEM libvmostclient, cerary hud_bridge 순서). 여기에 Wide View 칸을 더함(`en2wv/patch_en2_wide.py`):
  - 인스턴스 3개 추가: `TopFrame3`(틀), `1.JunctionView` / `2.JunctionView`(그림 쌍), 그림 쌍을 TopFrame3 에 넣음.
  - NBT 에서 고정 번호였던 칸(0x10, 0x13/0x14, 틀 1)을 EntryNav2 가 준 번호로.
  - HUD 가 그 칸을 안 주면(거부·없음) Wide View 는 비키고 en2hud 그림(화살표 다각형)으로.
  - 보내기 줄 128 → 1024(그림 한 장이 C05 조각 최대 255개).
- payload 형식은 en2hud 와 같음(`mini-en2hud-payload-V<버전>.zip`, `en2hud/bin/mini_hud`) → 앱 'EntryNav2 CarPlay HUD' 탭 ③이 같은 방식으로 설치.

## 스위치 (`/var/local/data/minihud/`)
- `en2_wide_off`: Wide View 칸을 만들지 않음(en2hud 그대로).
- `hud_en2_idle`: 경로 없을 때도 HUD 유지(시험). Wide View 는 이때만 경로 없는 그림을 그림.
- 그 밖에 en2hud·Wide View 스위치 그대로(`hud_eta_off`, `hud_blink_off`, `wideview_car` …).

## 모르는 것 (실차 전)
- EntryNav2 HUD 가 `TopFrame3`, `1./2.JunctionView` 이름으로 인스턴스를 주는지(NBT MINI HUD 에는 그 칸이 있음: 0x10, 0x13/0x14 250×116).
- C05 비트맵(0x83)을 EntryNav2 가 같은 OpType 으로 받는지.
- 로그: `/tmp/minihud.log` 의 `instances: … Wide View frame … junction view …` 줄, `Wide View draws now` / `the plain en2hud drawing`.

## 빌드·릴리스
- `VERSION` 이 main 에서 바뀌면 `.github/workflows/release.yml` 이 시험(가짜 vmostd: Wide View + en2_wide_off 로 en2hud 원래 시험, ARM qemu) 후
  `en2wv-V<버전>` 프리릴리스를 만듦.
- 로컬: `en2wv/build.sh <설치앱 체크아웃(+patch/ upstream/ tools/nbt-aahud)> <cerary> <carplay-hud-wide-view> <dist> [버전] [native]`

## 라이선스
nbtevo-carplay-advanced (st1ng), cerary hud_bridge, Wide View 모두 PolyForm Noncommercial 1.0.0 — 무료·출처 표기, 판매 금지.
