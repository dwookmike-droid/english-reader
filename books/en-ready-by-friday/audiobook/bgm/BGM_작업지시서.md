# 작업지시서 (방향안): 오디오북 「Ready by Friday · 금요일까지 됩니다」 간주·배경음

작성 2026-11-14, `[en-금요일] BGM` 세션. **아직 생성하지 않았다.** 이 문서는 방향안이고, §9의 결정이 나면 확정판으로 고친다.
본보기: 그라시아 `books/es-la-llave-de-gracia/audiobook/BGM_작업지시서.md`, `bgm.tsv`, `bgm/picks.tsv`, `bgm/NIGHTLY_REPORT_bgm.md` (워크트리 `audiobook-0749d8`, 읽기만 함).

## 0. 배경
- 영어 학습 소설 30장. 한국어 1인칭 서술 + 영어 대사. 무대는 뉴욕 퀸스 서니사이드, 7호선 고가 밑 한인 세탁소. 2027년 10월 21일 ~ 2028년 2월 4일.
- 결: 일 드라마 + 가벼운 추리. 담담하고 건조하게 웃긴 톤. 그라시아(조용하고 따뜻한 성장 이야기)보다 박자가 있고 생활 소리가 많다.
- 음성은 아직 없다(오디오북 세션이 Gemini 샘플 → Voicebox로 만들 예정). 간주는 음성과 따로 만들어 조립 때 붙인다.
- 오디오북은 스포티파이·유튜브에 올린다(상업 배포). 상업 이용이 되는 음원만 쓴다.

## 1. 하지 말 것
- 생성(무료 로컬 포함)은 Mike 승인 뒤. 유료 도구는 요청 수·비용을 적어 승인받은 뒤.
- 보컬·가사, 유명 곡 흉내, 크리스마스 캐럴·하누카 노래·새해 노래 같은 기존 곡의 선율(공공 저작물 곡이라도 쓰지 않는다. 생성기가 녹음을 흉내 낼 수 있다).
- 실제 MTA 안내 방송·지하철 녹음을 받아 쓰기. 7호선 소리는 생성하거나 CC0만.
- K-Sound Library(상업 이용 금지), 유튜브 등 출처가 불분명한 곳의 음원.
- 음원 파일 커밋(용량). 커밋은 문서·tsv만, `claude/en-bgm-3c246b` 브랜치에만.

## 2. 음악 색
**한 줄로:** 고가 밑 작은 방에서 늦은 오후에 치는 업라이트 피아노와 콘트라베이스. 조금 낡았고, 서두르지만 다정하다.

| 항목 | 안 | 이유 |
|---|---|---|
| 중심 악기 | **업라이트 피아노 한 대 + 콘트라베이스(손가락 뜯기)** | 세탁소의 규칙적인 손일(다림질, 번호표)에 맞는 걷는 베이스. 피아노는 조금 낡은 아파트 피아노 소리. 그라시아의 나일론 기타와 확실히 구분된다 |
| 더하는 것 | 브러시 스네어(아주 작게, 정해진 곡만), 클라리넷 한 대(가을 곡 일부), 첼레스타·글로켄슈필(겨울 곡 일부) | 드럼은 그라시아에서 금지였다. 이 책은 박자감이 필요해 **브러시만** 허용하고 곡을 정해 둔다 |
| 금지 | 보컬, 신스, 전자 비트, 일렉 기타, 큰 오케스트라 | 극적인 영화음악이 아니다 |
| 느낌 | 가깝게 녹음, 작은 방, 건조함. 반주가 웃지 않는데 웃긴 느낌(무표정한 농담) | 지수의 서술이 날카롭고 건조하다 |
| 템포 | 일상 92–100, 수수께끼 70 안팎, 다툼·회상 58–64 | 그라시아(56–96)보다 전체가 조금 빠르다 |
| 소리 풍경(선택) | 7호선 지나가는 소리, 가게 문 위 종, 스팀 프레스 '쉭' | 1장에 모두 나온다. 음악 안에 섞지 않고 따로 만든다(§6) |

