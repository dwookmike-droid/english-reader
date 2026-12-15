# 「Ready by Friday · 금요일까지 됩니다」 유튜브판 그림 스타일 바이블

> 2026-12-16. 그라시아 `books/es-la-llave-de-gracia/audiobook/video/style.md`를 본떠 만들었다. 그라시아 4장부터 바꾼 규칙(글자 금지, 아래 1/3, 참고 그림 3장)을 처음부터 넣었다.
> 모든 장면 프롬프트는 **STYLE + `scenes.tsv`의 prompt + 인물 문장 + 장소 문장 + 계절 문장 + 글자 금지 문장** 순서로 `grok/build.py`가 붙인다. 손으로 붙이지 않는다.
> 인물 외모 가운데 원고에 없는 것은 여기서 정했다(**지어냄** 표시). 바꾸려면 여기만 고치고 `python3 grok/build.py`를 다시 돌린다.

## 1. STYLE prefix (every prompt, verbatim)

```
Soft hand-painted watercolor and gouache book illustration, muted late-autumn New York palette (brick red, concrete grey, faded navy, warm yellow interior light), overcast soft light, calm and quiet mood, small figures, adult proportions, no text, no letters, no numbers, no signs with writing, no logos, no watermark. 16:9 landscape. The painting fills the whole frame edge to edge, with no blank band, border or frame; keep every face, hand and important object in the upper two-thirds; the floor, street, counter or table continues naturally into the lower third (subtitles go there later, so do not paint any bar or empty strip). A finished scene in its real place: not a character sheet, no person shown twice, no blank background.
```

**SEOUL add-on** (1장 앞부분처럼 서울 장면은 팔레트를 바꾼다): STYLE의 `muted late-autumn New York palette (brick red, concrete grey, faded navy, warm yellow interior light), overcast soft light,` 대신

```
muted Seoul palette (red brick, pale concrete, faded teal, warm lamp light), soft natural light,
```

## 2. 인물 시트 (그대로 붙임)

샘플 영상에서 지수가 10대처럼 나왔다. 그래서 나이와 어른 체형을 문장 앞에 둔다.

**Jisu** — `Jisu: Korean woman, 34, clearly an adult in her mid-thirties (not a girl, not a teenager), medium height, slim, straight black hair just past the shoulders, usually tied in a low loose knot, calm watchful eyes, no makeup; a vintage olive-green wool chore jacket over a cream knit sweater, dark straight jeans, worn brown leather ankle boots, a canvas tote bag.`
- 원고: 34세, 서울 성수동 빈티지 옷가게 '지난옷'을 6년 하다 7월에 닫음, 옷을 볼 줄 앎, 캐리어 하나. 외모·옷은 **지어냄**(빈티지 가게 주인이라 낡은 좋은 옷).
- 계절 변형: 7월 서울 `Today: a loose short-sleeved striped cotton shirt and wide linen trousers, hair tied up.` / 10월 초 서울 집 `Today: a grey sweatshirt at home.` / 1장 여행 날 `pulling one black hard-shell suitcase` (원고: 캐리어, 바퀴 하나가 덜덜거림). 11월 말부터는 시트에 `a long charcoal wool coat` 추가(겨울 장 그릴 때 정한다).

**Uncle (Andy)** — `Uncle Andy: Korean man, 67, lean and a little stooped, short grey-white hair, deep lines at the eyes, quiet unsmiling face; a white plaster cast on his RIGHT wrist and forearm; a pale blue work shirt with rolled sleeves and dark grey trousers.`
- 원고: 67세, 한명수, 영어 이름 Andy. 머리가 많이 하얘짐, 말이 없음, 담배 냄새. 2027년 10월 초 오른 손목 골절, 흰 깁스, 카운터 뒤 높은 의자에 앉아 지시만 하고 왼손으로 다 함. 체형·얼굴·옷은 **지어냄**. 안경은 쓰지 않는다(**지어냄**, 샘플처럼 안경을 그리면 다시 만든다).
- 변형: 1월 12일부터 깁스 대신 `a black wrist brace on his right wrist` (27장). 28장 회의 `a navy suit` (원고).

