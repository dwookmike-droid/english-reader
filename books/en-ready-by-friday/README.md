# Ready by Friday · 금요일까지 됩니다

한국어로 시작해 영어로 끝나는 영어 학습 소설. 서른네 살 김지수가 손목이 부러진 외삼촌 한명수(Andy)를 대신해 퀸스 서니사이드의 세탁소 Han's Cleaners 카운터에 서면서, 1999년부터 걸려 있는 회색 코트 No. 4417의 주인과 가게 임대 문제를 풀어 간다. 2027년 10월 21일부터 2028년 2월 4일까지, 지수 1인칭 과거형.

서술 속 영어 비율이 부마다 올라간다(1부 5~10% → 5부 약 50%). 지수의 생각이 영어로 바뀌어 가는 모습으로 늘린다.

## 구성 (5부 × 6장)

| 부 | 장 | 제목 |
|---|---|---|
| 1부 Drop-off — 도착 | 1~6 | Welcome Home · Ticket, Please · Check the Pockets · The Ring · Steam · Trick or Treat |
| 2부 Pressing — 일이 손에 붙는다 | 7~12 | Lessons · It Shrank · Two Navy Suits · Grand Central · Library Card · Notice |
| 3부 Alterations — 옛날 이야기 | 13~18 | Take It In · The Wedding · Kevin · Thanksgiving · The Lining · Ruth Remembers |
| 4부 Rush Order — 대목, 다툼 | 19~24 | Holiday Rush · Archives · First Snow · Postcard · Friday, 12/24 · New Year's Eve |
| 5부 Pick-up — 돌려주기 | 25~30 | Translation · Numbers · Flushing · The Meeting · Lunar New Year · Ready by Friday |

## 파일

| 파일 | 내용 |
|---|---|
| `src/ch01.txt`~`ch30.txt` | 원고 |
| `PLAN.md` | 설계도: 원칙, 부별 언어 비율, 장별 지도(날짜·장소·이야기), 사실 확인 |
| `CHARACTERS.md` | 인물·말투·설정, 지어낸 곳과 실제 장소 |
| `CONTINUITY.md` | 장마다 생긴 사실(날짜, 티켓 번호, 손님), 1999년 시간표, 편지 전문, 열린 실마리, 시즌 2로 넘기는 것 |
| `REVIEW.md` | 장별 검수 기록과 반영 여부, 끝에 전체 일관성 점검 |
| `DRAFTING_GUIDE.md` | 집필·검수 지침(형식, 언어 수준, 소리 규칙, 금지) |
| `tools/check.py` | 원고 기계 점검: `python3 tools/check.py src/ch*.txt` (서술 영어 비율, 대사 형식, 블록 짝, 대사 속 숫자, 말줄임·들리는 말 수) |
| `audiobook/` | 오디오북 시험용 도구·배역·샘플 계획(본 제작 전) |

## 원고 표기

- 첫 줄 `# N | English Title | 한글 뜻`, 장면 구분 `##`
- 대사 `@화자 —English line :: 우리말 뜻` (화자는 소문자 영문 id: jisu, uncle, rosa, valeria, ruth, marcus, kevin …). 1~24장은 모든 대사에 뜻, 25~30장은 어려운 대사에만.
- 삼촌이 지수에게 하는 한국어는 서술 속 “ ” 인용.
- 블록 `@letter` / `@address` / `@note` … `@end`. 장 끝 `@note`는 오늘의 표현, 7장부터 그 앞에 지수의 영어 메모(`@letter`).
- 들리는 대로 쓴 말 `{Lemme see|Let me see}`: 1~12장 장마다 몇 개, 13~24장은 처음 나온 것만, 25~30장은 없음.
- 대사 속 숫자는 글로 쓴다(오디오북 소리 규칙).

## 상태 (2026-12-15)

- 1~30장 초고·장별 검수·전체 일관성 점검 완료.
- 오디오북 미제작(음성 생성은 Mike 승인 뒤).
