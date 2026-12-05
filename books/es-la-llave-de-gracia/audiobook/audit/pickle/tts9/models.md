# 로컬 TTS 모델 조사 (2026-12-05 기준)

이 문서의 모든 수치와 라이선스는 2026-12-05에 저장소·모델 카드·논문·공개 평가를 직접 열어 확인한 것이다. 확인하지 못한 칸은 `미확인`으로 적었다. 지어낸 값은 없다.
라이선스는 요약이 아니라 원문 문구를 확인한 뒤 적었고, 판단이 갈리는 곳은 그 문구를 함께 인용했다.

## 0. 지금 쓰는 것

- 장 음성은 `voicebox_book.py`가 로컬 Voicebox API(`localhost:17493`)에 `engine='qwen'`, `model_size='1.7B'`로 보낸다. 곧 **Qwen3-TTS 1.7B**이고, 인물 24개의 프로필(`voicebox/profiles.json`)은 각자 기준 녹음 1개에서 복제한다.
- 시험으로 CosyVoice 3(한국어)와 IndexTTS-2.5(스페인어) 작업자를 붙여 두었고(`--engine-narr cosy --engine-dlg index`), 최종본 1–10장은 `_v4` 계열이라 Voicebox(Qwen) 판이다.
- 그래서 "모델을 바꾼다"는 것은 아래 표에서 Qwen3-TTS를 다른 것으로 갈아 끼우는 일이다.

## 1. 표

`ko`=한국어, `es`=스페인어. "혼합"은 한 문장 안에서 한국어와 스페인어를 섞어 읽을 때 목소리가 유지되는지를 말한다. 모든 판정은 공개 문서 기준이고, 이 책 원고로 직접 시험한 것이 아니다.

