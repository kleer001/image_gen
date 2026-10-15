# ROADMAP — buildable next steps

Forward-looking backlog for taking this stack from "image gen + scaffolded video"
to the full render → identity-lock → finish pipeline the Seedance-style workflow
implies, built entirely on local OSS. This is the *what could be built* list;
`TODO.md` is the separate *confirm-on-rig* checklist for things already scaffolded.

Priority key: **P1** unblocks the core video pipeline · **P2** rounds out the
Seedance-parity feature set · **P3** polish / hygiene.

---

## Video pipeline completion

- [ ] **P1 — Render-through-finish.** Add a `--post` flag (or a thin meta-driver)
      so `h3_t2v.py` / `h3_fl2v.py` / `h3_ref2v.py` can hand their output clips
      straight to `video_post.py` — one command from prompt to upscaled/interpolated
      clip. Carry the H3 soundtrack through the post chain.
- [ ] **P2 — Cloneable voice.** H3 makes voice in the same pass, but the voice is
      not cloneable. For a consistent per-character voice: **voice_loom** (sister
      repo, `omnivoice` voice-clone TTS) → audio-driven lip-sync (**EchoMimicV3**
      lightest, or Sonic) on a character frame. Reference: radar digest.
- [ ] **P3 — Long shots.** H3 clips are short. Chain `h3_fl2v.py` clips end frame to
      start frame for a longer continuous shot, and check the seam.

## Character / identity tooling (the front half of the workflow)

- [x] **P1 — Character reference-sheet generator.** Done via FLUX.2 Klein 9B
      (`scripts/flux2_character_sheet.py`, isolated `:8189` instance): a t2i seed on
      neutral-gray + soft key, then reference-locked edits for a front/profile/back/
      face turnaround — emits the `reference:` image the video drivers consume.
      Identity-lock is Klein reference-edit, not Kontext.
- [ ] **P2 — Outfit swap.** A Kontext recipe/workflow for "put outfit X onto
      character Y" (the video's outfit-swap skill), with a note to carry tattoos/
      markings explicitly in the prompt.
- [x] **P2 — Install skin-realism LoRAs.** Done: `aidmaRealisticSkin` ("No plastic")
      and `PortraitEngine-v2.0-Flux` installed + cataloged. Fills the realism gap
      (style-heavy LoRA library had no skin detailer). Note: these target **Flux.1-dev**
      workflows — the FLUX.2 Klein character sheet doesn't load Flux.1 LoRAs.
- [ ] **P2 — Multi-plate scene composition.** A driver that takes character +
      outfit + location plates and composes a scene through `h3_ref2v.py`
      `<Picture i>` references (up to 9) — the open analog to Seedance's
      `@image1..@imageN` conditioning.
- [ ] **P2 — `.char` character files (OmniChar).** One portable file per character:
      face, body and outfit references in fixed order, a locked description, a voice
      clip, an optional LoRA. A packaging format, not a new identity model — likeness
      still comes from FLUX.2 multi-ref and H3 reference-to-video. The
      [ComfyUI-Omnichar](https://github.com/omnichar/ComfyUI-Omnichar) node and
      `omnichar-sdk` are installed in `comfyui_flux2/` and `comfyui_h3/`; files live in
      `models/characters/` (`sia.char` is the upstream sample). Validated on CPU only
      (Load → Decode → Split over the API). To adopt: give `h3_ref2v.py` and
      `flux2_klein_edit.py` a `--char` flag that reads refs, description and voice via
      `omnichar-sdk`, then run one GPU render per driver. Optional: Omnichar Studio's
      continuity score (SFace + YuNet + DINOv2-base, ~385 MB) as a drift metric.

## Prompt / skill layer (the actual "skills" from the video)

- [ ] **P2 — Shot-prompt skill.** A Claude skill (or prompt-template module) that
      emits H3-formatted shot prompts with the camera + atmospheric-depth +
      handheld conventions baked in — the local analog of the creator's "skills".
      Include a camera vocabulary (Dutch angle, operator shake, push-in, dolly) and
      reference-tagging.
- [ ] **P3 — Storyboard → video bridge.** Take an approved storyboard sheet and
      auto-generate the matching video shot list (panels become start frames /
      references), so the storyboard and video drivers chain.

## Camera control

- [ ] **P3 — Handheld/operator-shake for H3.** The stack has no camera-motion LoRA
      for H3. Capture a reusable prompt fragment, and track whether an H3
      motion-control LoRA / node lands (radar).

## Delivery / review UX

- [ ] **P2 — Unify the HTML galleries.** `storyboard.py` and `video_post.py` each
      hand-roll a near-identical gallery. Extract one shared
      `gallery.py` helper (grid + figure/caption + serve + open-in-browser); the
      two drivers already duplicate `free_port` / `serve` / `open_in_browser` too.
      Real DRY win and one place to improve review UX.
- [ ] **P3 — Post-chain before/after.** Side-by-side source vs. upscaled+interpolated
      in the gallery; add download links and per-clip re-roll.

## Catalog / infra hygiene

- [ ] **P3 — Refresh INDEX.md.** Dated `2026-05-08`; add hand-written notes for
      new models (the sync hook appends unindexed files, but video models want
      hand-written VRAM/wrapper notes).
- [ ] **P3 — Dedupe FilmNoir LoRA.** `INDEX.md` flags `ClassicNeoFilmNoir-Flux` and
      `FilmNoir-v1-Flux` as the same model (same CivitAI versionId). Remove one.
- [x] **P3 — Periodic radar cadence.** Done: `UPDATE.html` is the Claude-facing
      update-sweep runbook (extends the radar to cover **workflows** too); a
      `SessionStart` hook (`scripts/check_sweep_due.py`) nudges when the newest
      `radar/` digest is > 7 days old, and `scripts/update_sweep.sh` drives an
      unattended weekly `claude -p` run via cron.

## Validation (once the stack is up)

- [ ] **P1 — End-to-end smoke.** With `imggen` running, push one 1-shot render
      through each driver (`h3_t2v.py`, `h3_fl2v.py`, `h3_ref2v.py`, then `video_post.py`)
      to confirm the live path, not just the Python logic (which is unit-smoke-tested).
