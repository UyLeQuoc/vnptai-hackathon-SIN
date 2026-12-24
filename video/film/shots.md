# Film scenes for the demo video

About 24 seconds of AI-generated film: three opening clips and one closing clip. Everything between them is
the real prototype. Save finished clips here as `01.mp4` to `04.mp4` (git-ignored).

## Rules

- All people are fictional. Never re-create a published case or a real victim.
- The scammer is only a voice on the phone. No police uniform, badge, court paper, real bank or logo.
- On screen for the whole scene: "Cảnh dựng bằng AI, nhân vật hư cấu".
- 16:9, 1080p, no text inside the picture, no music. No watermark in the final file.
- One person acts per shot. No typing, writing or readable phone screen: AI video gets these wrong.

## Story

The first line sounds harmless. Ten seconds later the same line comes out of her mouth, and the viewer
understands that it was never hers.

| Clip | Seconds | Picture | Line |
|---|---:|---|---|
| 01 | 8 | Bà Lan, 64, at her kitchen table. Phone lies on the table, on speaker. She listens | Voice, calm man: "Ngân hàng hỏi thì bác cứ nói chuyển cho con làm nhà nhé." |
| 02 | 5 | Close on her face. She looks towards the door, checking that nobody is home | Voice: "Đừng kể với ai trong nhà." |
| 03 | 5 | She sits up and rehearses quietly, to nobody | Bà Lan: "Tôi chuyển cho con làm nhà." |
| cut | | Black for half a second, then "Khoan đã!", then the prototype on the same sentence | |
| 04 | 6 | Later, daylight. The phone lies face down. Her daughter sits beside her; Bà Lan breathes out | None |

## Fast version: one clip, no reference pictures

One 18-second clip holds the whole opening, so there is nothing to keep consistent between clips. The lead
cuts it into `01.mp4` to `03.mp4`. Skip clip 04; the video closes on a card instead.

```text
Horizontal 16:9, 18 seconds, 3 shots, only hard cuts, live-action drama. No subtitles, no on-screen text, no logo, no music.
PERSON: Lan, an ordinary Vietnamese woman of 64, plain kind face, normal wrinkles, short grey-black hair, faded plain dark-green home blouse. Exactly one person in the picture, the same in all shots.
PLACE: a small clean modern Vietnamese family kitchen. Window with soft morning light on the LEFT, doorway on the RIGHT, a wooden table with a glass of tea and a phone lying flat, screen dark. Nothing on the table moves.
CAMERA: stands still, 50 mm lens, background slightly softer than the face. Neutral white, no filter look.
SHOT 1, 0 to 8 s: waist shot across the table. Lan looks down at the phone and listens, mouth closed, nods once slowly. From the phone speaker a calm polite man of about 40, northern Vietnamese, says once: "Ngân hàng hỏi thì bác cứ nói chuyển cho con làm nhà nhé."
SHOT 2, 8 to 12 s: close on her face, mouth closed. Her eyes go to the doorway, then back down, worried. The man, lower: "Đừng kể với ai trong nhà."
SHOT 3, 12 to 18 s: waist shot. She sits up, looks past the camera and says once, quietly, like practising: "Tôi chuyển cho con làm nhà." Then her mouth closes and she stays still.
SOUND: quiet kitchen, no music.
```

## Prompts for separate clips

Make the portrait first and choose the plainest face. Attach the same portrait and the same empty kitchen
to every clip, and keep the PERSON, PLACE and LIGHT lines word for word.

**Portrait, 3:4**

```text
An ordinary Vietnamese woman of 64, retired, photographed at home on a normal morning. A plain, kind, slightly long face, not groomed, small eyes, light olive-brown skin with normal wrinkles, one even matte tone. Short grey-black hair, a little flat. Normal body proportions. A plain dark-green short-sleeved home blouse, faded from washing. Everyday photo taken by a relative with a phone at chest height from two metres away, from the waist up, looking at someone beside the camera, mouth closed. Soft window light, neutral colours. No text, no logo.
```

**Kitchen, 16:9, empty**

```text
A small, clean, modern Vietnamese family kitchen. On the LEFT a window with soft morning light; in the middle a plain wooden table with a glass of tea and a phone lying flat, screen dark; on the RIGHT a doorway to the hall. Eye-level phone photo, slightly untidy, really lived in, not an advertisement. Neutral whites, no filter look. No people, no text, no logo, no calendar.
```

**Lines shared by clips 01 to 03**

```text
Horizontal 16:9, one continuous shot, live-action drama. No subtitles, no on-screen text, no logo, no music.
PERSON: attached picture 1 is Lan, 64, dark-green blouse. Copy the face, hair and clothes exactly, plain and ordinary. Exactly one person in the picture.
PLACE: attached picture 2. Window on the LEFT, doorway on the RIGHT.
CAMERA: stands still, 50 mm lens, background slightly softer than the face, every object still recognisable.
LIGHT: soft window light from the LEFT; the face is the best lit part, neutral white.
```

**Clip 01, 8 seconds**

```text
SHOT: waist shot from across the table. Lan sits behind the table, looking down at the phone that lies flat and does not move.
ACTION: she does not speak and hardly moves; she nods once, slowly, near the end.
SOUND: from the phone speaker, a calm polite man of about 40, northern Vietnamese, says once: "Ngân hàng hỏi thì bác cứ nói chuyển cho con làm nhà nhé." Quiet kitchen.
```

**Clip 02, 5 seconds**

```text
SHOT: close on Lan's face and shoulders.
ACTION: she turns her eyes to the doorway at the RIGHT edge, then back down. Mouth closed. Worried, small expression.
SOUND: the same man's voice from the phone, lower: "Đừng kể với ai trong nhà." Quiet kitchen.
```

**Clip 03, 5 seconds**

```text
SHOT: waist shot, slightly closer than clip 01.
ACTION: Lan sits up a little, looks ahead past the camera, and says once, quietly, like someone practising, in northern Vietnamese: "Tôi chuyển cho con làm nhà." Then the mouth closes and she stays still.
SOUND: only her voice and the quiet kitchen.
```

**Clip 04, 6 seconds.** Use the shared lines, but write "exactly two people" and add picture 3: the
daughter, about 38, plain light-blue shirt.

```text
SHOT: wide shot of the table. The phone lies face down. Lan sits at the LEFT, her daughter at the RIGHT, still, looking at her mother.
ACTION: only Lan moves: her shoulders drop as she breathes out. Nobody speaks.
SOUND: quiet kitchen, a motorbike far away.
```

If the Vietnamese speech is wrong, keep the picture and record the lines with a phone (family or friends,
with their agreement).

## Check every clip

Same face and blouse, normal hands, one person (two in clip 04), exact words, nothing readable, no logo.

The method (plain faces, reference pictures, one actor per shot) follows the free guide by the YouTube
channel Ông Chú MMO: <https://youtu.be/2Fd10z48bHI>. Story and prompts are our own.
