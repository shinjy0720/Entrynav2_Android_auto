# EntryNav2 Android Auto (MINI 커스텀)

BMW/MINI **EntryNav2**(EntryEVO, 리눅스)용 Android Auto 관련 릴리스를 모아 두는 레포입니다.
설치는 **MINI Custom App Installer** 앱이 이 레포의 릴리스를 받아서 합니다.

| 릴리스 태그 | 내용 | 앱 탭 |
|---|---|---|
| `en2aa-<버전>` | [Jiraiya43/EntryNav2-Android-Auto](https://github.com/Jiraiya43/EntryNav2-Android-Auto) 공식 설치 아카이브에 **iDrive 한국어 메뉴**를 넣어 다시 묶은 것 (실행 파일은 원본 그대로) | EntryNav2 AA |
| `aahud-<sha>` | Android Auto 길안내를 윈드실드 HUD 로 보내는 브리지(자작 shim + cerary 렌더러 동봉) | EntryNav2 Android Auto HUD |

## 버전

| 우리 버전 | 원본 | 바뀐 것 |
|---|---|---|
| en2aa-1.0.0 | v1.1.0 | iDrive 메뉴 한국어(ko-KR, ko) 추가 |
| en2aa-1.0.1 | v1.1.0 | 원작자 계기판·HUD 길안내 끔(설치 때 `kombi-off`) — HUD 는 EntryNav2 Wide View 가 그림 |

## 만드는 법

- `en2aa`: Actions → **Repack EntryNav2 Android Auto (Korean)** → `version`(우리 버전), `tag`(원본 태그, 비우면 최신 정식).
  `tools/en2aa/repack_ko.py` 가 원본 SHA-256·MD5SUMS 를 확인하고 `EntryAad_ALL_Texts.zip` 에 한국어를 더한 뒤 MD5SUMS 를 다시 만듭니다.
  바뀐 텍스트와 맞지 않는 개발자 서명(UPDATE/UPDATE.sig)은 빼므로 **USB 스틱 업데이트용이 아니라 설치 앱 전용**입니다.
- `aahud`: Actions → **Build Android Auto HUD (EntryNav2)**.

## 라이선스

- EntryNav2 Android Auto: Required Notice: Copyright (c) 2026 Jiraiya43 - EntryNav2 Android Auto
  (https://github.com/Jiraiya43/EntryNav2-Android-Auto) — PolyForm Noncommercial 1.0.0. 무료, 판매 금지.
- cerary 렌더러(hud_bridge): PolyForm Noncommercial. OEM libvmost* 는 재배포하지 않습니다.
- `tools/aahud`, `tools/en2aa` 는 MINI 커스텀 자작.