**계절 변화:** 같은 분위기 곡을 두 벌 만든다.
- `_a` = **가을판**(10–11월, 1–18장): 중음역, 조금 따뜻하고 걸음이 빠름. 클라리넷 허용.
- `_b` = **겨울판**(12–2월, 19–30장): 음이 적고 높은 음역, 숨이 보이는 공기. 첼레스타나 글로켄슈필 몇 음.
- 그라시아는 같은 분위기가 이어질 때 a·b를 번갈아 썼다. 이 책은 a·b를 계절로 쓰므로, 같은 곡이 이어서 나올 수 있다(간주가 10–12초라 괜찮다고 본다. 듣고 거슬리면 c를 더한다).
- 명절 다섯 장(핼러윈, 추수감사절, 크리스마스이브, 새해 전야, 설날)은 그 장에만 쓰는 곡을 따로 둔다.

## 3. 곡 사양 (그라시아와 같음)
| 항목 | 값 |
|---|---|
| 길이 | 간주 16초로 생성 → 곡마다 10–12초 안의 조용한 지점에서 자름. 시작 테마 30초(14초 안팎에서 자름), 끝 테마 50초 전부 |
| 끝 | 자연스럽게 잦아들 것 |
| 형식 | WAV 44.1 kHz 24비트 스테레오 |
| 음량 | 피크 −1 dBFS 이하. 조립 때 말소리보다 약 9 dB 작게 |
| 이름 | `cue` 그대로, 예) `B_shop_a.wav` |
| 후보 | 곡마다 4개. 처음 2곡만 먼저 만들어 방향 확인 → 나머지 |

## 4. 곡 목록과 프롬프트 (19곡)
공통 문장(모든 프롬프트 앞에 붙임):

> `Small acoustic duo: warm slightly worn upright piano and upright double bass played pizzicato, intimate and close-miked, small room, dry and understated with a quiet wry humor, no vocals, no synthesizers, no electric guitar, quiet audiobook interlude, an old working neighborhood in Queens, New York.`

드럼: 표에 '브러시'라고 적은 곡만 끝에 `very soft brushes on snare.`, 나머지는 `no drums.`를 붙인다.
계절: `_a`에는 `Late autumn.`, `_b`에는 `Deep winter, sparse, a few celesta notes.`를 붙인다.