| 모델 | 출시·최신판 | ko/es·혼합 | 짧은 녹음 복제 | 지시 방식 | 문단 안정성 | M5 Pro 48GB | 라이선스 | 알려진 약점 |
|---|---|---|---|---|---|---|---|---|
| **Qwen3-TTS** 1.7B·0.6B (Alibaba) | 2026-01-22 | ko○ es○ 10언어·혼합 가능(단일 모델) | 3초 복제(Base). 공개 평가에서 10언어 SIM 최고 | 자연어 instruct(CustomVoice·VoiceDesign), 1.7B만 | 장문 지원, MLX 포트에 문단 단위 분할·쉼 옵션 있음 | 있음(MLX·mlx-audio). 1.7B bf16 ≈6GB, 8/6/4bit 배포 | Apache-2.0 | 한국어가 "느긋하다"(낭독 속도 느림). 한국어 instruct 감정 적중 14% vs 영어 71% |
| **CosyVoice 3** (Fun-CosyVoice3-0.5B-2512) | 2025-12-15 | ko○ es○ 9언어 | 3초 복제, 30+ 음색 | 언어·방언·감정·속도·음량 instruct | 스트리밍·양방향. 문단 이어받기는 문서에 없음 | 있음(MPS, 프로젝트에서 이미 사용). 0.5B | Apache-2.0. 단 저장소에 "for academic purposes only" 문구가 함께 있음 | 한국어 감정 지시를 지시문째 읽어 버림(오류 23.8%). 스페인어를 한국어 문맥에서 넣으면 `tomats`, `pearl favor`로 읽음(프로젝트 실측) |
| **IndexTTS-2.5** (bilibili) | 2026-08-10 | **ko✕** es○ zh·en·ja·ar | 기준 음성 1개. 감정 참조를 따로 받음 | 감정 벡터 8종·감정 참조 음성·`emo_text`·`duration_factor` 0.5–2.0·CMU 음소(en) | 110자 넘으면 자동 분할(코드에 구현). 장문 단일 패스 아님 | 있음(mlx-indextts2, 프로젝트 사용 중) | bilibili Model Use License. 월 1억 MAU 또는 연매출 10억 위안 초과 시 별도 계약, "다른 AI 모델 개선에 사용 금지(비상업 제외)" | 한국어 없음. 억양은 복제되지 않고 감정만 옮겨 옴(11-16 관찰) |
| **VoxCPM2** (OpenBMB) | 2026-04-03 | ko○ es○ 30언어·혼합 가능 | 단일 참조 + (참조+전사) "ultimate cloning". 참조 3초 | 자연어 지시(voice design·style), `instruct`로 감정·속도 | 문맥 인지 운율. 장문은 문단 분할 호출 | 있음(MLX: bf16 4.96GB, 8bit 3.23GB, 4bit 2.30GB). bf16 RTF 0.48x(느림) | Apache-2.0 | "옅은 잡음"(모두보이스 청취). 한국어 묘사로 성별이 안 갈림. 48kHz라 파이프라인 재구성 필요 |
| **Confucius4-TTS** (NetEase Youdao) | 2026-05-19 | ko○ es○ 14언어·크로스링구얼 전이 | 참조 전사 없이 복제. 3초 0.69 → 18초 0.79 | 별도 지시 문법 문서에 없음. 감정 전이를 표방 | 미확인(장문 문서 없음) | 미확인. CUDA 6.77GB 측정, GGUF(audio.cpp) 판 존재 | Apache-2.0 | 숫자에 약함(숫자 문장 오류 36.3%). "자기 목소리는 알림음 같다"(모두보이스). 짧은 대사 오류 |
| **Fish Audio Drama 3** | 2026-10-13 | ko○ es○ 80+언어 | 3.9초 참조+전사 | 대괄호 인라인 태그, 멀티턴 수정, 인필링 | 긴 대화·장면 단위 강함(35B-A3B) | 어려움(int4 판 존재, 35B). M5 48GB에서 구동 미확인 | Fish Audio Community License 1.0: "연매출 50만 달러 미만일 때만 상업 이용", 호스팅 서비스 별도 계약 | 연기가 정해진 틀로 모임. 짧은 대사 오류 33.3%. 35B는 로컬 낭독용으로 과함 |
| **Fish Audio S2-Pro** | 2026-03 | ko○ es○ 80+언어(둘 다 2군) | 10–30초 참조 | 대괄호 태그 | 단일 패스 장문 | 어려움(5B, CUDA 중심) | Fish Audio Research License — **상업 불가**(별도 계약) | 라이선스. 한국어는 2군 |
| **Higgs TTS 3 / 3.1** (Boson) | 3: 2026-06-04 가중치 / 3.1: 2026-12-02 API | ko○ es○ 100~197언어 | 3초대 복제 | 인라인 토큰(`<\|emotion:anger\|>` 등) | 장문 대화 | 3은 4B·SGLang-Omni 중심. M5 미확인. 3.1은 API만 | 3: Boson Higgs TTS 3 Research and Non-Commercial License(게시 창작물용 Creator Use Grant 별도) → **오디오북 판매에 그대로 쓰기 어렵다**. 3.1은 호스팅 | 라이선스. 모두보이스 감정 평가 1위였지만 로컬 판매용으로 못 씀 |
| **Higgs TTS 2 (구 Higgs Audio v2)** | 2025-07 | ko 미확인 es 미확인 | 참조 복제 | 자연어·시나리오 | 다화자 대화 | 3B/1B, CUDA 중심 | Boson Higgs Audio 2 Community License: 연간 활성 사용자 10만 초과 시 확장 라이선스 | 한국어 공개 평가 없음 |
| **MOSS-TTSD v1.0** | 2026-02-10 | ko○ es○ 20언어 | 참조+전사 이어받기 | `[S1]` `[S2]` 화자 태그 | 60분 단일 세션, 1–5화자 | 8B, BF16 16.7GB. M5 구동 미확인 | Apache-2.0 | 한국어가 "외국인이 하는 억양", 대본에 없는 말이 수 분 이어짐(오류율 357.6%) |
| **VibeVoice** TTS-1.5B / Realtime-0.5B (MS) | 2025-08-25 / 2025-12-03 | ko△(Realtime에 실험 음색) es△ | 참조 복제 | 화자 태그 | 90분·4화자 | 1.5B·0.5B. MPS 미확인 | 저장소 MIT 태그이나 카드가 "limited to research purpose use", "상업·실사용 비권장" | 연구용 제한. TTS 코드는 2025-09-05 저장소에서 제거됨 |
| **Chatterbox Multilingual V3** (Resemble) | 2026-06-10 (2026-08 연구 종료) | ko○ es○ 23~25언어 | 참조 복제 | 자연어 | 문단 안정성 개선 | 0.5B, CPU/MPS 가능 | MIT | 한국어 CER 70.9%로 "상업 배포에 쓰지 말 것"을 제작사가 명시. 유지보수 종료 |
| **ZONOS3-Mini** (Zyphra) | 2026-11-09 | ko○ es○ 43언어 | 최대 60초 참조 | 자연어 | 미확인 | 800M(활성 100M), SGLang-Omni. M5 미확인 | Apache-2.0(코드 MIT) | 한국어가 "뉴스·더빙 성우 톤, 기계적". 짧은 말 오류 25% |
| **Magpie TTS Multilingual 357M** (NVIDIA) | v2607 2026-07-21(ko 추가) | ko○ es○ 12언어 | **복제 없음**(보안상 제거, 프리셋 5음색) | IPA G2P 사전, 언어 지정 | 장문 슬라이딩 윈도(영어만 beta) | 364M, NeMo/NeMo-Speech.cpp(GGUF). M5 미확인 | NVIDIA Open Model License — "ready for commercial use" | 마이크 목소리를 쓸 수 없다. 인물 구분은 프리셋 5개뿐 |
| **Supertonic 3** (Supertone) | 2026-04-29 (보관됨) | ko○ es○ 31언어 | 음색 스타일 파일 방식(임의 복제 아님, 미확인) | 인라인 표현 태그 10종, `speed` | 청크 분할(한국어 120자 자동) | 99M, ONNX CPU 전용. M5에서 CPU로 충분 | OpenRAIL-M(상업 가능·사용 제한·저작자 표시) | 기계적인 톤. 개발·지원 종료(2026-07-23 공지) |
| **GPT-SoVITS v4** | v4 (2026) | ko○ es✕(문서상 en·ja·ko·yue·zh) | 5초 제로샷, **1분 파인튜닝** | WebUI 파라미터 | 문장 단위 | 있음(MPS/CPU), 소형 | MIT | 스페인어 없음. 1분 파인튜닝은 화자 닮음용 |
| **F5-TTS** | 2024-10 | ko✕ es✕(zh·en) | 참조 복제 | 없음 | 짧음 | 있음 | CC BY-NC 4.0(가중치) | 한국어 없음, 비상업 |
| **Spark-TTS 0.5B** | 2025-02 | ko✕ es✕(zh·en) | 참조 복제 | 속성 태그 | 짧음 | 있음 | CC BY-NC-SA 4.0 | 한국어 없음 |
| **Sesame CSM-1B** | 2025-03-13 | ko✕ es✕(en) | 참조 복제 | 없음 | 대화형 | 있음 | Apache-2.0(gated) | 영어만 |
| **Dia 1.6B / Dia2** | 2025-04 / 2025-11 | ko✕ es✕(en) | 5–10초 | 대화 태그 | 대화 | 있음 | Apache-2.0 | 영어만 |
| **Orpheus 3B** | 2025-03-17 | ko✕ es✕(en, 다국어 연구판) | 참조 복제 | 감정 태그 | 중간 | 3B, MPS 미확인 | Apache-2.0(gated) | 영어 중심 |
| **XTTS-v2** (Coqui) | 2023-10-31 | ko○ es○ 17언어 | 6초 | 없음 | 짧음 | 있음 | Coqui Public Model License — **비상업** | 2023년 모델. 억양·감정 제어 없음 |
| **Kokoro-82M** | 2025-01-27 | **ko✕** es○ 8언어 | 없음(프리셋 54음색) | 없음 | 짧음 | 있음(CPU) | Apache-2.0 | 한국어 음색 자체가 없음 |
| **OmniVoice** (k2-fsa/Xiaomi) | 2026-04-01 | ko○ es○ 600+언어 | 3–10초 | 속성·`[laughter]`·병음 | 문맥 | 0.6B, MPS 지원 명시 | 코드 Apache-2.0, **가중치 CC BY-NC** | 비상업 |
| **MaskGCT** | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 미확인 | 2026-12-05 검색에서 공식 저장소·카드의 최신 상태를 확인하지 못했다 |
| **Ming-3.0-tts-0.5B** (Ant) | 2026-09-22 | 7언어(한국어 포함 여부 **미확인**) | 미확인 | 미확인 | 미확인 | 0.5B | MIT(가중치·코드) | 공개 자료가 적다. 2026년 하반기 신모델로 목록에만 올린다 |