**Jisu's mother** — `Jisu's mother: Korean woman, early sixties, short permed dark hair with grey at the roots, practical and brisk; a cardigan over a blouse.`
- 원고: 한명숙, 1993–95년 퀸스에서 지수를 낳고 키움, 사투리 없는 반말. 외모 **지어냄**. 1장에는 손만 나온다.

다른 인물(로사, 발레리아, 루스, 마커스, 케빈 등)은 처음 나오는 장을 그리기 전에 여기에 넣는다. 원고 근거: `CHARACTERS.md`.

1장에 한 번 나오는 사람은 장면 프롬프트 안에 적는다(시트 없음): 파란 조끼 직원, 심사관, 헤드폰 여자, 비닐봉지 할머니, 키 큰 손님.

## 3. 자주 나오는 장소 (그대로 붙임)

- **Han's Cleaners**: `Han's Cleaners, a small old Korean-run dry cleaner in Sunnyside, Queens: a worn wooden counter with an old cash register, a tall stool behind it, a motorized clothing conveyor loop crowded with hundreds of garments in clear plastic bags hanging close to the ceiling, two steam presses and a sewing machine in the back, fluorescent and warm light, a glass front door with a small bell.`
- **The small room**: `a small plain upstairs room above the dry cleaner: a narrow single bed, one standing coat rack, a wooden door frame, one window that looks straight out at the concrete elevated subway track running down the middle of the avenue.`
- **Queens Boulevard el**: `Queens Boulevard in Sunnyside: a wide avenue with the 7 train running overhead on a long grey CONCRETE elevated viaduct down the middle, low brick buildings with small shops underneath, cars and buses below.` (CONTINUITY.md 1장: 쇠다리 아님, 콘크리트 고가)
- **Sunnyside arch**: `a tall old steel arch spanning the street at the corner of Queens Boulevard and 46th Street, its lettering seen edge-on and unreadable.`

## 4. 고정 물건

- **지수의 여권**: `a navy-blue passport with a gold emblem (no readable lettering)`. 엄마 서랍 장면에서는 두 권 모두 남색(원고: "내 여권과 같은 남색", 금색 글씨만 다름). 초록 여권으로 그리지 않는다.
- **캐리어**: `one black hard-shell suitcase`.
- **티켓**(2장부터): `a two-part paper claim ticket with a perforated line, handwriting illegible`.
- **회색 코트**(3장부터): 그 장을 그리기 전에 정한다. 원고 근거 CHARACTERS.md 17~18장 줄(라벨 '라사', 회갈색 능직 안감, 손바느질).

## 5. 계절·시간

`grok/build.py`가 장면마다 고른다. `scenes.tsv`의 `season` 칸이 비면 장 번호로 정한다.

| 칸 값 | 붙는 문장 |
|---|---|
| `july_seoul` | `Season: the last day of July in Seoul, humid summer evening.` |
| `oct_seoul` | `Season: early October in Seoul, clear mild autumn.` |
| `late_oct` | `Season: late October in New York, low grey overcast sky, cool air, a few fallen leaves.` |
| `late_oct_night` | `Season: a late October night in New York, dark outside, warm lamp light inside.` |
| `nov` | `Season: November in New York, cold and clear, early dusk.` |
| `dec` | `Season: December in New York, cold, early dark, string lights in shop windows.` |
| `jan` | `Season: January in New York, bitter cold, pale winter light, old snow at the curb.` |
| `feb` | `Season: early February in New York, cold, thin bright winter sun.` |

## 6. 규칙

1. 지수는 늘 어른이다. 얼굴이 아이 같으면 다시 만든다.
2. 얼굴은 작게, 옆이나 뒤에서. 가까운 얼굴일수록 그림마다 달라진다.
3. 읽을 수 있는 글자는 어디에도 없다. 간판, 표지판, 여권, 전광판, 전철 번호와 동그라미, 광고, 티켓, 휴대폰 화면 모두. 글자가 필요한 곳(SUNNYSIDE, HAN'S CLEANERS, Place of birth)은 영상이 상자로 띄운다.
4. 아래 1/3은 자막 자리다. 얼굴, 손, 여권, 연필 자국 같은 중요한 것은 위 2/3에.
5. 실제 장소는 알아볼 만큼만: JFK 입국 심사장, AirTrain, Jamaica 역 LIRR 승강장, 공중을 달리는 7호선, Sunnyside 아치, 콘크리트 고가. 로고와 노선 표시는 넣지 않는다.
6. 미국 차는 왼쪽 운전석.
7. 장면 하나에 2–3장 만들고 하나를 고른다. 고르는 기준은 `grok/README.md`.

## 7. Grok에서 일관성 지키기

- 참고 그림(`grok/00_refs/`)을 먼저 만든다. 인물은 앞·옆 전신 한 장, 장소는 사람 없이 한 장.
- 장면마다 참고 그림을 최대 3장 붙인다: 인물 2장 + 장소 1장. 2장만 되면 장소를 뺀다.
- STYLE 문장은 30장 내내 한 글자도 바꾸지 않는다.
- 시드(seed)를 고를 수 있으면 하나로 고정하고, 나쁜 그림을 고칠 때만 바꾼다.
- 한 장의 장면은 한자리에서 순서대로 만든다. 빛과 옷이 덜 흔들린다.
