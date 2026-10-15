# TODO — unverified items

Things that could not be verified from the cloud session (HuggingFace and most
hosts are blocked by the environment's network policy, and ComfyUI is not
running here). Verify these on the actual rig before relying on them. Each item
notes the file it affects and how to confirm it.

## Video post chain (`workflows/video_post_upscale_interp.json` + `scripts/video_post.py`)

ESRGAN frame upscale + RIFE interpolation — the OSS substitute for Topaz Video AI.
Validated and in `workflows/`. Smoke test: an 832×480/49f/16fps clip
→ 1664×960/97f/32fps in one pass; upscaled frame clean.

- [x] **ComfyUI-Frame-Interpolation** loads; `rife47.pth` (20.4 MB) auto-downloads
      on first run (first GitHub endpoint 404s, falls back to the Fannovel16 release).
- [x] **`RIFE VFI` node schema.** class_type `RIFE VFI` (with space) confirmed.
      Live node has extra REQUIRED inputs the scaffold lacked: `dtype` (float32),
      `torch_compile` (**false** — fp8 compile fails on sm_86), `batch_size` (1);
      `scale_factor`/`ckpt_name` are combos (`rife47.pth` is a valid option). All added.
- [x] **`VHS_LoadVideo` schema + video input path.** Confirmed: `video` is a combo
      of input-dir files; the driver stages the clip into `comfyui/input/` and passes
      the bare filename; output 0 is the IMAGE batch.
- [x] **Upscale → interpolate order / VRAM.** Documented order (4x upscale → downscale
      → RIFE) ran fine; GPU stayed light (~2 GB) — no need to swap order on this rig.
- [x] **Target dims.** Default `1664x960` = 2x of 832×480.
- [ ] **H3 clips.** Run one `h3_t2v.py` clip through `video_post.py`. Set `width`/`height`
      to 2x the H3 render size, and confirm that the soundtrack survives the chain.
- [x] **Promotion.** Done — moved to `workflows/`, `_scaffold` stripped, `WORKFLOW_FILE`
      repointed. ComfyUI not restarted (no MCP this session; driver uses the HTTP API).

## Radar follow-ups (`radar/2026-06-03.md`)

- [ ] **Qwen-Image-2.0 (7B)** — open weights were **not** released as of the sweep.
      Re-check <https://huggingface.co/Qwen/Qwen-Image> for a 2.0 weight drop before
      cataloguing.
- [ ] **LTX-2.3 24 GB fit** — vendor/community guides conflict (one claims 8 GB
      with heavy optimization, another pushes 32 GB for fp8 "production quality").
      Confirm the real 24 GB ceiling/quality tradeoff with the fp8 + distilled
      checkpoint on the rig before committing to it.

## LivePortrait expression control — scaffold (`scaffolds/liveportrait_expression.json` + `scripts/liveportrait.py`)

The LoRA-free way to put an **exact** facial expression on a rendered still — the
local analogue of Runway Act-One's expression control, and the precise route the
`direct-performance` STILL mode points at. Runs as a custom node on the production
ComfyUI (:8188): no new environment, and the model is light (fits well under 24 GB). Authored without a GPU/ComfyUI to hand, so every node schema
below is UNVERIFIED. The workflow lives in `scaffolds/` so the MCP does not
auto-register it until validated.

### 1. Install the custom node (into `comfyui/custom_nodes/`) — DONE

- [x] **ComfyUI-AdvancedLivePortrait** cloned from
      `https://github.com/PowerHouseMan/ComfyUI-AdvancedLivePortrait`; `requirements.txt`
      installed into `comfyui/.venv` (only `tyro==0.8.5`, `lmdb`, `shtab`,
      `docstring-parser` were missing — no conflicts).
- [x] **Insightface** already present in the venv (0.7.3), with `onnxruntime` 1.25.1
      exposing the CUDA provider. No build needed.

### 2. Install weights (node auto-downloads) — DONE

- [x] First `ExpressionEditor` run fetched the LivePortrait weights into
      `comfyui/models/liveportrait/` on its own. No `models.yaml` entry — the node
      manages this, not `install_models.py`.

### 3. Verify node schemas — DONE (two scaffold fixes applied)

- [x] **`ExpressionEditor` required inputs** confirmed against the live
      `/object_info`: the FLOAT dials plus **`sample_ratio` and `sample_parts`**, which
      the first scaffold omitted — both are REQUIRED, so ComfyUI rejected the graph
      until they were added (`sample_parts: "All"`). `src_image` is an optional input.
- [x] **Output sockets** are `(image, motion_link, save_exp)` — socket 0 is the image,
      as wired. But the `ExpressionEditor` node also emits a **preview** image with
      `type: "temp"`; the driver's `first_output_path` now filters to `type == "output"`
      so it returns the persisted `SaveImage` file, not the temp preview.
- [x] **Cropping** is internal via `crop_factor`; no separate cropper node needed.

### 4. Smoke test — PASS

- [x] Ran three variants over `refs/her_studio.png` on the rig: each rendered in ~2s
      and saved a distinct `LivePortraitExpr_*.png`. Visually confirmed the dials move
      the face (a legible, restrained suppressed-anger read vs. neutral). Note: small
      values barely register given the ranges (eyebrow -10..15, aaa -30..120, etc.) —
      the example presets were re-scaled to values that actually read.

### 5. Retargeting (Act-One analogue) — VALIDATED, promoted

The same node retargets a **driving performance video** onto the portrait — transfer
a real actor's facial performance, the highest-fidelity local route.

- [x] `workflows/liveportrait_retarget.json` + `scripts/liveportrait_retarget.py`.
      The `AdvancedLivePortrait` node (`src_images` + `driving_images` →
      `retargeting_eyes`/`retargeting_mouth`, `turn_on`) with `VHS_LoadVideo` /
      `VHS_VideoCombine`.
- [x] **Render smoke test — PASS.** Ran the node's bundled `sample/driving_video.mp4`
      onto `her_studio.png`: 178 frames @ 30fps (5.9s) in 30s on the 3090; identity
      held, head motion and expression driven. `VHS_LoadVideo` output 0 is the IMAGE
      batch and the output length tracked the driving clip. Promoted to `workflows/`.

### 6. Promotion of the Expression Editor — DONE

- [x] `workflows/liveportrait_expression.json` (promoted, `_scaffold` stripped);
      `scripts/liveportrait.py` `WORKFLOW` repointed; re-validated the render from the
      `workflows/` path. The MCP sees it — it has no `PARAM_` placeholders, so it runs
      via the driver / `run_workflow`, with no dedicated auto-tool.
- [ ] Add an expression-control capability note in CLAUDE.md and wire the dialed still
      into the short-film workflow as an `h3_fl2v.py` start-frame source (stills-first).