출처 URL과 확인 날짜는 7절에 모았다.

## 2. 한국어 서술 1~3위

1. **Qwen3-TTS 1.7B** — 지금 쓰는 모델이고, 갈아탈 이유가 아직 가장 적다. 10언어를 한 모델이 덮고, Apache-2.0이며, MLX 포트에 문단 단위 장문 생성과 쉼 조절이 이미 구현돼 있다. 모두보이스 실측에서 자기 목소리 오류율 4.3%, "가장 범용적"이라는 평가를 받았다. 약점은 낭독이 느긋하고(스페인어 토막이 기대 길이의 1.43배), 한국어 감정 지시 적중이 14%로 낮다는 것이다.
2. **Confucius4-TTS** — 복제가 가장 강하다는 독립 평가(모두보이스)와 한국어 CER 1.84(MiniMax-MLS, SIM 0.812)를 함께 보면, Mike 목소리를 그대로 살리는 쪽으로는 1위다. Apache-2.0. 다만 숫자·짧은 대사에 약하고, Mac에서 돌리는 경로가 확인되지 않았다.
3. **VoxCPM2** — 한국어 SIM 83.3으로 비교표에서 가장 높고 48kHz를 낸다. 참조+전사를 주는 "ultimate cloning"이 이 책처럼 낭독 억양을 살리는 데 맞다. 약점은 옅은 잡음과 속도(RTF 0.48x)다.

