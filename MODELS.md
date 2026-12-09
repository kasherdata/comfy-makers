# Models: what to download and where to put it

Each model is a few files. Download each file and put it in the ComfyUI folder named on the left: `ComfyUI/models/<folder>/<file>`.
With the portable ComfyUI for Windows, that is `ComfyUI_windows_portable/ComfyUI/models/...`. Files that several models share (like `flux2-vae.safetensors`) only need downloading once.

You don't need all of them. Pick what you'll use:

| If you want... | Download |
|---|---|
| Pictures from text, fast | Z-Image Turbo |
| Pictures + editing pictures, light | FLUX.2 Klein 4B |
| Editing that keeps a person's look (and the **Character Maker**) | FLUX.3 Klein |
| Video from a picture | Wan 2.2 |
| 3D models (**Character Maker**) | Pixal3D |

**Gated models (FLUX.2 Klein 9B, FLUX.3 Klein):** make a free Hugging Face account, open the model's page, read and accept its licence, then the download links work while you're signed in. Read each licence before you sell anything made with it.

**Smaller files for weaker cards:** many of these models also come in smaller `int8`, `fp8` or `fp4` files on the same Hugging Face pages. If you use one, edit the file name in `models.json` and in the model's recipe in `recipes/`.

## Download checklist (each file once)

Several models share files. This list has every file just once, with the models that need it. Download only the rows for the models you want.

| Folder | File | Size | Needed by |
|---|---|---|---|
| `diffusion_models` | [z_image_turbo_bf16.safetensors](https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/diffusion_models/z_image_turbo_bf16.safetensors) | 12.3 GB | Z-Image Turbo |
| `text_encoders` | [qwen_3_4b.safetensors](https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors) | 8.0 GB | Z-Image Turbo, FLUX.2 Klein 4B |
| `vae` | [ae.safetensors](https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/vae/ae.safetensors) | 0.3 GB | Z-Image Turbo |
| `diffusion_models` | [flux-2-klein-4b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/diffusion_models/flux-2-klein-4b.safetensors) | 7.8 GB | FLUX.2 Klein 4B |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors) | 0.3 GB | FLUX.2 Klein 4B, FLUX.2 Klein 9B, FLUX.3 Klein |
| `diffusion_models` | [flux-2-klein-9b.safetensors](https://huggingface.co/black-forest-labs/FLUX.2-klein-9B/resolve/main/flux-2-klein-9b.safetensors) | 18.2 GB | FLUX.2 Klein 9B |
| `text_encoders` | [qwen_3_8b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-9B/resolve/main/split_files/text_encoders/qwen_3_8b.safetensors) | 16.4 GB | FLUX.2 Klein 9B |
| `diffusion_models` | [flux3-image-klein-bf16.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/diffusion_models/flux3-image-klein-bf16.safetensors) | 11.1 GB | FLUX.3 Klein |
| `text_encoders` | [qwen3vl_4b_bf16.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/text_encoders/qwen3vl_4b_bf16.safetensors) | 8.9 GB | FLUX.3 Klein |
| `diffusion_models` | [wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors) | 14.3 GB | Wan 2.2 14B |
| `diffusion_models` | [wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors) | 14.3 GB | Wan 2.2 14B |
| `text_encoders` | [umt5_xxl_fp8_e4m3fn_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors) | 6.7 GB | Wan 2.2 14B |
| `vae` | [wan_2.1_vae.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/vae/wan_2.1_vae.safetensors) | 0.25 GB | Wan 2.2 14B |
| `diffusion_models` | [pixal3d_multiview_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/diffusion_models/pixal3d_multiview_int8_convrot.safetensors) | 5.6 GB | Pixal3D |
| `vae` | [trellis_2_shape_vae_bf16.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/vae/trellis_2_shape_vae_bf16.safetensors) | 1.1 GB | Pixal3D |
| `vae` | [trellis_2_texture_vae_bf16.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/vae/trellis_2_texture_vae_bf16.safetensors) | 0.9 GB | Pixal3D |
| `clip_vision` | [dino_v3_L_naf_fp32.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/clip_vision/dino_v3_L_naf_fp32.safetensors) | 1.2 GB | Pixal3D |
| `background_removal` | [birefnet.safetensors](https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors) | 0.4 GB | Pixal3D |

The sections below list the same files per model.

## Z-Image Turbo (fast, photoreal)

Licence: Apache 2.0 (free, commercial use OK).

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [z_image_turbo_bf16.safetensors](https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/diffusion_models/z_image_turbo_bf16.safetensors) | 12.3 GB |
| `text_encoders` | [qwen_3_4b.safetensors](https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors) | 8.0 GB |
| `vae` | [ae.safetensors](https://huggingface.co/Comfy-Org/Z-Image-Turbo/resolve/main/split_files/vae/ae.safetensors) | 0.3 GB |

## FLUX.2 Klein 4B

Licence: Apache 2.0 (free, commercial use OK).

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [flux-2-klein-4b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/diffusion_models/flux-2-klein-4b.safetensors) | 7.8 GB |
| `text_encoders` | [qwen_3_4b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors) | 8.0 GB |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors) | 0.3 GB |

## FLUX.2 Klein 4B: edit a picture

Licence: Apache 2.0 (free, commercial use OK).

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [flux-2-klein-4b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/diffusion_models/flux-2-klein-4b.safetensors) | 7.8 GB |
| `text_encoders` | [qwen_3_4b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/text_encoders/qwen_3_4b.safetensors) | 8.0 GB |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors) | 0.3 GB |

