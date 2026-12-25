# The pitch film

Watch it: <https://youtu.be/uCkspYqLQYo>

100 seconds, 1920 × 1080, 60 frames a second, spoken in Vietnamese with English captions.
The app on screen is the interface of [`prototype/`](../../prototype), rebuilt as live HTML so that it can move.
The picture, the music and the sound effects are made by the code in this folder. The voices are AI voices.

![Twelve frames of the film](frames.jpg)

| File | Job |
|---|---|
| `voice.json` | Every spoken line, who says it, its English caption and the pause before it |
| `voice.py` | Speaks each line several times, reads the takes back with Whisper, keeps the clearest |
| `timeline.py` | Puts the lines on the beat (104 a minute) and finds when each word starts |
| `stage.js` | Easing, springs, soft light behind the scenes, and the 3D phone: a three.js body with a live HTML screen |
| `film.js`, `film.css` | The twelve scenes, among them the VNPT AI products planned for Round 2. Every frame depends only on the time, so any frame can be drawn alone |
| `score.py` | Music and sound effects, written in numpy, placed on the cuts and kept under the voice |
| `index.html`, `render.mjs` | Draw the frames in headless Chrome and encode them with FFmpeg. Motion blur averages four draws a frame |

## Build

The work folder stays outside the repository. It holds `assets/` and the voice takes.

```sh
export ST_PITCH="${TMPDIR}st-pitch"; VOICE="${TMPDIR}st-voice"; mkdir -p "$ST_PITCH/assets"
npm install --prefix "${TMPDIR}st-film" three@0.188.0      # or set ST_THREE to an installed copy
python3.12 -m venv "$VOICE/venv" && "$VOICE/venv/bin/pip" install vieneu==3.9.1 scipy soundfile
PY="$VOICE/venv/bin/python"

$PY video/pitch/voice.py "$VOICE/p1" --takes 5
$PY video/pitch/timeline.py "$VOICE/p1" "$ST_PITCH/assets"
node video/pitch/render.mjs marks                          # when each move happens, for the sound effects
$PY video/pitch/score.py "$ST_PITCH/assets"
node video/pitch/render.mjs film proposal/dist/SecondThought_Demo.mp4 --sub 4 --jobs 8 --crf 17
```

`render.mjs still 7.4,32` draws single frames. For a quick draft add `--fps 30 --sub 1 --dsf 1`.
A new voice run gives slightly different takes, and the pictures follow the new timing.

## What is real in it

- The Hà Tĩnh case (VND 921 million) and the 24-hour rule are cited on screen. Sources: [S13] and [S1] in
  [`proposal/brief.md`](../../proposal/brief.md).
- The one, two and three pieces of evidence are what the rules in [`engine/`](../../engine) return for those steps.
- 0, 5 and 21 of 29 come from test set B: see [`eval/README.md`](../../eval/README.md). The cases are synthetic.
- SmartBot, SmartVoice and SmartReader are shown as planned for Round 2 and not connected yet.
- Mr Hòa, Mrs Lan, Mr Minh and every name on the screens are fictional. The film says that it is a simulation with AI voices.

## Style

We studied how recent product launch films are paced: one idea per shot, large type timed to the voice, the
interface as the main character. No footage, sound, text or code was taken from them.
Style references: [Raycast Glaze](https://x.com/raycast/status/2029180822838759703),
[Claude Cowork](https://x.com/claudeai/status/2010805682434666759),
[ChatGPT Atlas](https://x.com/OpenAI/status/1980685602384441368).
