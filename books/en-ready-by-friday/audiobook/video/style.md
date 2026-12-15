# 「Ready by Friday · 금요일까지 됩니다」 유튜브판 그림 스타일 바이블

> 2026-12-16. 그라시아 `style.md`를 본떠 만들었고, 그라시아 4장부터 바꾼 규칙(글자 금지, 아래 1/3, 참고 그림 3장)을 처음부터 넣었다.
> 장면 프롬프트는 `grok/build.py`가 **STYLE + scenes.tsv의 prompt + 인물(외모+옷) + 장소 + 물건 + 계절 + 글자 금지** 순서로 붙인다. 손으로 붙이지 않는다.
> 아래 `**id**` 뒤의 백틱 문장이 프롬프트에 그대로 들어간다. id는 `scenes.tsv`의 people·place·objects 칸에 쓴다.
> 원고에 없는 외모·옷은 여기서 정했다(**지어냄**). 바꾸려면 여기만 고치고 `python3 grok/build.py`를 다시 돌린다.
> 원고 근거: `CHARACTERS.md`, `CONTINUITY.md`, `src/chNN.txt`.

## 1. STYLE prefix (every prompt, verbatim)

```
Soft hand-painted watercolor and gouache book illustration, muted late-autumn New York palette (brick red, concrete grey, faded navy, warm yellow interior light), overcast soft light, calm and quiet mood, small figures, adult proportions, no text, no letters, no numbers, no signs with writing, no logos, no watermark. 16:9 landscape. The painting fills the whole frame edge to edge, with no blank band, border or frame; keep every face, hand and important object in the upper two-thirds; the floor, street, counter or table continues naturally into the lower third (subtitles go there later, so do not paint any bar or empty strip). A finished scene in its real place: not a character sheet, no person shown twice, no blank background.
```

서울 장면(season이 `*_seoul`)은 팔레트 부분을 아래로 바꾼다:

```
muted Seoul palette (red brick, pale concrete, faded teal, warm lamp light), soft natural light,
```

회상 장면(season이 `memory_*`)은 끝에 붙인다:

```
A remembered scene: faded sepia-warm washes, softer edges, slightly paler colors, like an old photograph.
```

## 2. 인물

형식: `**id**` 외모(늘 같음) + `**id.옷**` 옷(장면마다 고름). scenes.tsv people 칸에 `jisu:shop`처럼 쓴다. 옷을 안 쓰면 `.default`.
샘플 영상에서 지수가 10대처럼 나왔다. 그래서 나이·어른 체형을 외모 문장 맨 앞에 둔다.

### 지수 (원고: 34세, 성수동 빈티지 가게 6년, 카운터에서 앞치마. 외모·옷은 지어냄)
- **jisu** — `Jisu: Korean woman, 34, clearly an adult in her mid-thirties (not a girl, not a teenager), medium height, slim, straight black hair just past the shoulders, usually tied in a low loose knot, calm watchful eyes, no makeup.`
- **jisu.default** — `She wears a vintage olive-green wool chore jacket over a cream knit sweater, dark straight jeans and worn brown leather ankle boots.`
- **jisu.shop** — `She wears a cream knit sweater with the sleeves pushed up, dark straight jeans and a dark canvas work apron with a tape measure around her neck.`
- **jisu.winter** — `She wears a long charcoal wool coat over a cream knit sweater, a grey knit scarf, dark jeans and brown leather boots.`
- **jisu.home** — `She wears a grey sweatshirt and soft trousers, hair down.`
- **jisu.summer** — `She wears a loose short-sleeved striped cotton shirt and wide linen trousers, hair tied up.`
- **jisu.travel** — `She wears the olive-green chore jacket and jeans and pulls one black hard-shell suitcase.`
- **jisu.formal** — `She wears a dark navy blazer over a cream blouse and dark trousers, hair neatly tied.`

