**한국어** · [English](README.en.md)

# EntryNav2 CarPlay HUD Wide View

CarPlay HUD Wide View(NBT EVO용, [carplay-hud-wide-view](https://github.com/shinjy0720/carplay-hud-wide-view))를 **EntryNav2(MINI F5x)** HUD 에 옮긴 것.
CarPlay 길안내를 HUD 교차로 칸(250×116)에 **한 장의 그림**으로 그립니다: 화살표, 거리, 도로명, 도착시간·남은 거리, 차선, 회전 직전 깜빡임.

- **지금 버전: 1.1.6** (바탕 Wide View `v1.1.31`, 기본 패키지 cerary `v0.15.8`) · 태그 `en2wv-V<버전>`
- 설치: [MINI Custom App Installer](https://github.com/shinjy0720/MINI-Custom-App-Installer) → EntryNav2 → **EntryNav2 CarPlay HUD** 탭 → Wide View.
  **이것 하나만 설치하면 됩니다** — 1.1.2부터 기본 패키지(CarPlay 연결·서비스, cerary 원작 그대로 빌드)가 같이 들어 있어, 없거나 버전이 다르면 앱이 먼저 깝니다.
- 실차 확인 전인 부분이 있습니다(아래 "모르는 것").

## 보여 주는 것

NBT Evo 판(CP Wide View)과 같은 그림입니다. 상황별 그림(CP 레포 시뮬레이터):

- **화살표 글로우**(바탕 1.0.31~): 남은 거리별 테두리 색(파랑 → 연두 → 주황 → 진주황 → 빨강), 기본 켜짐. 켜져 있으면 턴 직전 초록 깜빡임은 안 나옵니다. 메뉴 '경로 안내중 › 상단 표시 › 화살표 글로우'로 끕니다(파일 `hud_glow_off`)
- 구간단속: 위쪽 전체에 큰 표지·구간 평균·남은 구간, 차선은 다음 턴 줄 자리
- 교차로 그림(터널·지하차도·고가·대교·톨게이트, 바탕 1.1.27~), 갈림 화살표(1.1.30~), 차로 8개까지(티맵이 강조한 방향 포함, 1.1.29~), 긴 도로명 16 px 흐름
- 과속카메라(차 GPS + cameras.bin, 아래. NBT 판의 앱 화면 읽기는 엔트리내비엔 아직 없음 — 설치 앱 '화면 캡처 시험'으로 조사 중)
- 안심주행(`hud_en2_idle`): 카메라·구간 크게, 곡·차 그림, 계절 테마

![상황별 그림](https://raw.githubusercontent.com/shinjy0720/Carplay-Hud-Wide-View/main/docs/images/wideview-0.2-situations.png)

## 과속카메라 (차 GPS, 0.1.0-beta.8~)
- 차 GPS 를 `/dev/shm/Shm_GnsssvGpsInfo` 에서 읽기만 합니다(두 번 읽어 같을 때만, 5초 지나면 무효). payload 의 `cameras.bin` 으로 카메라·구간단속을 그림.
- 길안내 중과 `hud_en2_idle`(경로 없을 때 화면) 켰을 때 보입니다. GPS 가 없는 차는 카메라가 안 뜹니다.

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

## iDrive 메뉴 'CP HUD 고급설정' (0.1.0-beta.3~, 시험)
- NBT Evo CarPlay HUD Wide View 와 같은 줄을 EntryNav2 iDrive 에서 바로 바꾸는 HMI 플러그인 `MiniHudMenu`(`en2wv/menu/`, 우리 코드).
  - CP HUD 고급설정: CarPlay 길안내 HUD에 표시 · Wide View (HUD) › · 차종·HUD 종류 › · HUD 디버그 로그
  - Wide View (HUD) (0.1.0-beta.4, NBT Evo Wide View 0.2.0-beta.64 처럼): Wide View 화면(`en2_wide_off`) · 과속·구간단속 카메라
    (`hud_adas`, 안내·안심 공통) · 곡 5초 (공통) · 앨범 아트 · 긴 글 흐르기 · 경로 안내중 › · 안심 주행중 ›
    - 경로 안내중 › 상단 표시: 차로 안내 · 도착시간·남은거리 · 화살표 글로우 · 턴 직전 깜빡임(글로우 끌 때만) · 과속 때 주황 화살표 · 카메라 경고 때 양보
    - 경로 안내중 › 하단 표시: 다음 턴(`hud_next_off`, Wide View 0.2.0-beta.65)
    - 안심 주행중 › 상단 표시: 차 움직이기 · 가운데 화면(`wideview_car`: 지금 곡(항상)·바뀔 때만·비우기·F56·F55·F57·F54·F60)
    - 안심 주행중 › 하단 표시: 동·도로·주행시간
  - 차종(`hud_car`)
  - 줄마다 `/var/local/data/minihud` 의 설정 파일 하나(앱 설정과 같은 파일). NBT 전용 줄(공조·회전수·기어·계기판·진단)은 없음.
- 설치: 앱 'EntryNav2 CarPlay HUD' 탭 ③ '메뉴 켜기 (커넥티드 / 미디어)' → `/opt/hmi/data/ro/Plugins/MiniHudMenu` + 재부팅. '메뉴 끄기' 로 지움.
  - 자리: 커넥티드 = NBT Evo 와 같은 insertStateID 50 / focus 7514, 미디어 = entry-aad 의 20 / 2270. 커넥티드에 안 보이면 미디어로.
- 안전장치: 플러그인이 60초를 못 넘기고 3번 연속 시작되면 줄을 등록하지 않음(`menu_starts`). 로그 `/tmp/minihud-menu.log`.
- 시험(CI): `en2wv/menu/test/test_menu.py` — 가짜 PluginApp 으로 vtable 22번 onInit, 줄 누르기·파일·틱, 라디오, 안전장치, XML 참조 검사.
  빌드 `en2wv/menu/build_menu.sh <out>` (zig, glibc 2.15 ARMv7, C++ 런타임 없음, 프레임워크는 빈 대역 라이브러리로 링크).

## 모르는 것 (실차 전)
- iDrive 메뉴: EntryEVO HMI 가 커넥티드 자리(50 / 7514)를 받는지, 플러그인을 읽는지(entry-aad 와 같은 프레임워크라 예상).

- EntryNav2 HUD 가 `TopFrame3`, `1./2.JunctionView` 이름으로 인스턴스를 주는지(NBT MINI HUD 에는 그 칸이 있음: 0x10, 0x13/0x14 250×116).
- C05 비트맵(0x83)을 EntryNav2 가 같은 OpType 으로 받는지.
- 로그: `/tmp/minihud.log` 의 `instances: … Wide View frame … junction view …` 줄, `Wide View draws now` / `the plain en2hud drawing`.

## 빌드·릴리스
- `VERSION` 이 main 에서 바뀌면 `.github/workflows/release.yml` 이 시험(가짜 vmostd: Wide View + en2_wide_off 로 en2hud 원래 시험, ARM qemu) 후
  `en2wv-V<버전>` 프리릴리스를 만듦.
- 로컬: `en2wv/build.sh <설치앱 체크아웃(+patch/ upstream/ tools/nbt-aahud)> <cerary> <carplay-hud-wide-view> <dist> [버전] [native]`

## 라이선스
nbtevo-carplay-advanced (st1ng), cerary hud_bridge, Wide View 모두 PolyForm Noncommercial 1.0.0 — 무료·출처 표기, 판매 금지.
