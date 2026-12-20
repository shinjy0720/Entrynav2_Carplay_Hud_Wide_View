# base/ — EntryNav2 Wide View 빌드 바탕 (12/20, 설치 앱 레포에서 옮김)

빌드(.github/workflows/release.yml)가 이 폴더 + Carplay_Hud_Custom(patch/, upstream/) + AA_HUD_CUSTOM(tools/nbt-aahud) +
CarPlay Wide View(tools/adas)를 한 폴더(installer/)로 모아 씁니다. 설치 앱 레포(MINI-Custom-App-Installer)는 받지 않습니다.

- tools/en2hud: EntryNav2 HUD 전송부(build-en2hud.sh, 시험 test/)
- tools/cphud: vmost 빈 라이브러리(vmost_stub.c)
- tools/qa/hud-target-test.py: 패치 체인 대상 시험
- tools/hudfont, tools/offart, tools/usb, tools/art_pf: 패치 체인(patch/*.py)이 읽는 글꼴·그림·USB 스크립트
  (art_pf: PirouetteFlip 그림, PolyForm Noncommercial 1.0.0 — tools/art_pf/README.md)
