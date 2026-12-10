# 직접 빌드하기

## 준비물
- 원본 롬 (README의 해시와 일치): `Akuma-kun - Makai no Wana (Japan).nes` → `work/orig.nes` 로 복사
- Python 3.12 이상, `pip install pillow`
- 글꼴: `docs/FONT_CREDITS.md` 참고 (`work/galmuri/Galmuri11.ttf`, `Galmuri9.ttf`, `Galmuri7.ttf`)
- 번역 대본 `work/ko.txt`, `work/names_ko.txt` (저장소 미포함, 추출한 쪽 순서와 같은 줄 형식)

## 순서
1. `tools/*` 를 `work/` 에 복사합니다. (스크립트는 `Y:/` 경로를 씁니다. `subst Y: <work 폴더>` 로 맞추세요.)
2. 문자열 추출: `python extract.py`, `python extract_names.py` → `pages_jp.json`, `names_jp.json`
3. 번역 대본을 같은 순서로 작성
4. 빌드: `python build.py Y:/t2.nes`
5. xdelta: `xdelta3 -e -0 -s 원본.nes t2.nes 패치.xdelta`

## 검수 도구
- `play.sh` / `go.sh` / `start.sh` + `drv.lua` — BizHawk(EmuHawk) Lua 조작 스크립트(버튼 입력·스크린샷·상태저장·메모리 덤프)
- `dis6502.py` — 6502 역어셈블, `chr.py` — CHR 덤프
