# 책 제작 폴더

이 저장소(english-reader)에서 여러 언어의 교재·소설을 만든다. 책 하나 = `books/<언어코드>-<책이름>/` 한 폴더.
웹 리더(`es.html` 등)와 공용 음성(`audio/`)은 GitHub Pages 주소가 바뀌지 않도록 저장소 맨 위에 둔다.

| 폴더 | 책 | 언어 | 상태 | 주요 문서 |
|---|---|---|---|---|
| `es-la-llave-de-gracia/` | 그라시아의 열쇠 (La llave de Gracia) | 스페인어 | 책 PDF·EPUB 완료, 오디오북 1–30장 완성(11-15), 매주 월요일 발행 중 | HANDOFF.md, AUDIOBOOK.md, audiobook/VIDEO.md, audiobook/PLAYBOOK_다음책.md |
| `en-ready-by-friday/` | 금요일까지 됩니다 (Ready by Friday) | 영어 | 인물·세계 설정 초안 | CHARACTERS.md, PLAN.md |

## 규칙

- 새 책: `books/<언어코드>-<영문 짧은 이름>/` (예: `fr-...`, `ja-...`, `en-...`). 언어코드는 ISO 639-1.
- 책 폴더 안 구성은 그라시아를 기준으로 한다: `src/`(원고), `build.py`, `print/`(PDF·EPUB), `design/`, `audiobook/`.
- 웹 리더 HTML은 저장소 맨 위 `<언어코드>.html`, 음성은 `audio/<언어코드>/`.
- 여러 책이 함께 쓸 도구는 `books/_kit/`에 모은다(아직 없음. 두 번째 책을 시작할 때 그라시아에서 떼어 낸다).
- 음원·영상·이미지·캐시는 커밋하지 않는다(각 책의 `.gitignore`).
- 새 책의 오디오북은 시작 전에 `es-la-llave-de-gracia/audiobook/PLAYBOOK_다음책.md`를 먼저 읽는다(기준 녹음 → 대본 손질 → 시험 생성 → 검수 순서, 그라시아에서 배운 것).

## 옛 경로

2026-11-11 폴더 정리 전에는 그라시아가 저장소 맨 위 `spanish/`에 있었다. 옛 경로를 쓰는 스크립트·세션·문서를 위해
`spanish` → `books/es-la-llave-de-gracia` 바로가기(심볼릭 링크)를 남겨 두었다. 새 작업은 새 경로를 쓴다.

## 한 폴더에서 작업하기 (2026-12-12 정리)

- 모든 책 작업은 이 폴더(`~/Developer/english-reader`), 브랜치 `books` 하나에서 한다. 두 책의 원고·도구·음원이 모두 여기 있어 세션끼리 서로의 자료를 바로 본다.
- 세션은 일(책·역할)별로 나누되, 새 세션을 열 때 별도 작업 폴더(워크트리)를 만들지 않는다.
- 세션은 자기 책 폴더만 고친다. 두 책이 함께 쓰는 파일(`books/README.md`, `books/_kit/`, 저장소 맨 위 파일)은 허브 세션만 고친다.
- 같은 파일을 두 세션이 동시에 고치지 않는다.

옛 작업 폴더 경로도 그대로 열린다. `.claude/worktrees/` 아래 옛 이름 7개(`audiobook-0749d8`, `en-ready-by-friday`, `en-audiobook-60672f`, `en-bgm-3c246b`, `en-review-796501`, `en-video-01b494`, `higgsfield-ch01`)는 이 폴더를 가리키는 링크다. 예: `.claude/worktrees/audiobook-0749d8/books/es-la-llave-de-gracia/...` = `books/es-la-llave-de-gracia/...`. 이 링크를 지우지 않는다. 앱의 작업 폴더 정리 기능도 쓰지 않는다.
옮기기 전 작업 폴더 사본과 git 등록 정보는 `~/Developer/_books_backup_1212/`에 있다.
