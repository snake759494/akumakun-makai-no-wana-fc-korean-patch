# 악마군 마계의 함정 (FC) 비공식 한글패치

패미컴 일본판 **悪魔くん 魔界の罠 (악마군 마계의 함정)** 비공식 한국어 패치입니다. 이 저장소에는 제작 도구와 기술 문서만 있고, 패치 파일(xdelta)은 [Releases](../../releases)에서 받을 수 있습니다. 게임 원본·일본어 원문·번역 대본은 포함하지 않습니다.

![타이틀](docs/images/01_title.png)

## 게임 소개

『악마군 마계의 함정』은 반다이가 1990년에 패밀리 컴퓨터로 낸 RPG입니다. 미즈키 시게루 원작, 도에이 애니메이션 TV판 『악마군』을 바탕으로 합니다. 유대의 예언에 나오는 소년 「악마군」이 되어 마계에서 악마를 불러내고, 동료(사도)와 함께 지상에서 일어나는 이상한 사건을 해결합니다. 전투에서는 마법진으로 악마를 소환하고, 동료를 불러내 함께 싸웁니다.

## 적용 방법
1. 아래 해시와 일치하는 **원본 롬** 을 준비합니다.
   - PowerShell: `Get-FileHash -Algorithm MD5 -LiteralPath '.\Akuma-kun - Makai no Wana (Japan).nes'`
2. xdeltaUI 같은 도구로 xdelta를 적용합니다. (Patch = xdelta, Source File = 원본 롬, Output File = 새 파일명)
   - 명령줄:
     ```
     xdelta3 -d -s "Akuma-kun - Makai no Wana (Japan).nes" Akumakun_Makai_no_Wana_KO_v1.4.xdelta "Akuma-kun - Makai no Wana (Korean).nes"
     ```
3. 만들어진 `.nes` 를 **MMC5(매퍼 5)를 지원하는** 에뮬레이터(Mesen, BizHawk, FCEUX, puNES 등)에서 실행합니다. (매퍼 16 → MMC5로 바꾸고 롬이 512KB로 늘어납니다.)

| 항목 | 값 |
| --- | --- |
| 원본 롬 크기 | 262,160 바이트 (헤더 포함) |
| 원본 롬 MD5 | `3e9e113ef095cce3864c6a6c9876ff03` |
| 원본 롬 SHA-1 | `560a4e4cd2aa15e7526d581f3eb5a5f9be64f22e` |
| xdelta 크기 | 31,506 바이트 |
| xdelta SHA-256 | `42239c46be4c219bf3b5251c9d8d01f584ba0f19458e693909a7bda90c2e1fbd` |
| 결과 롬 크기 | 524,304 바이트 |
| 결과 롬 MD5 | `ca33fa18b5ecfc01428ecd1b2fdbc08c` |
| 결과 롬 SHA-256 | `a3349b5474230ec33cb8845e774dfc3c0a6278800a8ab58fa81cc1d160bb549b` |

## 주의
- 원본이나 **이전 패치 버전**에서 만든 **상태저장(세이브 스테이트)** 은 불러오지 마세요. 매퍼와 코드 배치가 달라 멈추거나 화면이 깨집니다.
- 일부 실기 호환 카트리지(MMC5 미지원)에서는 동작하지 않습니다.
- xdelta는 압축하지 않은 형식입니다.

## 한글화 내용
- 인트로·마을·마계·전투 대사 등 **게임 안 대사 전체** (483쪽)
- 전투 커맨드(싸운다·아이템·상태·마법진·도망·명령), 마법·아이템·악마·동료 이름, 상점·실험·사전 화면
- 사전 화면의 「다음·이전·끝내기·목차로」 그림 글자
- 타이틀 로고 아래 한글 부제 「악마군 마계의 함정」 (스프라이트 자막, 로고를 가리지 않음)
- 글꼴: 갈무리11(본문 16×16, 원본 가나 기준선·크기 측정 맞춤), 갈무리9·11(반각), 갈무리7(작은 글자·부제)

## 그대로 둔 것
- 타이틀 로고 본체(悪魔くん 魔界の罠), 저작권 표시, 영문 그래픽(START·CONTINUE·L·G·EX·CP 등)

## 검증 범위
BizHawk에서 오프닝·타이틀, 인트로 대사, 월드맵·상태 화면, 전투(커맨드·마법·소환·아이템), 상점·실험 가게, 사전을 확인했습니다. 원본과 픽셀 단위로 비교해 화면 분할 위치도 맞췄습니다. 병원·골동품점, 후반 던전과 엔딩은 직접 확인하지 못했습니다. 문제를 발견하면 Issues에 알려 주세요.

## 스크린샷
| | |
| --- | --- |
| ![인트로](docs/images/02_intro.png) | ![월드맵](docs/images/03_map.png) |
| ![상태](docs/images/04_status.png) | ![전투 메뉴](docs/images/05_battle_menu.png) |
| ![전투](docs/images/06_battle.png) | ![마법진 마법](docs/images/07_magic_list.png) |
| ![소환 주문](docs/images/08_summon.png) | |

## 문서
- [CHANGELOG.md](CHANGELOG.md) — 변경 기록
- [docs/TECHNICAL.md](docs/TECHNICAL.md) — 구조와 한글화 방법
- [docs/BUILD.md](docs/BUILD.md) — 직접 빌드하는 방법
- [docs/FONT_CREDITS.md](docs/FONT_CREDITS.md) — 글꼴
- [RIGHTS.md](RIGHTS.md) — 권리 및 외부 자료
