# Regenerate one illustration: chapter 10, scene 3 (ch10_s03)

You are an image-generation agent. Everything you need is in this file. Follow the steps in order.

- Repository (public): https://github.com/dwookmike-droid/english-reader
- Branch to read from and push to: `gracia-art-ch08-s03`
- Working folder in the repo: `books/es-la-llave-de-gracia/audiobook/video/grok/`

## Why this image is being redone

The current image shows the main character from behind with a bare back. It reads as too revealing for this book. The new image must be modest: everyone is clothed, and only the back of her neck is sunburnt.

## Step 1. Download the two reference images

- https://raw.githubusercontent.com/dwookmike-droid/english-reader/gracia-art-ch08-s03/books/es-la-llave-de-gracia/audiobook/video/grok/00_refs/ref_yuna.png
- https://raw.githubusercontent.com/dwookmike-droid/english-reader/gracia-art-ch08-s03/books/es-la-llave-de-gracia/audiobook/video/grok/00_refs/ref_vale.png

Attach both as reference images. Keep Yuna's and Vale's faces and hair the same as in them. If a file cannot be downloaded, stop and report which one. Do not invent the characters.

## Step 2. Generate the image

Make 3 versions. 16:9 landscape, 1920x1080 or larger, PNG. Use this prompt exactly:

```
Soft hand-painted watercolor and gouache book illustration, muted warm Mediterranean palette (terracotta, ochre, faded blue, olive green), gentle natural light, calm and friendly mood, small figures, no text, no letters, no signs with writing, no logos, no watermark. 16:9 landscape. The painting fills the whole frame edge to edge, with no blank band, border or frame; keep every face and hand in the upper two-thirds; the sand continues naturally into the lower third (subtitles go there later, so do not paint any bar or empty strip). A finished scene in its real place: not a character sheet, no person shown twice, no blank background. Late afternoon on Barceloneta beach in Barcelona. Yuna sits on a striped towel on the sand, fully dressed in a loose white short-sleeved T-shirt and knee-length navy shorts, wearing a friend's straw hat that is clearly too big for her. She is seen from the side, in three-quarter view, wincing with her shoulders hunched because her sunburn stings. Only the back of her neck, just above the T-shirt collar, is red from the sun. Sofia, a Mexican woman of 26 with long straight black hair, wearing a loose T-shirt and denim shorts, kneels beside her and gently dabs aloe gel onto the back of Yuna's neck with two fingers. Pau, a young Catalan man in a T-shirt, swim shorts and a cap, crouches nearby holding out a small green bottle of aloe gel. Luca, a young Italian man in a T-shirt and swim shorts, kneels a little further away beside a surprisingly elaborate sandcastle. Vale walks over from the sea with a towel around her shoulders, looking concerned. Beach umbrellas and the calm sea in the background; the afternoon glare is softening. Everyone is modestly dressed: no bikinis, no bare backs, no bare chests, no swimwear close-ups. Yuna: Korean woman, 38, slim, medium height, straight black shoulder-length hair in a low ponytail, no makeup. Vale: Argentine woman, 26, slim, curly dark-brown hair loosely tied on top; oversized mustard-yellow T-shirt and jeans rolled at the ankle. Season: August, warm Mediterranean light. No readable text anywhere: caps, bottles, towels and umbrellas carry no letters or logos.
```

Rules for every version:
- Same painting style as the reference images: soft watercolor and gouache book illustration, muted colors, not saturated.
- No readable text anywhere, including on the cap and the bottle.
- Paint the scene to every edge. No blank band, border or empty strip at the bottom.
- Faces and hands stay in the upper two-thirds of the frame.
- Each person appears once. Five people in total.

Reject a version and make another if any of these is true:
- Yuna's back, shoulders or torso are bare, or she wears a bikini or swimsuit.
- Any man is shirtless, or any woman wears a bikini top.
- The sunburn covers more than the back of Yuna's neck.
- Yuna is seen directly from behind.
- The bottle looks like a beer or glass drink bottle.
- Readable text or a logo appears.
- The bottom of the image is a blank band.

## Step 3. Push the images to GitHub

1. Clone the repository and check out the branch `gracia-art-ch08-s03`.
2. Save the three accepted images in `books/es-la-llave-de-gracia/audiobook/video/grok/ch10/` with exactly these names:
   - `ch10_s03_3.png`
   - `ch10_s03_4.png`
   - `ch10_s03_5.png`
3. PNG files are ignored by .gitignore in this folder, so add them with force:
   `git add -f books/es-la-llave-de-gracia/audiobook/video/grok/ch10/ch10_s03_3.png books/es-la-llave-de-gracia/audiobook/video/grok/ch10/ch10_s03_4.png books/es-la-llave-de-gracia/audiobook/video/grok/ch10/ch10_s03_5.png`
4. Commit with the message `Gracia ch10 s03: regenerate, modest version (3 versions)`.
5. `git push origin gracia-art-ch08-s03`

Do not change or delete any other file. Do not push to `main` or to any other branch. Do not open a pull request.

## Step 4. Report

List the three file paths and one line on how each version differs.
