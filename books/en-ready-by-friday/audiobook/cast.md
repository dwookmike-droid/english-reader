# 배역표 — Ready by Friday 오디오북 (초안, 2026-11-14)

> 오디오북 하위 세션 작성. Mike 확인 전. 목소리를 고르면 이 문서의 ★를 고치고 `cast.tsv`(생성 스크립트용)를 만든다.
> 방식(Mike 11-14): 배역마다 **Gemini TTS로 한 번에 길게 뽑은 샘플** → 그 샘플로 Voicebox/로컬 복제 엔진에서 장 음성.
> 샘플 대본: [`voicebox/scripts.txt`](voicebox/scripts.txt). 생성 계획·비용: [`SAMPLES_PLAN.md`](SAMPLES_PLAN.md).

## 원칙

1. **샘플 프롬프트의 인물 설명은 나이·출신·말 속도만.** 연기 형용사(lively, theatrical, cheerful…)를 쓰면 Gemini 2.5가 과장해서 연기했다(그라시아 11-07, 11-09). 감정은 대본 글 자체와 줄별 짧은 지시로 낸다.
2. **억양은 가볍게.** 이민자 영어(삼촌, 로사)와 지수의 한국식 영어는 놀림거리가 아니다. 프롬프트는 "light accent", "natural"로 쓰고, 문법이 틀린 말(삼촌의 "She help me.")은 대본 글로 드러낸다. 소리로 과장하지 않는다.
3. **서술과 지수 영어 대사는 같은 사람.** 같은 Gemini 목소리로 샘플 두 개(한국어 서술용, 영어 대사용)를 만든다. 그라시아(서술=윤하)와 같다.
4. **그라시아 윤하와 다른 목소리.** 22장 엽서 카메오가 있어 두 주인공이 같은 소리면 헷갈린다. 그라시아 Gemini판 윤하는 Achernar였으므로 지수 후보에서 뺀다.
5. **한 사람 목소리가 아닌 소리**(안내 방송, 여럿이 함께 하는 말)는 복제 대상에서 따로 다룬다(아래 '묶지 않는 소리').

## 우선순위 (등장 빈도)

원고는 1장뿐이라, 1장 글자 수와 PLAN.md 장별 지도의 등장 장 수로 정했다.

| 순위 | 원고 이름 | 인물 | 1장 대사(글자) | 장별 지도상 비중 | 샘플 길이 목표 |
|---|---|---|---|---|---|
| 1 | `narr` | 지수 서술 (한국어) | 서술 약 8,000자 | 30장 전부, 책 분량 대부분 | 약 3.8분 |
| 2 | `jisu` | 지수 영어 대사 | 123 | 30장 전부. 1부 짧은 말 → 5부 협상 | 약 3.9분 |
| 3 | `uncle` | 외삼촌 한명수 / Andy | 141 | 거의 전 장. 21장 싸움, 23장 고백 | 약 2.4분 (영어+한국어) |
| 4 | `rosa` | 로사 | — | 2·5·13·16·19·29장 등, 1부부터 상주 | 약 2.4분 |
| 5 | `valeria` | 발레리아 (10세) | — | 2·5·6·16·29장 등 | 약 2.3분 |
| 6 | `marcus` | 마커스 | — | 6·11·20·22·29장 | 약 2.3분 |
| 7 | `ruth` | 루스 (84세) | — | 6·7·18·23·29장 | 약 2.3분 |
| 8 | `kevin` | 케빈 조 | — | 15·25·26·28·29·30장 | 약 2.3분 |
| 9 | `officer` | 입국심사관 | 153 | 1장 | 약 0.5분 |
| 10 | `woman` | Jamaica 역 승강장 여자 | 52 | 1장 | 약 0.5분 |
| 11 | `customer` | 빨간 원피스 손님 | 67 | 1장 (뒤 장 손님은 아래 단역 묶음) | 약 0.5분 |
| 12 | `staff` | 입국장 안내 직원 | 33 | 1장 | 약 0.5분 |
| 13 | `announcement` | 7호선 안내 방송 | 75 | 1장, 7호선 장면마다 | 약 0.5분 |
| 뒤로 | `extra_m1`·`extra_m2`·`extra_f1`·`extra_f2` | 이름 없는 손님들 | — | 2장 이후 카운터 손님, 8장 항의 손님 등 | 각 약 1분 |
| 뒤로 | `russo` 등 | 이름 있는 단역(러소 씨 3·4장, 양복 두 사람 9장 …) | — | 해당 장 원고가 나오면 | 각 약 1분 |
| 뒤로 | `mom` | 엄마 한명숙 (한국어, 대구) | 1장 따옴표 속 한국어 | 전화 장면이 생기면 | 약 1.5분 |

- 1차 생성은 1~13번(13회). 단역 묶음·이름 있는 단역·엄마는 해당 원고가 나온 뒤.
- 1장 따옴표 속 한국어 말(엄마, 삼촌의 "왔냐.")은 그라시아처럼 **서술 목소리로 읽는다**가 기본안. 삼촌 한국어를 삼촌 목소리로 할지는 Mike 결정(아래).

