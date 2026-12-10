# Comfy Makers

Three small tools for making game art with local AI, in one web page on your own PC:

- **Image Maker:** make pictures from text, or edit or redraw a picture. You can try several prompts, LoRA combinations and seeds in one batch, then rate the results with stars.
- **Video Maker:** turn a picture into a short video clip (Wan 2.2).
- **Character Maker:** character picture → turnaround sheet → head turnaround sheet → 3D sculpt (body and head) → optionally wrap your own base mesh onto the sculpt.

It's a thin layer over [ComfyUI](https://github.com/comfyanonymous/ComfyUI). ComfyUI does the AI work; Comfy Makers fills in ComfyUI's recipes, queues the jobs and keeps the results tidy. Only one job runs at a time, so your graphics card never has two big models loaded at once.

Nothing is tied to particular models or LoRAs:
- the model list is `models.json`, and each model's ComfyUI recipe is in `recipes/`;
- LoRAs are read from whatever is in your `ComfyUI/models/loras` folder.

## What you need

- **A graphics card with plenty of memory.** About 12–16 GB is comfortable for pictures; video and 3D like 16 GB or more. NVIDIA is the easiest; AMD works with ComfyUI's AMD builds. Less memory works with the smaller model files (see MODELS.md), just slower.
- **Disk space:** 20–60 GB for the models you pick.
- **ComfyUI**, recent (late 2026 or newer: the 3D nodes are new).
- **Python 3.10 or newer.** On Windows, the portable ComfyUI's own Python works too.
- **Blender 4.2 or newer**, only for the automatic wrap step.

## Setup, step by step (Windows)

1. **Install ComfyUI.** Download the Windows portable version from the ComfyUI releases page (github.com/comfyanonymous/ComfyUI/releases), unzip it, for example to `C:\AI\ComfyUI_windows_portable`, and run `run_nvidia_gpu.bat` once to check it opens in your browser. Close it again.
2. **Update ComfyUI.** Run `update\update_comfyui.bat` in the same folder.
3. **Download models.** Open [MODELS.md](MODELS.md), pick the models you want and put each file in the folder it names, inside `ComfyUI_windows_portable\ComfyUI\models\`.
4. **Get Comfy Makers.** Put this folder **next to** `ComfyUI_windows_portable`, for example `C:\AI\comfy-makers`. With Git: `git clone <this repo's address>`. Or use GitHub's green **Code → Download ZIP** and unzip it.
5. **Start ComfyUI** with `run_nvidia_gpu.bat`, and leave its window open.
6. **Start Comfy Makers:** double-click `start.bat`. Your browser opens `http://localhost:8790`. The top-right corner should say "ComfyUI connected".

Next time, you only need steps 5 and 6.

Mac/Linux: start ComfyUI as usual, then run `./start.sh` (or `python3 makers.py`).

## Using it

- **Image Maker:**
  - Pick a model; a model that's "(not installed)" lists the files it's missing, with download links.
  - Write one or more prompts, with an empty line between prompts.
  - Optionally add LoRA sets: each set is one combination of LoRAs to try.
  - Choose how many seeds, then click **Queue it**.
  - Every prompt runs with every set and every seed.
  - Edit models need a starting picture. With FLUX.3 Klein, call it `<ref_image_0>` in the prompt, e.g. `Edit <ref_image_0>: make it night time`.
- **Video Maker:**
  - Upload a start picture, or in Results click **use as start / reference** on a picture you like.
  - Describe the motion and pick a length.
  - Wan 2.2 makes 16 frames per second; a 5-second clip takes a while (10–40 minutes, depending on your card).
- **Character Maker:**
  - Upload a full-body picture of your character (a plain background helps) **or** a turnaround sheet you already have.
  - It makes:
    - `01_turnaround.png` (front / side facing right / back);
    - `02_head_turnaround.png`;
    - `03_body.glb` and `04_head.glb` (textured 3D sculpts, open them in Blender);
    - and, if you tick wrap, `05_wrapped.glb`.
  - Check each sheet before trusting the 3D: if the three views don't agree (a different arm pose, a missing limb), the sculpt will be wrong too.
  - Re-queue with another seed or a few extra words, e.g. "arms hanging straight down", until the sheet is right.
- **Queue:** one queue for all three makers, so the graphics card does one job at a time.
  - Jobs run top first. Use the arrows to move a job up, down, to the top or to the bottom. The running job stays where it is.
  - **Pause** stops new jobs from starting; the job already running finishes first. **Resume** goes on.
  - **Holding the card for another program** (a game, Blender, a training run): create a file called `card_reserved.txt` in the Comfy Makers folder, with a line saying who is using the card. The queue waits until you delete it.
- **Results:** every batch with its pictures, clips or 3D files.
  - Click a star to rate; ratings are saved in `output/<batch>/ratings.json`.
  - **use as start / reference** sends a result to the Image or Video Maker.
  - Files are in the `output` folder.

## Settings

`settings.json` is created the first time it runs:

| Setting | What it is |
|---|---|
| `comfy_url` | ComfyUI's address (default `http://127.0.0.1:8188`) |
| `port` | this page's port (8790) |
| `blender` | full path to `blender.exe`, for the wrap step, e.g. `C:\\Program Files\\Blender Foundation\\Blender 4.5\\blender.exe` (double backslashes) |
| `free_memory_between_jobs` | ask ComfyUI to unload models after each batch |

## Adding your own model

1. In ComfyUI, build a working workflow, then use **Workflow → Export (API)**. Save the file in `recipes/` as `<name>.json`.
2. Rename the nodes the app fills in (the keys in the JSON):
   - `prompt`: a `CLIPTextEncode` node; its `text` gets your prompt;
   - `negative`: optional;
   - `save`: the save node;
   - for edit models, `ref_image`: a `LoadImage` node;
   - for video models, `start_image`, `i2v` (the node with `length`) and `video` (the node with `fps`).
   - Seeds, steps, cfg, width and height are filled in wherever they appear.
3. Remember to update every link that points at a node you renamed.
4. Add an entry to `models.json`: copy one, then set `recipe`, `kind` (`image`, `edit`, `video`), the files, and `lora_targets` (the loader node(s) LoRAs attach to).

## Character Maker notes

- The turnaround and head turnaround are made by **FLUX.3 Klein** (edit), so that model is required. The 3D step uses **Pixal3D** through ComfyUI's built-in 3D nodes.
- The sheet is split into three equal columns: front, side, back. If you upload your own sheet, keep the three views in one row, equally spaced, with the side view facing right.
- The 3D models are **sculpts**: good shape and colour, but a messy mesh that isn't ready to animate. For a game character you either retopologize them or wrap a clean base mesh onto them. See [docs/WRAPPING.md](docs/WRAPPING.md).

## Licence

The code is MIT (see LICENSE). The AI models are not included and each has its own licence (see MODELS.md). Check them before selling what you make.