## 3. 스페인어 대사 1~3위

1. **IndexTTS-2.5** — 스페인어가 정식 지원 언어이고, 감정 참조·속도(`duration_factor`)·감정 벡터를 다 갖췄으며, 이미 MLX로 이 맥에서 돌고 있다. 인물별 감정 지시를 코드로 넣을 수 있는 유일한 현역 후보다.
2. **VoxCPM2** — 스페인어를 포함한 30언어를 한 목소리로 읽고, 지시로 감정·속도를 바꾼다. 서술과 대사를 같은 모델로 옮길 때 후보 1순위.
3. **Confucius4-TTS** — 크로스링구얼 전이(ko→es)를 표방하고 X-Voice·CV3-eval에서 상위권이다. 한 목소리로 두 언어를 읽히는 실험의 대조군으로 넣을 만하다.

제외한 것: Drama 3(35B·매출 50만 달러 제한), Higgs TTS 3(비상업), S2-Pro(비상업), MOSS-TTSD(한국어 억양).

## 4. 단일 모델 통합 후보 순위

이 책은 한 문장 안에서 두 언어가 섞인다. 토막을 갈라 두 모델로 읽히면 4·8번 축이 무너진다(현재 5.5·4.5점). 그래서 "한 모델이 두 언어를 같은 목소리로"가 9점의 전제다.

1. **Qwen3-TTS 1.7B** — 10언어, 단일 목소리, Apache-2.0, MLX 장문. 지금 구조를 거의 바꾸지 않고 문단 단위로 옮길 수 있다.
2. **VoxCPM2** — 30언어·48kHz·voice design. 음질과 음색에서 앞서지만 느리고 잡음이 있다.
3. **Confucius4-TTS** — 복제와 크로스링구얼이 가장 강하지만 숫자·짧은 대사와 Mac 경로가 걸린다.

공개 평가 인용: 모두보이스 10모델 비교에서 Qwen3-TTS는 "가장 범용적, 말이 느긋해요", CosyVoice3는 "작은데 더 자연스러워요, 음질은 VoxCPM2 아래", VoxCPM2는 "자연스럽지만 옅은 잡음, 묘사로 성별이 안 갈려요"로 적혔다. Artificial Analysis(2026-11-19)에서 오픈웨이트 최고는 Fish Drama 3(1279)이고, 상위 3개는 모두 상업 불가로 표시돼 있다.

## 5. 클라우드·성우 (비교 기준)

Artificial Analysis의 2026-11-19 리더보드 전체 1위는 ElevenLabs Eleven v4(1341)로, 오픈웨이트 1위(1279)보다 62점 위다. 즉 연기·자연스러움의 최전선은 아직 클라우드다. 다만 이 책은 30장 6시간이고 주 2회 예약 발행이라, 클라우드는 (a) 6시간 분량 비용, (b) Mike 목소리 사용 권리, (c) 문장을 고칠 때마다 다시 내는 비용이 문제가 된다. 성우는 6시간 낭독을 며칠에서 몇 주에 걸쳐 하고, 억양·연기·호흡에서 로컬 모델보다 확실히 위다. 비용과 일정은 **미확인**이다. 현실적인 길은 하이브리드다. 30장 전체는 로컬로 8점대까지 올리고, 1장·13장·24장·30장처럼 감정이 걸린 장만 성우나 클라우드로 다시 읽는 것이다.

## 6. 9점이 로컬로 가능한가

**10개 축 모두 9점은 로컬 단독으로 어렵다.** 로컬 최고 가능 점수는 내 추정으로 **8.3**이다. 근거 세 가지.