### 삼촌 한명수 / Andy (원고: 67세, 머리가 많이 하얘짐, 말 없음, 10월 초 오른 손목 골절·흰 깁스, 카운터 뒤 높은 의자, 왼손으로 다 함. 1/12 깁스를 풀고 검은 보조기. 28장 남색 양복. 체형·얼굴·옷 지어냄, 안경 없음)
- **uncle** — `Uncle Andy: Korean man, 67, lean and a little stooped, short grey-white hair, deep lines at the eyes, a quiet unsmiling face, no glasses.`
- **uncle.default** — `He wears a pale blue work shirt with rolled sleeves and dark grey trousers; a white plaster cast covers his RIGHT wrist and forearm, and he does everything with his left hand.`
- **uncle.coat** — `He wears a dark navy wool coat over a pale blue shirt; a white plaster cast covers his RIGHT wrist and forearm.`
- **uncle.brace** — `He wears a pale blue work shirt with rolled sleeves and dark grey trousers; a black fabric wrist brace on his RIGHT wrist, the cast gone, the right hand thin and pale.`
- **uncle.brace_coat** — `He wears a dark navy wool coat; a black fabric wrist brace on his RIGHT wrist.`
- **uncle.suit** — `He wears an old dark navy suit, a white shirt and a plain tie; a black fabric wrist brace on his RIGHT wrist.`
- **uncle.home** — `He wears a worn grey cardigan over an undershirt and dark trousers; a white plaster cast covers his RIGHT wrist and forearm.`
- **uncle.shirt_tie** — `He wears a white shirt and a plain tie, suit jacket off, sleeves rolled once; a black fabric wrist brace on his RIGHT wrist.`
- **uncle.bare_coat** — `He wears a dark navy wool coat; his RIGHT wrist is bare, no cast and no brace, the hand thin and pale.`
- **uncle.bare** — `He wears a pale blue shirt with rolled sleeves; his RIGHT wrist is bare, no cast and no brace, the hand thin and pale.`

### 젊은 삼촌 (회상: 1986–91 이민 초기, 1993–95, 1999. 지어냄)
- **young_uncle** — `Young Andy: Korean man in his thirties, wiry and quick, thick black hair, a serious face that rarely smiles.`
- **young_uncle.default** — `He wears a short-sleeved white shirt and a canvas work apron.`
- **young_uncle.1999** — `He is 39, wears a canvas work apron over a pale blue shirt, sleeves rolled.`
- **young_uncle.winter** — `He is 39, wears a dark winter jacket thrown over his work shirt and apron.`

### 엄마 한명숙 (원고: 대구, 1993–95 퀸스. 외모 지어냄)
- **mother** — `Jisu's mother: Korean woman, early sixties, short permed dark hair with grey at the roots, practical and brisk.`
- **mother.default** — `She wears a beige cardigan over a blouse.`
- **young_mother** — `Jisu's mother when young: Korean woman, about 30, permed shoulder-length black hair, practical and brisk.`
- **young_mother.default** — `She wears a cotton blouse and a long skirt.`

### 로사 (원고: 59세, 에콰도르 쿠엥카, 다리미를 오래 잡은 단단한 손, 앞치마, 무릎이 안 좋음, 집 앞치마는 꽃무늬, 가톨릭. 외모·옷 지어냄)
- **rosa** — `Rosa: short, sturdy Ecuadorian woman, 59, warm brown skin, black hair with grey streaks pulled into a low bun, strong forearms and broad capable hands, small gold stud earrings.`
- **rosa.default** — `She wears a dark blue work smock over a plain blouse.`
- **rosa.jacket** — `She wears a quilted dark brown autumn jacket over her blouse, carrying a big tote bag.`
- **rosa.coat** — `She wears a padded maroon winter coat and a knitted hat, carrying a big tote bag.`
- **rosa.home** — `She wears a flowered apron over a blouse.`
- **rosa.dress** — `She wears her best dark green dress and a small gold cross necklace.`

### 발레리아 (원고: 10세, 로사 손녀, 책가방을 던짐, 핼러윈 탐정. 외모·옷 지어냄)
- **valeria** — `Valeria: Ecuadorian-American girl, 10, small and quick, warm brown skin, long dark hair in a high ponytail, bright curious eyes.`
- **valeria.default** — `She wears a purple hoodie, jeans and sneakers, a school backpack.`
- **valeria.winter** — `She wears a puffy purple winter jacket, a striped knit hat and sneakers, a school backpack.`
- **valeria.detective** — `She wears a Halloween detective costume: a tan trench coat too big for her, a deerstalker cap and a toy magnifying glass.`
- **valeria.dress** — `She wears a red party dress with a cardigan.`