| cue | 장면 유형 | BPM | 드럼 | 덧붙일 문장 |
|---|---|---|---|---|
| theme_open | 책 시작 | 88 | 브러시 | `Main theme, a simple memorable four-note motif in F major, a little hurried like a working morning, walking bass, a hint of uncertainty, ends gently.` |
| theme_close | 책 끝 | 84 | 없음 | `The same kind of simple four-note motif in F major, now settled and at home, slower, piano and bass with a soft clarinet line, slow fade.` |
| A_arrive_a | 도착·이동 (가을) | 92 | 없음 | `Arriving somewhere new, curious and a little lost, steady rhythm like an elevated train, major key with one unsure chord.` |
| A_arrive_b | 도착·이동 (겨울) | 88 | 없음 | `A new start in the cold, quietly hopeful, steady train-like rhythm, major key.` |
| B_shop_a | 가게 일상 (가을) | 100 | 브러시 | `A busy counter, small daily routine, light and wry, walking bass, short playful piano phrases, a soft clarinet answer.` |
| B_shop_b | 가게 일상 (겨울) | 96 | 브러시 | `Holiday rush at a small shop, busy but cozy, walking bass, light piano with a few bell-like notes.` |
| C_clue_a | 작은 수수께끼·단서 (가을) | 72 | 없음 | `A small mystery, something noticed in a pocket, minor key, sparse piano, plucked bass steps, stops on a question.` |
| C_clue_b | 작은 수수께끼·단서 (겨울) | 70 | 없음 | `Searching old records, quiet curiosity, minor key, sparse high piano over slow bass, unresolved ending.` |
| D_warm_a | 작은 사건 풀림 (가을) | 76 | 없음 | `A small problem quietly solved, modest satisfaction, warm major key, gentle piano, a little smile.` |
| D_warm_b | 작은 사건 풀림 (겨울) | 72 | 없음 | `Quiet warmth in winter, someone being kind without saying much, major key, gentle piano and bass.` |
| E_friction_a | 다툼·숨김 (가을) | 64 | 없음 | `Tension in the family, something being hidden, minor key, low piano chords and a dark bowed bass note, unresolved.` |
| E_friction_b | 다툼·숨김 (겨울) | 60 | 없음 | `A loud argument just ended, cold and heavy silence, minor key, sparse low piano, bowed bass drone.` |
| F_memory_a | 회상 (가을) | 60 | 없음 | `An old memory, a family long ago, tender minor key turning to major, slow piano melody with a soft clarinet.` |
| F_memory_b | 회상 (겨울) | 58 | 없음 | `A letter from someone who has passed away, restrained and tender, slow piano, bowed bass, ends in major.` |
| H_halloween | 6장 | 104 | 브러시 | `Halloween in a small neighborhood, playful and a little spooky in a funny way, minor key, pizzicato bass, light piano.` |
| H_thanksgiving | 16장 | 80 | 없음 | `Thanksgiving dinner at a crowded family table, warm and grateful, major key, piano and bass with a soft acoustic guitar.` |
| H_christmas | 23장 | 72 | 없음 | `Christmas Eve on a quiet city street, gentle and moved, an original melody not any known carol, major key, celesta and piano.` |
| H_newyear | 24장 | 88 | 브러시 | `After midnight on New Year's, a late subway ride home, hopeful decision, major key, piano and walking bass.` |
| H_lunar | 29장 | 76 | 없음 | `Lunar New Year lunch in a small shop with friends, warm and festive but quiet, major pentatonic melody on piano, bass.` |

- 테마의 '네 음 모티프'는 "Ready by Friday" 말 박자를 염두에 둔 것이다. 생성기가 정확한 선율을 지키지는 못하므로 후보 중 가장 비슷한 것을 고른다.
- H_lunar에 해금이나 가야금을 넣을지는 §9. Stable Audio가 국악기를 그럴듯하게 내는지는 확인하지 않았다.

## 5. 배치 가안 (`../bgm.tsv`)
- 장 원고가 1장뿐이라 2–30장은 `PLAN.md` 장별 지도의 줄거리로 정한 **가안**이다. 장이 나올 때마다 그 장 마지막 장면을 보고 고친다.
- 쓰는 횟수: B_shop_a 2, C_clue_a 3, D_warm_a 4, E_friction_a 3, F_memory_a 3, 나머지 1–2, 명절곡 각 1.

## 6. 1장 장면별 큐 초안
1장 원고(`src/ch01.txt`)는 `##`로 일곱 장면이다. 그라시아는 장 안에서 음악을 쓰지 않았다(장 끝 간주와 책 시작·끝 테마만). 이 책도 **기본안은 같다.** 장면 사이 효과음은 **선택안**으로 따로 적는다.

