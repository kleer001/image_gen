#!/usr/bin/env python3
"""Video post chain: ESRGAN frame upscale + RIFE interpolation -> HTML gallery.

Drives `workflows/video_post_upscale_interp.json` (validated). RIFE needs the
ComfyUI-Frame-Interpolation custom node; its checkpoint (e.g. rife47.pth) is
fetched on first run. The RIFE node's torch_compile is off — torch.compile fp8
kernels fail on the sm_86 card (see CLAUDE.md / the gpu memory note).

The OSS substitute for Topaz Video AI: takes rendered clips (for example the
H3 drivers' output) and (1) upscales each frame with an installed
ESRGAN model, (2) downscales to a clean target, (3) interpolates with RIFE to
multiply the frame rate for temporal smoothness. Order follows the chain
documented in CLAUDE.md (upscale -> interpolate); see /TODO.md for the VRAM
tradeoff of swapping the two.

Usage:
    video_post.py clip1.mp4 [clip2.mp4 ...] [options]

Options:
    --fps N            source fps of the input clips (default 24, the H3 rate)
    --multiplier N     RIFE frame multiplier; output fps = fps * N (default 2)
    --width / --height target dims after the 4x upscale (default 1664x960 = 2x
                       of an 832x480 render, aspect-preserving)
    --upscale-model    ESRGAN model in models/upscale_models (default 4x-UltraSharp.pth)
    --rife-ckpt        RIFE checkpoint (default rife47.pth)
    --keep             keep the gallery temp dir after exit
"""
import argparse
import json
import shutil
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gallery  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
COMFY_INPUT = REPO / "comfyui" / "input"
COMFY_OUTPUT = REPO / "comfyui" / "output"
SERVER = "http://127.0.0.1:8188"
WORKFLOW_FILE = REPO / "workflows" / "video_post_upscale_interp.json"


def set_input(wf, class_type, key, value):
    """Set inputs[key]=value on the first node of class_type. Never overwrites a link."""
    ids = [nid for nid, n in wf.items() if n.get("class_type") == class_type]
    if not ids:
        raise KeyError(f"workflow has no node of class_type {class_type!r}")
    if isinstance(wf[ids[0]]["inputs"].get(key), list):
        raise ValueError(f"node {ids[0]} input {key!r} is a link, not a literal")
    wf[ids[0]]["inputs"][key] = value


def queue_prompt(workflow):
    body = json.dumps({"prompt": workflow, "client_id": uuid.uuid4().hex}).encode()
    req = urllib.request.Request(f"{SERVER}/prompt", data=body,
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req).read())["prompt_id"]


def wait_for(prompt_id, timeout=1800):
    """Poll history until the prompt completes."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        hist = json.loads(urllib.request.urlopen(f"{SERVER}/history/{prompt_id}").read())
        if prompt_id in hist:
            return hist[prompt_id]
        time.sleep(2)
    raise TimeoutError(f"prompt {prompt_id} did not complete in {timeout}s")


def first_video_path(result):
    """VHS_VideoCombine reports outputs under the 'gifs' key (mp4/webm included)."""
    for node_out in result.get("outputs", {}).values():
        for item in node_out.get("gifs", []):
            fp = item.get("fullpath")
            if fp and Path(fp).exists():
                return Path(fp)
            p = COMFY_OUTPUT / item.get("subfolder", "") / item["filename"]
            if p.exists():
                return p
    raise FileNotFoundError("no video output found in prompt history")


def load_workflow():
    wf = json.loads(WORKFLOW_FILE.read_text())
    # Drop scaffold metadata keys (anything without a class_type) before queueing.
    return {k: v for k, v in wf.items()
            if isinstance(v, dict) and "class_type" in v}


def stage_input(src):
    """Copy an input clip into ComfyUI's input dir so VHS_LoadVideo can read it."""
    src = Path(src).expanduser()
    if not src.exists():
        sys.exit(f"input not found: {src}")
    COMFY_INPUT.mkdir(parents=True, exist_ok=True)
    dst = COMFY_INPUT / src.name
    shutil.copy(src, dst)
    return src.name


def run_post(src, cfg):
    wf = load_workflow()
    name = stage_input(src)
    set_input(wf, "VHS_LoadVideo", "video", name)
    set_input(wf, "UpscaleModelLoader", "model_name", cfg["upscale_model"])
    set_input(wf, "ImageScale", "width", int(cfg["width"]))
    set_input(wf, "ImageScale", "height", int(cfg["height"]))
    set_input(wf, "RIFE VFI", "multiplier", int(cfg["multiplier"]))
    set_input(wf, "RIFE VFI", "ckpt_name", cfg["rife_ckpt"])
    set_input(wf, "VHS_VideoCombine", "frame_rate", int(cfg["fps"]) * int(cfg["multiplier"]))
    pid = queue_prompt(wf)
    return first_video_path(wait_for(pid))


def build_gallery(serve_dir, clips, cfg):
    out_fps = int(cfg["fps"]) * int(cfg["multiplier"])
    cards = [{"src": c["file"],
              "caption": f"<b>{i + 1}</b> · {c['src']}<br>{cfg['width']}x{cfg['height']} · "
                         f"{out_fps}fps (x{cfg['multiplier']} RIFE) · {cfg['upscale_model']}"}
             for i, c in enumerate(clips)]
    gallery.write_gallery(serve_dir, f"Post chain — {len(clips)} clips (upscale + RIFE)",
                          cards, media="video", theme="dark")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("inputs", nargs="+", help="input video clip(s)")
    ap.add_argument("--fps", type=int, default=24, help="source fps of input clips")
    ap.add_argument("--multiplier", type=int, default=2, help="RIFE frame multiplier")
    ap.add_argument("--width", type=int, default=1664, help="target width after upscale")
    ap.add_argument("--height", type=int, default=960, help="target height after upscale")
    ap.add_argument("--upscale-model", default="4x-UltraSharp.pth")
    ap.add_argument("--rife-ckpt", default="rife47.pth")
    ap.add_argument("--keep", action="store_true", help="keep gallery dir after exit")
    args = ap.parse_args()

    if not WORKFLOW_FILE.exists():
        sys.exit(f"missing workflow: {WORKFLOW_FILE}")

    cfg = {
        "fps": args.fps, "multiplier": args.multiplier,
        "width": args.width, "height": args.height,
        "upscale_model": args.upscale_model, "rife_ckpt": args.rife_ckpt,
    }

    serve_dir = Path(tempfile.mkdtemp(prefix="video_post_"))
    clips = []
    for i, src in enumerate(args.inputs):
        print(f"[{i+1}/{len(args.inputs)}] {src} -> {cfg['width']}x{cfg['height']} @ x{cfg['multiplier']}")
        out = run_post(src, cfg)
        local = serve_dir / f"post_{i+1:02d}{out.suffix}"
        shutil.copy(out, local)
        clips.append({"file": local.name, "src": Path(src).name})

    build_gallery(serve_dir, clips, cfg)
    gallery.serve_and_block(serve_dir, keep=args.keep)


if __name__ == "__main__":
    main()