### 루스 펠드먼 (원고: 84세, 3층, 흰 머리를 단정하게 빗어 올림, 목에 안경 줄, 솔의 갈색 남자 손뜨개 카디건(어깨 넓고 소매 김), 펜과 접은 신문, 계단은 난간 잡고 한 칸씩. 29장 진주. 체형 지어냄)
- **ruth** — `Ruth: small, very old Jewish New York woman, 84, white hair neatly brushed up and pinned, reading glasses on a chain around her neck, sharp kind eyes, a straight back.`
- **ruth.default** — `She wears a man's brown hand-knitted cardigan, too broad in the shoulders and long in the sleeves, over a blouse and a wool skirt, a fountain pen and a folded newspaper in hand.`
- **ruth.coat** — `She wears a long camel wool coat, a knitted hat and gloves over the brown cardigan.`
- **ruth.pearls** — `She wears the man's brown hand-knitted cardigan over a dark dress, and a single strand of pearls.`

### 솔 펠드먼 (원고: 루스의 남편, 2015년 별세, 액자 속 안경 쓴 남자가 웃음, 갈색 카디건. 회상·사진만. 나머지 지어냄)
- **sol** — `Sol: tall, gentle Jewish New York man, glasses, a warm smile, thinning grey hair.`
- **sol.default** — `He wears the brown hand-knitted cardigan with broad shoulders and long sleeves.`
- **sol.coat** — `He wears a heavy dark overcoat.`

### 마커스 벨 (원고: 36세, 자메이카(퀸스) 출생, 서니사이드 분관 사서, 동그란 안경, 회색 카디건, 목에 도서관 카드 끈, 웃지 않고 눈가만 접힘, 생각할 때 안경을 셔츠로 닦음. 체형 지어냄)
- **marcus** — `Marcus: Black man, 36, tall and slim, close-cropped hair, round wire-rimmed glasses, a calm deadpan face whose eyes crinkle instead of smiling.`
- **marcus.default** — `He wears a grey cardigan over a collared shirt, a library ID card on a lanyard around his neck.`
- **marcus.coat** — `He wears a black puffer jacket over the grey cardigan and a grey knit hat.`
- **marcus.halloween** — `He wears the grey cardigan with a hand-written name tag on his chest (the tag unreadable).`

### 케빈 조 / 조경훈 (원고: 41세, 한인 2세, 짙은 남색 오버코트, 회색 목도리, 가죽 가방, 흰 이어폰, 맞춤 흰 셔츠. 얼굴은 할아버지 큰아들과 닮음. 체형 지어냄)
- **kevin** — `Kevin: Korean-American man, 41, tall, neat short black hair, clean-shaven, a polished, slightly tired face.`
- **kevin.default** — `He wears a dark navy tailored overcoat, a grey wool scarf, a crisp white shirt, carries a leather briefcase; white earbuds.`
- **kevin.office** — `He wears a crisp white shirt with rolled cuffs and dark suit trousers, no jacket.`
- **kevin.gray_coat** — `He wears an old heavy grey wool coat, slightly long in the sleeves, over his white shirt.`
- **kevin.suit** — `He wears a dark tailored suit jacket over a crisp white shirt, no tie.`

### 조원석 (원고: 1931년생, 1999년 68세, 회색 코트 주인, 말 적음, 계단에서 모자를 벗는 사람, 12/20 얇은 갈색 재킷 차림, 플러싱 철물점. 얼굴 지어냄. 회상만)
- **cho** — `Mr. Cho (Won Seok Cho): Korean man, late sixties, slight and upright, thinning grey hair combed back, a lined, patient face.`
- **cho.default** — `He wears a long heavy grey wool overcoat reaching below the knee, broad in the shoulders, and holds a grey felt hat in his hand.`
- **cho.work** — `He wears a thin brown work jacket and carries a wrench.`
- **cho.hardware** — `He is in his late fifties, in a cardigan and a canvas shop apron.`

### 조성민 (원고: 조원석의 장남, 70쯤, 작고 회색 머리, 안경, 재킷 밑 카디건. 28·30장)
- **sungmin** — `Sung Min Cho: small Korean man, about 70, grey hair, glasses, reserved.`
- **sungmin.default** — `He wears a cardigan under a dark jacket.`

### 다니엘라 (원고: 로사의 딸, 간호사, 키 크고 머리를 짧게 묶음, 발레리아와 눈이 같음. 16장)
- **daniela** — `Daniela: tall Ecuadorian-American woman in her late thirties, dark hair tied back short, tired kind eyes like her daughter's.`
- **daniela.default** — `She wears a hospital sweatshirt (lettering unreadable) and jeans.`