## 배역별 후보 (Gemini TTS 기본 목소리)

목소리 성격은 Google 문서의 한 낱말 설명(Firm, Smooth …)과 그라시아 1–9장 Gemini판에서 들은 것 기준이다. 고르기 전에 AI Studio 미리듣기(무료)로 확인하는 것을 권한다.

### 1·2. 지수 — `narr`(한국어 서술), `jisu`(영어 대사)
34세, 서울 성수동 빈티지 가게를 하던 사람. 속말은 빠르고 날카롭고 웃기다. 영어는 A2, 짧고 조심스럽다.
- ★ **Despina** (Smooth) — 30대 여성으로 들리는 결이 매끄럽고 너무 어리지 않다. 한국어 서술 장시간에 피로가 적다.
- **Kore** (Firm) — 단단하고 또렷하다. 지수의 날 선 속말에 맞지만 길게 들으면 딱딱할 수 있다. 그라시아판에서 엄마·과일가게에 썼다.
- **Aoede** (Breezy) — 가볍고 경쾌하다. 웃긴 대목은 살지만 21장 싸움, 23장 같은 무거운 장면에서 가벼울 수 있다.
- 프롬프트: `Jisu, a Korean woman in her mid-thirties from Seoul, telling her own story in Korean; natural pace` / 영어: `the same Korean woman speaking English as a learner: careful, a light Korean accent, short sentences`.

### 3. 외삼촌 — `uncle`
67세, 1986년 이민. 30년 가게 영어(빠르고 정확하지만 문법은 제멋대로), 한국어는 짧고 무뚝뚝하다.
- ★ **Algenib** (Gravelly) — 거친 결이 60대 남성, 담배·증기 가게 사람에 맞다. 그라시아판 택시기사.
- **Schedar** (Even) — 고르고 담담하다. 무뚝뚝함은 살지만 나이가 덜 들릴 수 있다.
- **Charon** (Informative) — 낮고 사무적이다. 심사관 후보와 겹치므로 한쪽만 쓴다.
- 프롬프트: `a Korean man in his late sixties who has run a dry cleaner in Queens for thirty years; quick, practical English with a light Korean accent; his Korean is short and blunt`.
- 샘플은 영어와 한국어를 한 요청에 담는다(영어 부분 → 대사 엔진 기준 녹음, 한국어 부분 → 한국어 엔진 기준 녹음).

### 4. 로사 — `rosa`
59세, 에콰도르 쿠엥카 출신. 일 영어에 스페인어가 섞인다(mija, mira, ay). 바쁘면 명령문만.
- ★ **Gacrux** (Mature) — 50~60대 여성의 무게. 그라시아판에서 몬세(70대)에 써서 나이 든 여성 결이 확인됐다.
- **Sulafat** (Warm) — 따뜻하다. 명령조의 짧고 빠른 말에서는 부드러울 수 있다.
- **Pulcherrima** (Forward) — 앞으로 나오는 목소리. 바쁜 뒷방 반장 느낌. 나이가 덜 들릴 수 있다.
- 프롬프트: `a woman in her late fifties from Cuenca, Ecuador, who has lived in New York for twenty years; working English with a light Ecuadorian Spanish accent, Spanish words pronounced natively; brisk`.

### 5. 발레리아 — `valeria`
10세, 뉴욕에서 태어난 아이. 빠르고 요즘 말이 많다. 스페인어도 한다.
- ★ **Leda** (Youthful) — 가장 어리게 들린다. 그라시아판 소피아·배낭여행자.
- **Laomedeia** (Upbeat) — 밝고 빠르다. 그라시아판 발레(20대).
- **Zephyr** (Bright) — 밝다. 어른 여성으로 들릴 가능성이 셋 중 가장 크다.
- 한계: Gemini 기본 목소리에는 아이 목소리가 없다. 어른 목소리를 젊게 내는 것이라 10세로는 안 들릴 수 있다. 샘플을 듣고 안 되면 Mike 결정(아래).
- 프롬프트: `Valeria, a ten-year-old girl born in Queens; fast New York kid's English, native Spanish when she switches`.

### 6. 마커스 — `marcus`
36세, 퀸스 자메이카 출생 사서. 빠른 뉴욕 말, 줄임과 연음, 무표정한 농담. 지수에게는 한 번 더 천천히 말해 준다.
- ★ **Zubenelgenubi** (Casual) — 편하고 빠른 말에 맞다. 그라시아판 파우.
- **Umbriel** (Easy-going) — 느긋하다. 무표정 농담에 맞고, 빠른 말은 덜 산다.
- **Achird** (Friendly) — 친근하다. 사서다운 다정함. 그라시아판 루카.
- 프롬프트: `Marcus, a librarian in his mid-thirties born in Jamaica, Queens; fast, relaxed New York English; dry humor, never loud`.

