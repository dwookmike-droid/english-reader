# Regenerate one illustration: chapter 8, scene 3 (ch08_s03)

You are an image-generation agent. Everything you need is in this file. Follow the three steps in order.

- Repository (public): https://github.com/dwookmike-droid/english-reader
- Branch to read from and push to: `gracia-art-ch08-s03`
- Working folder in the repo: `books/es-la-llave-de-gracia/audiobook/video/grok/`

## Step 1. Download the three reference images

- https://raw.githubusercontent.com/dwookmike-droid/english-reader/gracia-art-ch08-s03/books/es-la-llave-de-gracia/audiobook/video/grok/00_refs/ref_yuna.png
- https://raw.githubusercontent.com/dwookmike-droid/english-reader/gracia-art-ch08-s03/books/es-la-llave-de-gracia/audiobook/video/grok/00_refs/ref_vale.png
- https://raw.githubusercontent.com/dwookmike-droid/english-reader/gracia-art-ch08-s03/books/es-la-llave-de-gracia/audiobook/video/grok/00_refs/ref_key.png

Attach all three as reference images. Keep Yuna's and Vale's faces, hair and clothes, and the key, the same as in them. If a file cannot be downloaded, stop and report which one. Do not invent the characters.

## Step 2. Generate the image

Make 3 versions. 16:9 landscape, 1920x1080 or larger, PNG. Use this prompt exactly:

```
Soft hand-painted watercolor and gouache book illustration, muted warm Mediterranean palette (terracotta, ochre, faded blue, olive green), gentle natural light, small figures, no text, no letters, no signs with writing, no logos, no watermark. 16:9 landscape. The painting fills the whole frame edge to edge, with no blank band, border or frame; keep every face, hand and important object in the upper two-thirds; the paved ground continues naturally into the lower third (subtitles go there later, so do not paint any bar or empty strip). A finished scene in its real place: not a character sheet, no person shown twice, no blank background. Late morning on the Rambla in Barcelona, a tense moment just after a theft. Yuna stands frozen in the crowd, shocked, a cut bag strap dangling from her shoulder with no bag on it, one hand pressed to her trouser pocket, a paper parcel of meat in her other hand. Ahead of her, Vale sprints through the crowd after a man who is disappearing into a side street, seen from behind. Vale's face is tense, alarmed and angry, eyebrows drawn together, mouth open as she shouts; she is not smiling. Vale's hands are empty, one arm stretched forward pointing at the thief. Passers-by turn their heads, startled; nobody moves to help. Plane-tree shade, scattered sunlight. Yuna: Korean woman, 38, slim, medium height, straight black shoulder-length hair in a low ponytail, no makeup; plain cream linen shirt, navy trousers, flat shoes. Vale: Argentine woman, 26, slim, curly dark-brown hair loosely tied on top; oversized mustard-yellow T-shirt and jeans. Season: August, hot white Mediterranean light. No readable text anywhere: shop signs, street signs, awnings, labels and plaques are blank.
```

Rules for every version:
- Same painting style as the reference images: soft watercolor and gouache book illustration.
- No readable text anywhere: no letters, numbers, signs, logos or watermarks.
- Paint the scene to every edge. No blank band, border or empty strip at the bottom.
- Faces and hands stay in the upper two-thirds of the frame.
- Each person appears once.

Reject a version and make another if any of these is true:
- Vale is smiling or looks happy.
- Vale holds a cup, mug or mate gourd.
- Yuna still has a bag on her shoulder.
- Readable text appears.
- The bottom of the image is a blank band.

## Step 3. Push the images to GitHub

1. Clone the repository and check out the branch `gracia-art-ch08-s03`.
2. Save the three accepted images in `books/es-la-llave-de-gracia/audiobook/video/grok/ch08/` with exactly these names:
   - `ch08_s03_3.png`
   - `ch08_s03_4.png`
   - `ch08_s03_5.png`
3. PNG files are ignored by .gitignore in this folder, so add them with force:
   `git add -f books/es-la-llave-de-gracia/audiobook/video/grok/ch08/ch08_s03_3.png books/es-la-llave-de-gracia/audiobook/video/grok/ch08/ch08_s03_4.png books/es-la-llave-de-gracia/audiobook/video/grok/ch08/ch08_s03_5.png`
4. Commit with the message `Gracia ch08 s03: regenerate with tense Vale (3 versions)`.
5. `git push origin gracia-art-ch08-s03`

Do not change or delete any other file. Do not push to `main` or to any other branch. Do not open a pull request.

## Step 4. Report

List the three file paths and one line on how each version differs.