| 장면 | 원고 줄 | 내용 | 분위기 | 기본안 | 선택안 (장면 사이 1.5–3초, 말소리와 겹치지 않게) |
|---|---|---|---|---|---|
| 앞 | — | 책 시작 | | **theme_open** (14초 안팎) | 첫 1–2초에 7호선이 멀리 지나가는 소리를 깔고 테마가 들어온다 |
| 1 | 2–49 | 성수동 '지난옷' 폐업, 엄마 전화, 남색 미국 여권 | 건조한 체념, 웃김 | 음악 없음 | — |
| 2 | 50–121 | JFK 입국 심사. "Whereya comin' from?", "Welcome home."에 대답 못 함 | 당황, 쓸쓸한 웃음 | 음악 없음 | 1→2 사이: 없음(서울에서 공항으로 넘어가는 건 서술이 한다) |
| 3 | 122–163 | 삼촌 문자, AirTrain, Jamaica 역, "You good?" | 낯섦, 작은 성공 | 음악 없음 | — |
| 4 | 164–181 | LIRR → Woodside, 7호선 고가에서 본 맨해튼, 46 St 안내 방송 | 설렘, 서두름 | 음악 없음 | 4→5 사이: 7호선 문 닫히고 떠나는 소리 2초 |
| 5 | 182–257 | Queens Boulevard, Sunnyside 아치, 가게, 삼촌 "Ready by Friday.", 손님, "Nice to meet you, too." | 생활 소리, 무표정한 웃음 | 음악 없음 | 없음. 가게 문 종은 서술("문 위의 종이 울렸다")과 겹치므로 넣지 않는다 |
| 6 | 258–289 | 2층 방, 문틀의 '지수 95.3' | 조용함, 오래된 시간 | 음악 없음 | — |
| 7 | 290–끝 | 밤, 7호선 소리, 메모, 서른두 해 늦은 "Thank you." | 쓸쓸하지만 따뜻함 | 음악 없음 | 6→7 사이: 7호선 지나가며 창문 떨리는 소리 3초 |
| 끝 | — | 장 끝 | | **F_memory_a** (대안 A_arrive_a) | — |

- 장 끝 간주 자리: 마지막 대사 "Thank you." → 서술 두 줄 → 간주인지, '오늘의 표현'(@note)까지 읽은 뒤 간주인지는 오디오북 세션과 정해야 한다(§9). 유튜브 세션은 그라시아처럼 간주 동안 다음 장 제목 카드를 띄울 것으로 본다.
- 선택안의 효과음은 장마다 2–3곳 이하. 같은 7호선 소리를 책 전체에서 다시 쓴다(sfx 3–4개면 충분).

## 7. 도구 선택지와 비용
| 안 | 도구 | 비용 | 상업 이용 | 메모 |
|---|---|---|---|---|
| **A (권장)** | audio-studio-mcp(Stable Audio 3, 이 Mac 로컬). `~/Developer/audio-studio-mcp`에 이미 설치됨 | 0원 | Stability AI Community License: 연 매출 100만 달러 미만 상업 이용 가능(11-10 Mike 개인 등록·활성 확인, 그라시아 보고서 기준). 음원만 배포할 때 표시 의무 없음 | 그라시아 52후보가 json 기록상 약 8분(16:12–16:20). 이 책 19곡×4 = 76후보, 약 12–15분 예상. 효과음도 `audio_type: sfx`로 같은 도구에서 |
| B | ElevenLabs Music | 크레딧 소모(단가 확인 안 함) | 유료 요금제 조건 확인 필요 | 음성 샘플용 1만 크레딧 예산과 겹친다 |
| C | Higgsfield 오디오 생성(이 세션에 MCP 있음) | 크레딧 소모(단가 확인 안 함) | 조건 확인 필요 | 피아노 듀오 같은 작은 편성을 잘 내는지 모름 |
| D | 스톡 음원 구독(Epidemic Sound, Artlist 등) | 월·연 구독료 | 구독 중 만든 작품은 계속 쓸 수 있는지 등 조건 확인 필요 | 같은 곡을 다른 채널도 쓴다. 한 사람이 친 듯한 일관성이 어렵다 |
| E | 작곡가 의뢰 | 가장 비쌈 | 계약으로 정함 | 일관성은 가장 좋다 |

