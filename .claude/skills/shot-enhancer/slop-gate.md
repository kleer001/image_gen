# Slop gate — run before emitting

A shot list is not finished until it passes this gate. Read each row against the
shot list you wrote. For every hit, apply the fix and rewrite the shot, then read
the gate again. The gate is mechanical: it does not judge taste, it catches the
tells that read as AI-generated.

| Code | Tell | Cause | Cheapest fix |
|---|---|---|---|
| S1 | Plastic, glossy skin | Character rendered on white; blown highlights | Neutral-gray background, soft directional key, no blown highlights (craft: Skin) |
| S2 | Generic "cinematic" look | Vague style words | Replace with visible light / palette / material instructions (craft: Concrete) |
| S3 | Exaggerated, generic emotion | A mood word instead of behavior | Break the state into behavior + timing + sound + body via `direct-performance` |
| S4 | Busy, noisy frame | Asking for more objects / detail everywhere | Name one focal subject; let the rest fall off; re-render existing objects (craft: Change what is rendered) |
| S5 | Character drifts between shots | Identity restated loosely | Hold identity anchors word-for-word; H3 carries them through `<Picture i>` (or the first frame in FL2V) restated in words |
| S6 | Motion wanders or over-cuts | More than one beat in one shot prompt, or a timeline | One continuous motion per shot; H3 does not read timestamps |
| S7 | Razor-sharp, video-game clean | No lens character | Add restrained grain, sensor noise, mild lens softness, slight chromatic aberration — thin, after light and materials (craft: Restrained finishing) |
| S8 | Camera ignores the direction | The move is only described in words | Name one move with its direction and speed in the prompt ("slow push-in", "pan left"); escalate to `h3_fl2v.py` with first and last frames that frame the start and end of the move |
| S9 | Voice fights the music (H3) | Music left unspecified | For a voice-capture shot, state "no music, only the voice and ambience" |
| S10 | World looks different each scene | No bible, or the bible ignored | Lock the bible; describe only deltas (craft: Obey the bible) |
| S11 | Double-applied cinematic haze | Style suffix written into the prompt | Remove it — the driver appends its own suffix at render time |
| S12 | The shot could belong to any film | The default frame for the beat: centered eye-level medium shot, golden hour, slow push-in | Name the default and replace it with a choice from the story or the bible (craft: Name the default shot) |
| S13 | The list repeats the main move of an earlier list | An escape that worked once, used again by reflex | Read the move log; pick a different kind of move, or state why this film needs it (craft: Name the default shot) |

When every row is clear, the shot list may be emitted.
