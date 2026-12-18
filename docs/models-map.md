# Model files and their folders

[← Back to the README](../README.md)

For users who keep their model files in a shared folder (for example read by ComfyUI through `extra_model_paths.yaml`).

- **A file with another name:** no link on the disk needed. Open the gear window ▸ Model Links, click the file's row and pick your own file with **Link**. This works for every file ComfyUI lists (diffusion models, text encoders, VAEs, LoRAs, upscale, Cut out and SAM models), wherever the folder is.
- **Two exceptions need the exact path below:** the live preview decoders (`models/vae_approx`, ComfyUI finds them by their name) and the folder `models/kandinsky-sr-bundle` (see [Kandinsky ImageSR bundle](#kandinsky-imagesr-bundle)).
- **Symlink or junction:** put a link at the path below that points to your file. The link's name must be the name listed here; your own file can keep its name. Restart ComfyUI afterwards (it reads model folders only at start).

The same list as plain text, one file per line, for comparing: [models-map.txt](models-map.txt). Downloads: [Model downloads](model-downloads.md). Paths are relative to your ComfyUI folder.

## Fibo 2.0

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/fibo2_edit_turbo_int8_convrot.safetensors` | Diffusion model | required | 8.4 GB | all functions | `1f6fa7c499191f405467123f655f11762661eaa5bd479d1da8f161398ef72c3b` |
| `models/text_encoders/qwen3vl_4b_int8_convrot.safetensors` | Text encoder | required | 4.9 GB | all functions | `32de113cbf8282b02cbff0794b637b9d6676da09314a1db5a30bcea9bf4ee01c` |
| `models/vae/flux2-vae.safetensors` | VAE | required | 336 MB | all functions | `d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5` |
| `models/upscale_models/4x-UltraSharpV2.safetensors` | Upscale model | required | 140 MB | Upscale | `2b5db674aa8f3864a696dccd1d07d7cc0500fbf220f35044cd30eee9a7f971a7` |
| `models/vae_approx/taef2_decoder.pth` | Preview decoder | optional | 3 MB | live preview | `0a44a31e1ae59eb9dbf9359d24942fd3ef5928162c1800d97a28c61d51be0ab5` |

## Flux 2 Klein

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/flux-2-klein-9b_int8_convrot.safetensors` | Diffusion model | required | 9.4 GB | all functions | `bd041cec0d7955d6fcbaef952ba6ebe37af9f7d032ec927657e7777f21f5c522` |
| `models/text_encoders/qwen3vl_4b_int8_convrot.safetensors` | Text encoder | optional | 4.9 GB | Enhance my Prompt with LLM, Describe Canvas, Describe Multi Image Slot, Sketch to image, Scribble on photo, Scribble with reference | `32de113cbf8282b02cbff0794b637b9d6676da09314a1db5a30bcea9bf4ee01c` |
| `models/text_encoders/qwen_3_8b_fp8mixed.safetensors` | Text encoder | required | 8.7 GB | all functions | `abad16806e0cbabc54e0325d6565847443fe396d5f0be38bb3cd3fe75a1201d6` |
| `models/vae/flux2-vae.safetensors` | VAE | required | 336 MB | all functions | `d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5` |
| `models/loras/Flux 2/ultra_real_v4.safetensors` | LoRA | required | 166 MB | Upscale, Refine Image | `df2307852d99e103917e6bc60e58da8971769bf716dee443f10b201fcee6ca18` |
| `models/vae_approx/taef2_decoder.pth` | Preview decoder | optional | 3 MB | live preview | `0a44a31e1ae59eb9dbf9359d24942fd3ef5928162c1800d97a28c61d51be0ab5` |

## Flux 3 Klein

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/flux3-image-klein-int8-convrot.safetensors` | Diffusion model | required | 5.8 GB | all functions | `847d8933548afd93df4af2cac2498e70891bf28d9dae06d695f536992e168fe2` |
| `models/diffusion_models/seedvr2_3b_int8_convrot.safetensors` | Diffusion model | optional | 3.5 GB | SeedVR2 pre-cleaning in Upscale | `c3dec8bcc5916843a8a858572970597462e1f2dc598d6dfd818f6cd40f53a157` |
| `models/text_encoders/qwen3.5_9b_flux3_prompt_upsampler_w4a8.safetensors` | Text encoder | required | 6.7 GB | Remove Selection | `e5d85a7421d197bf5a12474511936ecabce19a833252f16e9310a983194a4458` |
| `models/text_encoders/qwen3vl_4b_int8_convrot.safetensors` | Text encoder | required | 4.9 GB | all functions | `32de113cbf8282b02cbff0794b637b9d6676da09314a1db5a30bcea9bf4ee01c` |
| `models/vae/flux2-vae.safetensors` | VAE | required | 336 MB | all functions | `d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5` |
| `models/vae/seedvr2_ema_vae_fp16.safetensors` | VAE | optional | 501 MB | SeedVR2 pre-cleaning in Upscale | `20678548f420d98d26f11442d3528f8b8c94e57ee046ef93dbb7633da8612ca1` |
| `models/loras/Flux 3/flux-3-image-klein-outpaint.safetensors` | LoRA | required | 161 MB | Expand Image | `25385da7f6bfac0c18513e52729dc29f96cda543f0d086df9e5dda3842dede83` |
| `models/loras/Flux 3/flux-3-image-klein-restore.safetensors` | LoRA | required | 161 MB | Upscale, Refine Image | `7b758f5c1d494da7675dbebd8309f36c3dcaf4aa67a3349f667403c7a681187e` |
| `models/upscale_models/4x-UltraSharpV2.safetensors` | Upscale model | required | 140 MB | Upscale | `2b5db674aa8f3864a696dccd1d07d7cc0500fbf220f35044cd30eee9a7f971a7` |
| `models/vae_approx/taef2_decoder.pth` | Preview decoder | optional | 3 MB | live preview | `0a44a31e1ae59eb9dbf9359d24942fd3ef5928162c1800d97a28c61d51be0ab5` |

## Ideogram 4

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/ideogram4_int8_convrot.safetensors` | Diffusion model | required | 9.6 GB | all functions | `a9164002943463b4c7b2abd88c82a488c088acc35762651e4d8604d6ce4a163d` |
| `models/diffusion_models/ideogram4_unconditional_int8_convrot.safetensors` | Diffusion model | required | 9.6 GB | all functions | `cd03ed94f244c9cb705e7d30ca0f40b5f5b004bb20674117adff88d16416c23d` |
| `models/text_encoders/qwen3vl_8b_int8_convrot.safetensors` | Text encoder | required | 9.4 GB | all functions | `8bfd0f6e12abf2d2d697ecc888e5e90b0d6741d6708f05799f53afa560452e8f` |
| `models/vae/flux2-vae.safetensors` | VAE | required | 336 MB | all functions | `d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5` |

## Ideogram 4.6

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/ideogram_4.6_int8_convrot.safetensors` | Diffusion model | required | 9.6 GB | all functions | `065b12b2ccd96cf7a79a89d8bb8bd932e7fd756b24ed249c980d1a712042d5af` |
| `models/text_encoders/qwen3vl_8b_int8_convrot.safetensors` | Text encoder | required | 9.4 GB | all functions | `8bfd0f6e12abf2d2d697ecc888e5e90b0d6741d6708f05799f53afa560452e8f` |
| `models/vae/flux2-vae.safetensors` | VAE | required | 336 MB | all functions | `d64f3a68e1cc4f9f4e29b6e0da38a0204fe9a49f2d4053f0ec1fa1ca02f9c4b5` |
| `models/loras/qwen3vl_8b_ideogram_4.6_magic_prompt_lora_bf16.safetensors` | LoRA | required | 840 MB | Text to Image, Edit, Fill Selection, Multi image edit, Remove Selection, Expand Image | `6619532aa6cd3ee869a5efeb7f808b35fbdf48c0e96e52bcba24fdcedf2670c0` |

## Kandinsky ImageSR 2.0

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/Kandinsky-ImageSR-2.0-W4A8-ConvRot.safetensors` | Diffusion model | required | 2.3 GB | all functions | `230402d7e2fb34a3b1babc8bb2f6df7cf4a5e001f72f2a9f063cc4fae6d064fd` |
| `models/kandinsky-sr-bundle/model_index.json` | Settings | required | 1 KB | all functions | `30b0f0c5820935680b243b3b1e388cc57db06f2cfa2d41f091ebcb99b29bbab7` |
| `models/kandinsky-sr-bundle/transformer/config.json` | Settings | required | 1 KB | all functions | `6ea93df1a9e2279ca858862bbe1b03b1c3fa4568c1c26961022005b0b550bf9f` |
| `models/kandinsky-sr-bundle/vae/config.json` | Settings | required | 1 KB | all functions | `d37d708148a6d63f00080f2e9ab67904de8a52cb75b2601b1ca9dbd3674850a1` |
| `models/kandinsky-sr-bundle/vae/diffusion_pytorch_model.safetensors` | VAE | required | 168 MB | all functions | `f5b59a26851551b67ae1fe58d32e76486e1e812def4696a4bea97f16604d40a3` |

## Krea 2 Turbo

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/krea2_turbo_int8_convrot.safetensors` | Diffusion model | required | 13.5 GB | all functions | `8e4eeda70dd5037ab1ba2bef6b417f9f901e26093117cf397f741fc1fdaaf3f1` |
| `models/text_encoders/qwen3vl_4b_int8_convrot.safetensors` | Text encoder | required | 4.9 GB | all functions | `32de113cbf8282b02cbff0794b637b9d6676da09314a1db5a30bcea9bf4ee01c` |
| `models/vae/qwen_image_vae.safetensors` | VAE | required | 254 MB | all functions | `a70580f0213e67967ee9c95f05bb400e8fb08307e017a924bf3441223e023d1f` |
| `models/vae_approx/lighttaew2_1.safetensors` | Preview decoder | optional | 45 MB | live preview | `8666e769f449f2d955651564bcadb0c5e12461b50480e67b7241f32c15f11a19` |

## MiniMax H3 Image

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/minimax_h3_image_pruned_int8_convrot.safetensors` | Diffusion model | required | 21.0 GB | all functions | `83eb140f1ff95c068f8a6886e6d3f3d0d4ab2e07bb2fe6d2ef992a51146ee622` |
| `models/text_encoders/qwen3.5_9b_w4a8_gptq.safetensors` | Text encoder | optional | 7.3 GB | Enhance my Prompt with LLM, Describe Canvas, Describe Multi Image Slot | `4cc6a1543ad2061806da46f35f90cadb4801dcba246c44782cf42ec0feb6407c` |
| `models/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors` | Text encoder | required | 15.7 GB | all functions | `35a88d51044231fe332301d7a62aa81e3f2cba62febeb446e2c1e3e0ef76f2c6` |
| `models/vae/minimax_h3_image_vae_fp16.safetensors` | VAE | required | 1.2 GB | all functions | `d80e9c2e5cfc9844869961ff5a58c9a9e52182df6bfb30b26018dd7f348721af` |
| `models/loras/MiniMax/minimax-h3-image-outpaint.safetensors` | LoRA | optional | 155 MB | Expand Image, Fill Selection | `e13aca490c30a92b2577406940ace9007045cb3a41c738d6ab6e81ac5422ec76` |

## MOSS Image

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/moss_image_sft_int8_convrot.safetensors` | Diffusion model | required | 5.4 GB | all functions | `b4d1475bc7eeffd7b809e82ea13a1fba1fb85c4e18365af3813722faa5c0fe4f` |
| `models/text_encoders/qwen3.5_9b_w4a8_gptq.safetensors` | Text encoder | required | 7.3 GB | all functions | `4cc6a1543ad2061806da46f35f90cadb4801dcba246c44782cf42ec0feb6407c` |
| `models/vae/flux2-vae_small.safetensors` | VAE | required | 250 MB | all functions | `d8d52ba036475f5fb07c8b435e176d3d97ebfa82f0d1a1c317f9cc1e25bd013b` |
| `models/loras/Moss/lenovo_moss.safetensors` | LoRA | required | 65 MB | Text to Image | `f28ab12e33e60146c8740a86730385cf5ba488e9f6eda50b14383d6ddbf300fb` |
| `models/loras/Moss/lora_dmd2.safetensors` | LoRA | optional | 1.2 GB | Turbo LoRA | `7683fe1fb51f73f5d690f24dd6b7f46f31ab9a9873729a854ac5c9a420ffe6f2` |
| `models/vae_approx/taef2_decoder.pth` | Preview decoder | optional | 3 MB | live preview | `0a44a31e1ae59eb9dbf9359d24942fd3ef5928162c1800d97a28c61d51be0ab5` |

## Qwen Image 2.1

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/qwen_image_2.1_int8_convrot.safetensors` | Diffusion model | required | 7.3 GB | all functions | `cb74113cb03faecd79611b01fd7fd642f0aa60d6f0b95086abee214d75eaa57d` |
| `models/text_encoders/qwen3.5_9b_w4a8_gptq.safetensors` | Text encoder | optional | 7.3 GB | Enhance my Prompt with LLM, Describe Canvas, Describe Multi Image Slot, Sketch to image, Scribble on photo, Scribble with reference | `4cc6a1543ad2061806da46f35f90cadb4801dcba246c44782cf42ec0feb6407c` |
| `models/text_encoders/qwen3vl_8b_int8_convrot.safetensors` | Text encoder | required | 9.4 GB | all functions | `8bfd0f6e12abf2d2d697ecc888e5e90b0d6741d6708f05799f53afa560452e8f` |
| `models/vae/qwen_image_2.1_vae_bf16.safetensors` | VAE | required | 676 MB | all functions | `bb21f7473051e1ac368515dd3f2e15cd44d7a11748ee8823e1ddca3e4876b7c9` |
| `models/loras/qwen/qwen_image_2.1_turbo_lora_avg_rank_178_bf16.safetensors` | LoRA | optional | 913 MB | Turbo LoRA | `208dd43250e1e01467ba190572ae2e7107a7870ec1ff026bc65f791fa1e80e95` |
| `models/vae_approx/taeqi2_1_decoder.pth` | Preview decoder | optional | 15 MB | live preview | `53c2212f4ea6c8ad06a30d4969d891f80339ff87bb3f77fe793848613d3a9042` |

## Z-Image Turbo

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/diffusion_models/z_image_turbo_int8_convrot.safetensors` | Diffusion model | required | 6.2 GB | all functions | `be517ebd47c912a5626a588e1aeea43e6be4a43c0cdcd2b48a2a780d9f358635` |
| `models/text_encoders/qwen_3_4b_fp8_mixed.safetensors` | Text encoder | required | 5.6 GB | all functions | `72450b19758172c5a7273cf7de729d1c17e7f434a104a00167624cba94f68f15` |
| `models/vae/ae.safetensors` | VAE | required | 335 MB | all functions | `afc8e28272cd15db3919bacdb6918ce9c1ed22e96cb12c4d5ed0fba823529e38` |

## Cut out models

| Path inside ComfyUI | Kind | Needed | Size | Used for | SHA-256 |
|---|---|---|---|---|---|
| `models/background_removal/birefnet.safetensors` | Background removal | optional | 444 MB | Cut out (BiRefNet) | `9ab37426bf4de0567af6b5d21b16151357149139362e6e8992021b8ce356a154` |
| `models/background_removal/rmbg-2.0.safetensors` | Background removal | optional | 885 MB | Cut out (RMBG-2.0) | `566ed80c3d95f87ada6864d4cbe2290a1c5eb1c7bb0b123e984f60f76b02c3a7` |
| `models/diffusion_models/rmbg3_int8_convrot.safetensors` | Diffusion model | optional | 8.4 GB | Cut out (RMBG-3.0) | `bc29b9a87ed378596c5ca5bc0c5bdfaa8aabc8415d33f3c767f9a3cbd9fd566d` |
| `models/checkpoints/sam3.1_multiplex_fp16.safetensors` | Segmentation model | optional | 1.7 GB | Cut out (SAM 3, select by click) | `9ba99c92703c2e8b4f47de2d34a539bb8e18923049e238b780d70dbe6368eb03` |

## Kandinsky ImageSR bundle

PxC reads this folder from the disk: a folder `kandinsky-sr-bundle` beside one of the `diffusion_models` folders ComfyUI uses (also one named in `extra_model_paths.yaml`). It is in no ComfyUI list, so **Link** cannot choose it, and a folder of another name (for example `kandinsky-imagesr-2-studio`) is not found. Link your folder under this name (junction or `ln -s`), or link the four files one by one. It must hold these files:

```
models/kandinsky-sr-bundle/
    model_index.json
    transformer/config.json
    vae/config.json
    vae/diffusion_pytorch_model.safetensors
```

The model file itself (Kandinsky-ImageSR-2.0-W4A8-ConvRot.safetensors, 2.3 GB) goes into `models/diffusion_models` like any other and can be linked there with **Link**.

## Making a link

Windows (Command Prompt as administrator, or with Developer Mode on; a junction needs neither):

```
mklink "C:\ComfyUI\models\vae\flux2-vae.safetensors" "D:\shared\vae\my-flux2-vae.safetensors"
mklink /J "C:\ComfyUI\models\kandinsky-sr-bundle" "D:\shared\kandinsky-imagesr-2-studio"
```

`mklink` makes a file link, `mklink /J` a folder link (junction, same computer only). Linux and macOS:

```
ln -s /mnt/shared/vae/my-flux2-vae.safetensors ~/ComfyUI/models/vae/flux2-vae.safetensors
ln -s /mnt/shared/kandinsky-imagesr-2-studio ~/ComfyUI/models/kandinsky-sr-bundle
```

The first path of `mklink` is the new link, the second your file; `ln -s` takes them the other way round.