### 7. 루스 — `ruth`
84세, 은퇴한 고등학교 영어 교사. 또박또박한 옛날 뉴욕 영어. 문법을 고친다. 지수를 dear라고 부른다.
- ★ **Vindemiatrix** (Gentle) — 그라시아판 시장 할머니. 나이 든 결과 느린 또박또박함.
- **Erinome** (Clear) — 맑고 정확하다. 교사다운 발음. 나이는 덜 들릴 수 있다.
- **Gacrux** (Mature) — 로사가 Gacrux가 아니면 루스 1순위로 올린다. 둘이 같은 목소리면 안 된다.
- 프롬프트: `Ruth, a woman in her mid-eighties, a retired high school English teacher who has lived in Queens all her life; precise older New York English; unhurried`.

### 8. 케빈 — `kevin`
41세, 뉴저지 포트리 출생 한인 2세, 맨해튼 부동산 회사. 매끄러운 회사 영어. 한국어를 거의 못한다(25장, 29장에서 한국어 몇 마디를 서툴게).
- ★ **Algieba** (Smooth) — 매끄럽고 정돈됐다. 회사 말에 맞다.
- **Iapetus** (Clear) — 또렷하다. 차갑지 않게 들린다(악역이 아니다).
- **Sadaltager** (Knowledgeable) — 차분한 설명조. 회의실 장면에 맞다.
- 프롬프트: `Kevin, a Korean American man in his early forties from New Jersey who works at a Manhattan real estate firm; smooth, polished American English; any Korean words are slow and unsure`.

### 9~13. 1장 단역
| 원고 이름 | 인물 | ★ 1순위 | 다른 후보 | 프롬프트 요지 |
|---|---|---|---|---|
| `officer` | 입국심사관, 머리 희끗한 남자. 빠른 일상 질문, 마지막에 웃음 | **Charon** (Informative) | Rasalgethi (Informative), Alnilam (Firm) | `a U.S. passport officer in his fifties; quick, routine New York English` |
| `woman` | Jamaica 역 승강장, 지수 또래, 헤드폰 | **Callirrhoe** (Easy-going) | Autonoe (Bright) | `a woman in her thirties commuting in Queens; casual, kind, quick` |
| `customer` | 키 큰 중년 단골 손님 | **Pulcherrima** (Forward) | Aoede (Breezy) | `a regular customer in her fifties from Queens; friendly, ordinary pace` |
| `staff` | 입국장 파란 조끼 직원 | **Autonoe** (Bright) | Kore (Firm) | `an airport staff member directing lines; brief, brisk` |
| `announcement` | 7호선 녹음 안내 방송 | **Alnilam** (Firm) | Iapetus (Clear) | `a recorded New York subway announcement; neutral, clear` |

- 로사·루스·손님이 겹치지 않게: Gacrux(로사)·Vindemiatrix(루스)·Pulcherrima(손님). 로사를 Pulcherrima로 하면 손님은 Aoede.
- 심사관을 Charon으로 하면 삼촌 후보에서 Charon은 뺀다.

### 뒤로 미루는 단역 묶음
- `extra_m1`(40대, Schedar), `extra_m2`(20~30대, Puck), `extra_f1`(30~40대, Kore 또는 Aoede), `extra_f2`(60대, Sulafat). 2장부터 나오는 이름 없는 손님에게 돌려 쓴다. 원고에서 `@customer2` 같은 이름을 쓰면 `cast.tsv`에서 이 묶음 중 하나로 연결한다.
- `mom`: 대구 출신 60대 여성, 한국어. 전화 장면이 원고에 생기면 만든다.

## 묶지 않는 소리
- **안내 방송(`announcement`):** 한 사람 목소리라 샘플은 만든다. 장 음성에서는 생성 뒤 전화 대역 필터(ffmpeg bandpass)를 걸어 스피커 소리처럼 만든다(안).
- **여럿이 함께 하는 말:** 29장 건배·새해 인사 등. 그라시아 `CROWD`처럼 그 자리 인물 서넛을 따로 만들어 겹친다.
- **@letter 블록:** 1장 메모(한글 받아적기 + 영어)는 지수 서술 목소리. 한글 '웨얼야커민프럼'은 한국어 엔진, 오른쪽 영어는 영어로 읽는다(아래 ch01.tsv 표기 후보 참고). 25장 조원석 편지(한국어)는 지수가 읽는 것으로 안.
- **@note '오늘의 표현':** 그라시아는 읽지 않는 쪽을 권했다. 이 책은 학습용이라 장 끝에 지수 목소리로 읽을지 Mike 결정(아래).

## Mike 결정 필요
1. 배역별 목소리 고르기(★ 그대로 / 바꿈). AI Studio 미리듣기로 고르거나, 후보마다 20초 시험 샘플을 만들어 듣고 고르기(비용은 SAMPLES_PLAN.md).
2. 삼촌의 한국어 대사(따옴표 속 "왔냐." 등)를 서술 목소리로 읽을지, 삼촌 목소리로 읽을지.
3. 발레리아 목소리가 아이로 들리지 않을 때: (가) 그대로 젊은 여성 목소리 (나) 생성 뒤 음높이 올리기 (다) 다른 엔진.
4. 장 끝 '오늘의 표현'(@note)을 오디오북에서 읽을지.