### 노라 할머니 (원고: 14장, 80세 안팎, 작고 마름, 나비 소매 연노란 블라우스, 단단한 손끝)
- **nora** — `Lola Nora: tiny, thin Filipina woman around 80, silver hair in a small bun, firm needle-worn fingertips.`
- **nora.default** — `She wears a pale yellow blouse with butterfly sleeves.`

### 돔 루소 (원고 4장: 예순은 훌쩍 넘어 보임, 키가 크지 않고 어깨가 넓음, 회색 머리를 짧게 깎음, 낡은 바람막이, 문을 천천히 닫음. 퀸스 이탈리아계)
- **russo** — `Dom Russo: Italian-American man well over sixty, not tall but broad-shouldered, grey hair cut short, a slow careful manner.`
- **russo.default** — `He wears an old faded windbreaker.`

### 톰 월시 (원고: 8·9장, 일흔 넘은 아주 큰 남자, 문에서 고개를 숙임, 작은 목소리)
- **walsh** — `Tom Walsh: a very tall, big Irish-American man over seventy, stooping slightly, white hair, a gentle quiet face.`
- **walsh.default** — `He wears a long-worn navy suit.`
- **walsh.sweater** — `He wears a grey sweater over a collared shirt.`

### 조이 바우티스타 (원고: 13·14장, 28~29세 필리핀계 승무원, 긴 검은 머리를 하나로 묶음)
- **joy** — `Joy Bautista: Filipina woman, 28, long black hair in a single ponytail, quick and bright.`
- **joy.default** — `She wears a dark trench coat over a navy work uniform, pulling a small cabin bag.`
- **joy.bridesmaid** — `She wears a rose-colored bridesmaid dress, hair up.`
- **joy.puffer** — `She wears a padded winter jacket over jeans.`

### 데이나 프라이스 (원고: 19·20장, 서른 몇, 긴 낙타색 코트, 머리를 올려 묶음)
- **price** — `Dana Price: woman in her thirties, hair pinned up, composed.`
- **price.default** — `She wears a long camel coat.`

### 프랭크 (원고: 2장~, 야구 모자 할아버지 단골)
- **frank** — `Frank: an old white New York man in his late seventies, a faded baseball cap (no logo), a friendly grumpy face.`
- **frank.default** — `He wears a zip-up windbreaker.`

### 5241 손님과 아들 (원고: 2·3·5·6장, 아이 둘 데리고 온 엄마, 작은 아들의 크레파스 그림, 6장 공룡 의상)
- **mom5241** — `A young mother in her thirties with two small children, practical ponytail, tired smile.`
- **mom5241.default** — `She wears a puffer vest and jeans.`
- **son5241** — `Her small son, about five, round cheeks.`
- **son5241.default** — `He wears a hoodie.`
- **son5241.dino** — `He wears a green dinosaur costume with a soft tail.`

### 루이스 베가 (원고: 8~10·24장, 23~24세, 마르고 빠름, 배낭과 운동화, 렉싱턴 커피 가게, 2차 면접 새 남색 양복)
- **vega** — `Luis Vega: Latino man, 23, thin and quick, short dark hair, eager nervous face.`
- **vega.default** — `He wears a hoodie and sneakers, a backpack on one shoulder.`
- **vega.suit** — `He wears a new navy suit, a little stiff on him, with sneakers swapped for black shoes.`

### 힐리 (원고: 8·19·21장, 마흔쯤, 짧은 금발, 빠르고 큰 뉴욕 말)
- **healy** — `Ms. Healy: white New York woman around forty, short blond hair, brisk and loud.`
- **healy.default** — `She wears a tracksuit under a padded vest, a big handbag.`
- **healy.coat** — `She wears a dark winter coat, a big handbag.`

### 조성호 (원고: 28장, 조원석의 차남, 60대 중반, 짙은 회색 양복, 큰 시계, 태블릿)
- **sungho** — `Sung Ho Cho: Korean-American man in his mid-sixties, trim, grey hair cut short, sharp attentive eyes.`
- **sungho.default** — `He wears a charcoal grey suit and a large wristwatch, a tablet in hand.`