- A를 권장한다. 비용이 없고, 그라시아에서 생성 → 파형 점검 → Gemini 평가 → 고르기까지 한 번 돌아간 방식이다.
- A의 라이선스: 모델 페이지(https://huggingface.co/stabilityai/stable-audio-3-optimized) 조건이 11-10과 같은지 생성 직전에 다시 확인한다. 등록이 개인 단위라 책마다 새로 할 필요는 없을 것으로 보지만, 확인 필요.
- 생성 스크립트: 그라시아 `gen_bgm.py`(audio-studio-mcp/bgm_scripts, 저장소 밖)는 공통 문장과 곡 표가 코드에 들어 있다. PLAN.md 원칙상 그라시아 도구를 복사하지 않으므로, 공통 문장·곡 표를 tsv로 받게 고칠지 허브에 먼저 묻는다.

## 8. 그라시아에서 그대로 쓸 것 / 바꿀 것
**그대로**
- 자리: 1장 앞 시작 테마, 장 끝마다 간주, 30장 끝 끝 테마. 장 안에는 음악을 넣지 않는다(기본안).
- 조립: 마지막 말 뒤 0.8초 → 간주(들어갈 때 1초, 나갈 때 3초 페이드) → 1초 쉼. 말소리보다 약 9 dB 작게, 겹치지 않게.
- 16초로 만들고 곡마다 10–12초 안의 조용한 지점에서 자르기(그라시아 `pilot_mix.py`의 CUT 표 방식). theme_close는 자르지 않음.
- 사양(WAV 44.1/24, 피크 −1 dBFS), 곡마다 4후보 + json(프롬프트·시드), `candidates/<cue>/notes.txt` 파형 점검, 처음 2곡 먼저.
- 고르기: Gemini에 후보를 순서 바꿔 두 번 들려 평가하고 기준 곡(theme_open)과의 일관성을 함께 본다 → `picks.tsv`. Mike 청취로 바꿀 수 있게 번호만 적는다.
- 점검: `qa_bgm.py`(이음매 무음, 음악 RMS, true peak).
- `bgm.tsv` 형식(자리 / cue / 근거).

**바꿈**
- 악기: 나일론 기타 → 업라이트 피아노 + 콘트라베이스. 브러시 드럼을 정해진 곡에만 허용.
- 분위기 체계: 가족의 비밀(B 수수께끼·C 애틋함·D 따뜻함·E 불안) → 일과 작은 사건의 리듬(도착·가게·단서·풀림·다툼·회상).
- a·b의 뜻: 번갈아 쓰는 변주 → 가을판·겨울판.
- 명절 단독곡 다섯 개 추가. 곡 수 13 → 19.
- 장면 사이 효과음(7호선 등)을 선택안으로 둠. 그라시아에는 없었다.
- 경로: `books/en-ready-by-friday/audiobook/bgm/`, 커밋은 이 세션 브랜치에만(그라시아 지시서는 커밋 금지였음).

## 9. 정할 것
**Mike**
1. 악기: 피아노 + 콘트라베이스 안으로 갈지(다른 안: 어쿠스틱 기타 + 베이스, 또는 그라시아처럼 한 악기 독주).
2. 브러시 드럼 허용 여부.
3. 장면 사이 효과음(7호선 등) 선택안을 쓸지.
4. 생성 도구 A(로컬, 0원)로 갈지. 승인되면 theme_open, B_shop_a 두 곡 × 4후보부터 만든다.
5. 22장 바르셀로나 엽서 장 끝에 그라시아 테마의 나일론 기타를 한 번 비칠지(두 책을 잇는 장치. 그라시아 줄거리를 드러내지 않는다는 원칙과 부딪히지 않는지).
6. H_lunar에 국악기를 넣을지.

**오디오북 세션과 맞출 것**
- 장 끝 간주를 '오늘의 표현' 앞에 둘지 뒤에 둘지. '오늘의 표현'을 음성으로 읽는지부터.
- 7호선 소리가 본문 서술(“7호선이 또 지나갔다”)과 겹칠 때 효과음을 넣지 않는 규칙.

**확인 필요**
- 2–30장 배치는 원고 전 가안이다.
- Stable Audio 3가 '브러시만', '첼레스타 몇 음' 같은 지시를 지키는지(첫 2곡에서 본다).
- 도구 B·C·D의 지금 요금과 상업 조건은 알아보지 않았다.