## FLUX.2 Klein 9B

Licence: FLUX Non-Commercial License (gated: sign in to Hugging Face and accept it on the model page first). Read the licence before selling anything made with it.

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [flux-2-klein-9b.safetensors](https://huggingface.co/black-forest-labs/FLUX.2-klein-9B/resolve/main/flux-2-klein-9b.safetensors) | 18.2 GB |
| `text_encoders` | [qwen_3_8b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-9B/resolve/main/split_files/text_encoders/qwen_3_8b.safetensors) | 16.4 GB |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors) | 0.3 GB |

## FLUX.2 Klein 9B: edit a picture

Licence: FLUX Non-Commercial License (gated: sign in to Hugging Face and accept it on the model page first). Read the licence before selling anything made with it.

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [flux-2-klein-9b.safetensors](https://huggingface.co/black-forest-labs/FLUX.2-klein-9B/resolve/main/flux-2-klein-9b.safetensors) | 18.2 GB |
| `text_encoders` | [qwen_3_8b.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-9B/resolve/main/split_files/text_encoders/qwen_3_8b.safetensors) | 16.4 GB |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors) | 0.3 GB |

## FLUX.3 Klein

Licence: FLUX Kommunity License (gated: sign in to Hugging Face and accept it on the model page first). Read the licence before selling anything made with it.

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [flux3-image-klein-bf16.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/diffusion_models/flux3-image-klein-bf16.safetensors) | 11.1 GB |
| `text_encoders` | [qwen3vl_4b_bf16.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/text_encoders/qwen3vl_4b_bf16.safetensors) | 8.9 GB |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/vae/flux2-vae.safetensors) | 0.3 GB |

## FLUX.3 Klein: edit a picture (best for keeping a person's look)

Licence: FLUX Kommunity License (gated: sign in to Hugging Face and accept it on the model page first). Read the licence before selling anything made with it.

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [flux3-image-klein-bf16.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/diffusion_models/flux3-image-klein-bf16.safetensors) | 11.1 GB |
| `text_encoders` | [qwen3vl_4b_bf16.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/text_encoders/qwen3vl_4b_bf16.safetensors) | 8.9 GB |
| `vae` | [flux2-vae.safetensors](https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy/resolve/main/vae/flux2-vae.safetensors) | 0.3 GB |

## Wan 2.2 14B: picture to video

Licence: Apache 2.0 (free, commercial use OK).

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/wan2.2_i2v_high_noise_14B_fp8_scaled.safetensors) | 14.3 GB |
| `diffusion_models` | [wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/diffusion_models/wan2.2_i2v_low_noise_14B_fp8_scaled.safetensors) | 14.3 GB |
| `text_encoders` | [umt5_xxl_fp8_e4m3fn_scaled.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors) | 6.7 GB |
| `vae` | [wan_2.1_vae.safetensors](https://huggingface.co/Comfy-Org/Wan-2.2/resolve/main/split_files/vae/wan_2.1_vae.safetensors) | 0.25 GB |

## Pixal3D: front/side/back pictures to a 3D model

Licence: MIT (free, commercial use OK).

| Folder | File | Size |
|---|---|---|
| `diffusion_models` | [pixal3d_multiview_int8_convrot.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/diffusion_models/pixal3d_multiview_int8_convrot.safetensors) | 5.6 GB |
| `vae` | [trellis_2_shape_vae_bf16.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/vae/trellis_2_shape_vae_bf16.safetensors) | 1.1 GB |
| `vae` | [trellis_2_texture_vae_bf16.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/vae/trellis_2_texture_vae_bf16.safetensors) | 0.9 GB |
| `clip_vision` | [dino_v3_L_naf_fp32.safetensors](https://huggingface.co/Comfy-Org/Pixal3D/resolve/main/clip_vision/dino_v3_L_naf_fp32.safetensors) | 1.2 GB |
| `background_removal` | [birefnet.safetensors](https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors) | 0.4 GB |

## LoRAs

LoRAs go in `ComfyUI/models/loras/` (sub-folders are fine). The makers list whatever is there; nothing is built in.
A LoRA only works with the model family it was made for (a FLUX.2 Klein 9B LoRA won't work on Z-Image). Civitai and Hugging Face list the base model on each LoRA's page, along with its trigger words: type those into your prompt.
Wan 2.2 LoRAs usually come as a pair (high noise + low noise): add both, the high one with target `high` and the low one with `low`.