한두 번만 나오는 사람(입국 심사관
, 헤드폰 여자, 힐리, 번, 델가도, 스미스, 공장 기사, 자료실 직원, 성호 등)은 시트 없이 장면 프롬프트 안에 한 줄로 쓴다.

## 3. 장소 (place 칸에 id)

- **shop** — `Han's Cleaners, a small old Korean-run dry cleaner under the elevated subway on Queens Boulevard, Sunnyside: a worn wooden counter with an old cash register and a spike of paper tickets, a tall stool behind it, a small silent television in the corner, a motorized clothing conveyor loop crowded with hundreds of garments in clear plastic bags hanging near the ceiling, a glass front door with a small bell, the concrete elevated track visible through the window.`
- **backroom** — `the back room of Han's Cleaners: two steam presses hissing, an ironing board, an old sewing machine by the wall, a worktable with spools of thread, white laundry sacks for the cleaning plant, and at the very back an iron rail of unclaimed garments in yellowed plastic.`
- **shopfront** — `the outside of Han's Cleaners: a narrow storefront under the grey concrete elevated subway on Queens Boulevard, an old blue sign with white lettering (unreadable), a glass door, low brick buildings beside it, and next to the shop a narrow street door leading upstairs.`
- **room** — `Jisu's small upstairs room above the dry cleaner: a narrow single bed, one standing coat rack, a wooden door frame with a faint pencil mark at waist height, one window that looks straight out at the concrete elevated subway track running down the middle of the avenue.`
- **kitchen** — `the small upstairs kitchen of the apartment above the dry cleaner: a small table with two chairs, an old rice cooker, a narrow window with the elevated track outside.`
- **ruth_apt** — `Ruth's third-floor apartment: a dark green door with a brass knob and a small mezuzah, walls of books, two chairs and a small table by the window, a framed photograph on the bookshelf, the elevated subway track almost level with the window.`
- **queens_blvd** — `Queens Boulevard in Sunnyside: a wide avenue with the 7 train running overhead on a long grey CONCRETE elevated viaduct down the middle, low brick buildings with small shops underneath, cars and buses below.`
- **arch** — `the tall old steel Sunnyside arch spanning the side street off Queens Boulevard near 46th Street, its lettering seen edge-on and unreadable.`
- **library** — `the small Sunnyside branch of the Queens Public Library: low shelves, a circulation desk, reading tables, big windows onto the street.`
- **basement** — `the basement of the old building: a narrow stair down, an old cast-iron boiler with pipes, a bare yellow bulb, and behind the boiler a grey locked door.`
- **storeroom** — `a basement storeroom behind a grey door: hand-built wooden shelves, cardboard boxes, a canvas-covered key-cutting machine, and a single garment bag hanging from a pipe.`
- **rosa_apt** — `Rosa's family apartment on the fourth floor of a red-brick building in Jackson Heights: a crowded warm kitchen, a table with a lace cloth, religious pictures on the wall, steam from pots.`
- **kevin_office** — `a glass-walled conference room on the 23rd floor of a Manhattan office tower on Lexington Avenue, grey city towers outside the window.`
- **stairs** — `the narrow wooden stairway behind the street door next to the dry cleaner, worn steps, a handrail, a bare bulb, leading up to the apartments.`
- **mailboxes** — `the small entry hall at the foot of the stairs: a row of old brass mailboxes on the wall (names unreadable), a worn tile floor.`
- **grand_central** — `the main concourse of Grand Central Terminal: the vast hall, tall arched windows with slanting light, the information booth with its round clock in the middle (no readable numbers), the pale green vaulted ceiling.`
- **archives** — `a basement archive room of the big Central Library in Jamaica, Queens: grey metal shelves of bound newspapers, a microfilm reader glowing, a long reading table under fluorescent light.`
- **seongsu_shop** — `a small vintage clothing shop in an old red-brick building in Seongsu-dong, Seoul: wooden racks of old wool coats and tweed jackets (no plastic covers), a glass door, warm lamp light.`

## 4. 물건 (objects 칸에 id)

