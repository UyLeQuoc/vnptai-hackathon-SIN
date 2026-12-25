# First cut of the film, in 3D

This 92-second film was replaced by [`video/pitch/`](../pitch). It is kept because its scenes supply the 3D
pictures on the slides: `render.mjs plates proposal/art/plates.json --w 1920 --clean` draws them again.
It was made with an earlier interface of the prototype, so its app screens are out of date.

Everything is made by the code in this folder: the picture, the music and the sound effects. The voices are AI voices.

| File | Job |
|---|---|
| `treatment.md` | What happens in each chapter, and why |
| `voice.json` | Every spoken line, who says it, its caption and the pause before it |
| `voice.py` | Speaks each line several times, reads the takes back with Whisper, keeps the clearest |
| `timeline.py` | Puts the lines on the beat and finds when each word starts |
| `font.py` | Turns the letters into outlines |
| `assets.mjs` | Photographs the running prototype and checks what the real rules answer |
| `engine.js` | Lights, lenses, materials and solid letters. Motion blur, focus and soft shadows come from averaging many draws |
| `film.js` | The eight chapters. Every frame depends only on the time, so any frame can be drawn alone |
| `score.py` | Music and sound effects, written in numpy, mixed under the voice |
| `index.html`, `render.mjs` | Draw the frames in headless Chrome and encode them with FFmpeg |

## Build

The work folder stays outside the repository. It holds `node_modules/three`, `assets/` and the voice takes.

```sh
export ST_FILM="${TMPDIR}st-film"; VOICE="${TMPDIR}st-voice"; mkdir -p "$ST_FILM/assets"
npm install --prefix "$ST_FILM" three@0.188.0
python3.12 -m venv "$VOICE/venv" && "$VOICE/venv/bin/pip" install vieneu==3.9.1 scipy soundfile fonttools
PY="$VOICE/venv/bin/python"

$PY video/film3d/font.py Inter-Variable.ttf "$ST_FILM/assets/inter.json"
node video/film3d/assets.mjs "$ST_FILM/assets"
$PY video/film3d/voice.py "$VOICE/takes" --takes 5
$PY video/film3d/timeline.py "$VOICE/takes" "$ST_FILM/assets"
node video/film3d/render.mjs still 1 --marks | head -1 > "$ST_FILM/assets/marks.json"
$PY video/film3d/score.py "$ST_FILM/assets"
node video/film3d/render.mjs film film3d.mp4 --fps 60 --n 20 --jobs 4 --crf 19
```

On an Apple laptop the last step took 100 seconds. `render.mjs still 7.4,32` draws single frames.

A new voice run gives slightly different takes. "Khoan đã!" was cut by hand from a longer take.

## What is real in it

- The Hà Tĩnh case (VND 921 million) and the 24-hour rule are cited on screen. Sources: [S13] and [S1] in
  [`proposal/brief.md`](../../proposal/brief.md).
- The app screens are screenshots of our prototype. The one, two and three pieces of evidence are what the rules return.
- 5 and 21 of 29 come from test set B: see [`eval/README.md`](../../eval/README.md). The cases are synthetic.
- Mr Hòa, Mrs Lan and every name on the screens are fictional. The film says so.