1. **연기(5번 축)의 천장이 낮다.** 로컬 모델의 감정 제어는 폭이 좁다. 모두보이스 실측에서 연기 1위인 Drama 3도 "감정이 정해진 틀로 모인다"는 평가를 받았고, Qwen3-TTS의 한국어 감정 지시 적중은 14%다. 성우의 9점은 대사마다 다른 연기에서 오는데, 지금 파이프라인에는 장면 단위 연출이 없다.
2. **혼합(8번 축)은 모델보다 구조 문제다.** 두 언어를 한 목소리로 읽히는 모델은 있다. 그러나 이 책은 우리말 문장 속에 낱말을 끼우는 문형이 많아(스페인어 토막 313개가 2낱말 이하) 한 문장을 한 번에 못 읽으면 목소리가 갈린다. 문단 단위 생성으로 바꾸면 8점까지는 간다. 9점은 코드스위칭 자체가 자연스러워야 하고, 그 품질은 공개 평가가 없다.
3. **음질(9번 축)은 48kHz 모델로 바꾸면 9점이 된다.** 이 축만은 모델 교체로 해결된다.

축별로 현실적인 상한은 발음 ko 9.0 / es 8.5, 억양 8.0, 연속성 8.5, 연기 7.5, 숨 8.5, 음색 9.0, 혼합 8.0, 음질 9.0, 피로감 7.5다. 가중 합 8.3.
그 위로 가려면 셋 중 하나가 필요하다: (a) Mike가 직접 30~60분을 읽은 낭독 데이터로 파인튜닝(Qwen3-TTS Base, VoxCPM2 SFT/LoRA, GPT-SoVITS), (b) 장면별 연출 지시를 사람이 쓰고 모델을 그 지시에 맞춰 고르는 감독 공정, (c) 중요 장면만 성우·클라우드.

## 7. 출처 (확인 2026-12-05)

- Qwen3-TTS 저장소·모델 카드·기술 보고서: https://github.com/QwenLM/Qwen3-TTS · https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-Base · https://arxiv.org/html/2601.15621
- Qwen3-TTS MLX 포트(장문·양자화): https://github.com/howon-kim/Qwen3-TTS-MLX · https://github.com/g2h0/qwen3-tts-mlx-studio
- CosyVoice: https://github.com/FunAudioLLM/CosyVoice · https://huggingface.co/FunAudioLLM/Fun-CosyVoice3-0.5B-2512 · https://tongyilab.substack.com/p/fun-cosyvoice-3-major-upgrade-and
- IndexTTS: https://github.com/index-tts/index-tts · https://github.com/index-tts/index-tts/blob/main/docs/README_zh.md
- VoxCPM2: https://huggingface.co/openbmb/VoxCPM2 · https://github.com/openbmb/VoxCPM · https://huggingface.co/mlx-community/VoxCPM2-bf16 · https://soniqo.audio/guides/voxcpm2
- Confucius4-TTS: https://github.com/netease-youdao/Confucius4-TTS · https://github.com/netease-youdao/Confucius4-TTS/blob/main/LICENSE · https://mirli.app/models/confucius4-tts/
- Fish Audio: https://huggingface.co/fishaudio/s2-pro · https://github.com/fishaudio/fish-speech/blob/main/docs/README.ko.md
- Higgs: https://github.com/boson-ai/higgs-audio/ · https://www.boson.ai/blog/higgs-tts-3-1 · https://www.boson.ai/blog/higgs-tts-2
- MOSS-TTSD: https://github.com/OpenMOSS/MOSS-TTSD · https://huggingface.co/OpenMOSS-Team/MOSS-TTSD-v1.0/blob/main/README.md
- VibeVoice: https://github.com/microsoft/VibeVoice
- Chatterbox: https://github.com/resemble-ai/chatterbox · https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages
- ZONOS: https://aiwiki.ai/wiki/best_open_weight_tts_models (ZONOS3-Mini 항목)
- Magpie: https://huggingface.co/nvidia/magpie_tts_multilingual_357m
- Supertonic 3: https://supertonic3.github.io/ · https://github.com/supertone-oss-archive/supertonic
- GPT-SoVITS: https://github.com/RVC-Boss/GPT-SoVITS · https://github.com/RVC-Boss/GPT-SoVITS/blob/main/docs/ko/README.md
- Kokoro: https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
- OmniVoice: https://huggingface.co/k2-fsa/OmniVoice · https://github.com/k2-fsa/OmniVoice/
- 라이선스·리더보드 종합: https://aiwiki.ai/wiki/best_open_weight_tts_models (2026-11-19 갱신) · https://artificialanalysis.ai/text-to-speech/leaderboard/provider-voice/open-weights
- 한국어 실측 비교(10모델, 2026-11): https://moduvoice.com/blog/research-korean-tts-10-models-summary · https://moduvoice.com/blog/research-voxcpm2 · https://moduvoice.com/blog/research-fish-audio-drama-3 · https://moduvoice.com/blog/research-zonos3-mini · https://zexea-education.com/blog/korean-opensource-tts-comparison