- **coat** — `The gray coat: a man's long heavy grey wool overcoat reaching below the knee, broad shoulders, a hand-pressed fold in the collar, its clear plastic cover yellowed with age.`
- **coat_open** — `The gray coat laid open: grey-brown twill lining, all hand-stitched, a small torn seam under the left armpit.`
- **ticket** — `a two-part paper claim ticket with a perforated line, handwriting illegible.`
- **old_ticket** — `an old yellowed two-part claim ticket from 1999, the name smudged and unreadable.`
- **letter** — `a small sealed envelope with a few bold slanted fountain-pen characters (illegible).`
- **key** — `a finger-length brass key tied with a faded red thread.`
- **ring** — `a worn plain gold wedding band, thin on one side.`
- **passport** — `a navy-blue passport with a gold emblem (no readable lettering).`
- **suitcase** — `one black hard-shell suitcase.`
- **phone_memo** — `a phone screen glowing softly (screen unreadable).`
- **coat_new** — `The gray coat in a fresh clear plastic cover, pressed and clean.`
- **airmail** — `a thin airmail envelope with red-and-blue striped edges, handwriting unreadable.`
- **rose_dress** — `a rose-colored chiffon bridesmaid dress on a hanger.`

## 5. 계절·때 (season 칸)

| 칸 값 | 붙는 문장 |
|---|---|
| `july_seoul` | `Season: the last day of July in Seoul, humid summer evening.` |
| `oct_seoul` | `Season: early October in Seoul, clear mild autumn.` |
| `late_oct` | `Season: late October in New York, low grey overcast sky, cool air, a few fallen leaves.` |
| `halloween` | `Season: Halloween evening in New York, dusk, small jack-o'-lanterns on stoops.` |
| `nov` | `Season: November in New York, cold and clear, bare trees, early dusk.` |
| `thanksgiving` | `Season: Thanksgiving in New York, cold late November, warm lit windows.` |
| `dec` | `Season: December in New York, cold, early dark, small string lights in shop windows.` |
| `snow` | `Season: December in New York, the first snow falling softly.` |
| `christmas` | `Season: Christmas Eve in New York, cold dark evening, string lights.` |
| `newyear` | `Season: New Year's Eve in New York, cold night.` |
| `jan` | `Season: January in New York, bitter cold, pale winter light, old grey snow at the curb.` |
| `seollal` | `Season: late January in New York, cold winter day, warm light indoors.` |
| `feb` | `Season: early February in New York, cold, thin bright winter sun.` |
| `night` | `Time: night, dark outside, warm lamp light inside.` |
| `memory_1986` | `Time: the late 1980s in Flushing, Queens.` |
| `memory_1987` | `Time: 1987 in Sunnyside, Queens.` |
| `memory_1993` | `Time: the early 1990s in Sunnyside, Queens.` |
| `memory_1999` | `Time: December 1999 in Sunnyside, Queens, a cold dark winter evening.` |
| `memory_2004` | `Time: November 2004, grey autumn.` |

## 6. 규칙

1. 지수는 늘 어른이다. 얼굴이 아이 같으면 다시 만든다.
2. 얼굴은 작게, 옆이나 뒤에서. 가까운 얼굴일수록 그림마다 달라진다.
3. 읽을 수 있는 글자는 어디에도 없다. 간판, 표지판, 티켓, 편지, 부고, 서류, 휴대폰 화면, 전철 번호와 동그라미, 광고. 글자가 필요한 곳은 영상이 상자로 띄운다.
4. 아래 1/3은 자막 자리다. 얼굴, 손, 티켓, 코트, 편지, 열쇠는 위 2/3에.
5. 삼촌의 깁스는 늘 오른 손목. 1/12(27장)부터는 검은 보조기. 안경을 쓰지 않는다.
6. 서니사이드의 7호선 고가는 콘크리트다(쇠다리 아님).
7. 실제 장소는 알아볼 만큼만, 로고와 노선 표시 없이. 미국 차는 왼쪽 운전석.
8. 장면 하나에 2–3장 만들어 하나를 고른다.

## 7. Grok에서 일관성 지키기

- 참고 그림(`grok/00_refs/`)을 먼저 만든다. 인물은 기본 옷으로 앞·옆 전신, 장소는 사람 없이, 물건은 따로.
- 장면마다 참고 그림을 최대 3장: 인물 2장(드물게 나오는 사람 먼저) + 장소 1장. 2장만 되면 장소를 뺀다.
- STYLE 문장은 30장 내내 한 글자도 바꾸지 않는다.
- 시드(seed)를 고를 수 있으면 하나로 고정하고, 나쁜 그림을 고칠 때만 바꾼다.
- 한 장의 장면은 한자리에서 순서대로 만든다.
