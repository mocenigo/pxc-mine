<div align="center">

<h1><img src="readme-images/logo.png" alt="PxC" width="418"></h1>

**Version 1.3.10**

[![License: MIT or Apache-2.0](https://img.shields.io/badge/license-MIT%20%7C%20Apache--2.0-blue)](#license)
[![Platform: Windows, Linux Mint and macOS (beta)](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20Mint%20%7C%20macOS%20%28beta%29-lightgrey)](docs/install-windows.md)
[![Python 3.10 or newer](https://img.shields.io/badge/python-3.10%2B-blue)](docs/install-windows.md)

**A companion app that brings Photoshop-style generative AI to PhotoCraft, running on your own PC.**
Pick a function, type a prompt, press Generate: the result arrives as a new layer in your document.

Ideogram 4.6 · Qwen Image 2.1 · Flux 3 Klein · MiniMax H3 Image · MOSS Image · Krea 2 · Z-Image and more

Tested: Windows 11 · macOS (VM) · Linux Mint · PhotoCraft 0.24.6 and 0.23.1 · ComfyUI 0.48.0

<img src="readme-images/plugin-window.webp" alt="The PxC window on PhotoCraft: Text to Image with MOSS Image, two sparrows in Christmas hats on a fir branch" width="900">

[Coming next](#coming-next) · [New in 1.3.6](#new-in-136) · [Examples](#examples) · [Features](#features) · [Usage Tips](docs/usage-tips.md) · [Before you start](#before-you-start) · [Install on Windows](docs/install-windows.md) · [Install on Linux](docs/install-linux.md) · [Install on macOS](docs/install-macos.md) · [Update](docs/update.md) · [Model downloads](docs/model-downloads.md) · [Help](docs/help.md) · [Manual install](docs/manual-install.md)

</div>

Many test rounds went into PxC, written with the help of Claude Code. Coming from graphic design, I built it for real work: it is already in professional use as a local stand-in for Photoshop's generative functions. Bug reports and ideas go straight into the next versions.

## Coming next

- **Better Remove with Qwen Image 2.1:** with an optional remove LoRA, Remove runs in 8 steps and removes more cleanly.
- **Ideogram 4.6:** Sketch to image and Scribble on photo are new, and Remove is improved.
- **Replace Background** (Flux 3 and Ideogram 4.6): a new background behind your subject, as two layers with an editable mask.
- **Vary Image** (Ideogram 4.6 and Qwen Image 2.1): variations of your picture with one click.
- **Upscale with Ideogram 4.6** for small, blurry or compressed pictures.
- **True colors** for photos in Adobe RGB and Display P3.

## New in 1.3.6

- ★ **Fill Selection, rebuilt:** Change only the selected part of the picture. Improved since 1.3.3. Now for Ideogram 4.6, MiniMax H3 Image, Qwen Image 2.1, Flux 2, Flux 3 and Fibo 2.0. A reference image works with all of them except Fibo 2.0. [How it works](docs/usage-tips.md#fill-selection)
  - "Add something new" with an empty prompt is PxC's Generative Fill, as in Photoshop: the selection blends into its surroundings. With a prompt, "Add something new" puts a new object into your selection (optionally with a reference image).
  - "Edit what's there" changes what is already in the picture: change the style or color of an object, or replace clothes with the help of a reference image. Select a jacket, add a reference picture and have it replaced.
  - MiniMax H3 Image can now fill selections too!
- ★ **Kandinsky ImageSR 2.0:** a new model for Upscale and Refine Image. It needs no prompt, only a Creativity slider ([details](docs/model-downloads.md)).
- **Layout to Image:** "Load canvas as background" puts your picture behind the boxes, so you can draw them where things are.
- **Smaller things:** Save every image automatically now has one tick per function, custom LoRAs have no limit per model and can be switched off.
- **Prompt Templates in Fill Selection:** ready sentences for typical edits, with and without a reference image.
- **MiniMax H3 Image:** "Enhance my Prompt with LLM" is back in Text to Image and Edit image.
- **1.3.7, an update for macOS:** Fill and Remove with ×2 or ×3 now open the window to choose a variant. Update with **Update now** in gear ▸ Other settings, or download the new macOS ZIP.
- **1.3.8:**
  - **Kandinsky ImageSR 2.0 (upscaling model) uses your FLUX.1 VAE** (`ae.safetensors`): PxC makes Kandinsky's VAE from it, no second download.
  - **Models in all your ComfyUI folders:** PxC now also finds models in the folders of an `extra_model_paths.yaml` outside the ComfyUI folder, and you can choose one in gear ▸ Other settings ▸ **Extra model folders (yaml)**.
  - **Choose a variant:** click the shown variant again to see your picture as it was before the run.
  - **Draw layout:** drag the corner to make the window any size; a tidier box list.
  - **Sharper icons** on a Mac with a Retina screen and at every display scaling.
- **1.3.9:** a [list of every model file with its folder](docs/models-map.md) for your own model folders; on Linux the window has no title bar of its own; Generate says at once when ComfyUI is not running.
- **1.3.10:** Kandinsky ImageSR now works with the normal version of its ComfyUI add-on (0.2.2 or newer, no more "nightly"), and PxC explains it more clearly when the add-on does not load.

Bug fixes and all older versions: [Changelog](CHANGELOG.md).

> [!IMPORTANT]
> **Using Kandinsky ImageSR?** It needs the ComfyUI add-on `kandinsky-imagesr`, version 0.2.2 or newer. In ComfyUI Manager, search for `kandinsky-imagesr` and press **Install** (already installed: press **Update**), then restart ComfyUI. If you installed "nightly" earlier, it keeps working. No Manager? [Install it with git](docs/model-downloads.md#kandinsky).

<!-- examples:start -->
<a id="examples"></a>

## Examples

**[Which model offers which function](docs/usage-tips.md#which-model-offers-which-function)**

<table>
<tr>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-sleeping-giant.webp"><img src="readme-images/examples/ideogram46-sleeping-giant.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Tilt-shift miniature photograph of a tiny town built on the back of a sleeping giant, golden hour.” · Edit: “Turn it into a thunderstorm at night: dark sky, lightning, all the windows of the town glowing orange.”</small></td>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-underwater-library.webp"><img src="readme-images/examples/ideogram46-underwater-library.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Sunken Victorian library fully underwater, god rays from above, teal and amber, photorealistic.” · Edit: “Redraw it as a hand-drawn pencil sketch on graph paper, same composition.”</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-desert-gas-station.webp"><img src="readme-images/examples/ideogram46-desert-gas-station.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Vintage Kodachrome photo of a lonely desert gas station at dusk, 1960s America, warm grain.” · Edit: “Cover everything in thick moss, vines and flowers as if abandoned for a hundred years.”</small></td>
<td width="50%" valign="top"><b>Layout to Image, then Edit image</b><br><a href="readme-images/examples/ideogram46-bauhaus-poster.webp"><img src="readme-images/examples/ideogram46-bauhaus-poster.webp" width="100%"></a><br><small>Ideogram 4.6 · Layout: “Bauhaus exhibition poster, flat geometric shapes, limited palette of red, black, cream, strong grid.” · Edit: “Replace every circle with a realistic human eyeball and keep the text.”</small></td>
</tr>
<tr>
<td colspan="2" valign="top"><b>Fill Selection: one picture, three ways</b><br><a href="readme-images/examples/fill-three-ways.jpg"><img src="readme-images/examples/fill-three-ways.jpg" width="100%"></a><br><small>Add something new, with a reference image: Ideogram 4.6 · “Place the vase with the red poppies from image 2 on the table in image 1.”<br>Edit what's there: Ideogram 4.6 · “Make the tabletop white marble.”<br>Add something new without a prompt: Qwen Image 2.1 · the prompt left empty</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection, with a reference image</b><br><a href="readme-images/examples/fill-edit-trousers.jpg"><img src="readme-images/examples/fill-edit-trousers.jpg" width="100%"></a><br><small>Ideogram 4.6 · “Replace the brown trousers of the skateboarder with the light blue jeans from image 2, keeping his pose”</small></td>
<td width="50%" valign="top"><b>Fill Selection, with a reference image</b><br><a href="readme-images/examples/fill-edit-tshirt.jpg"><img src="readme-images/examples/fill-edit-tshirt.jpg" width="100%"></a><br><small>Flux 3 Klein · “Replace the green T-shirt of the young man in image 1 with the black T-shirt with the white print from image 2, keeping the book and his hand in front of it”</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection, with a reference image</b><br><a href="readme-images/examples/fill-edit-car-colour.jpg"><img src="readme-images/examples/fill-edit-car-colour.jpg" width="100%"></a><br><small>Ideogram 4.6 · “Paint the car in the blue of the mug in image 2.”</small></td>
<td width="50%" valign="top"><b>Fill Selection without a prompt</b><br><a href="readme-images/examples/fill-empty-alley.jpg"><img src="readme-images/examples/fill-empty-alley.jpg" width="100%"></a><br><small>Ideogram 4.6 · the prompt left empty</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection, Edit what's there</b><br><a href="readme-images/examples/fill-edit-round-table.jpg"><img src="readme-images/examples/fill-edit-round-table.jpg" width="100%"></a><br><small>MiniMax H3 Image · “Make the table round.”</small></td>
<td width="50%" valign="top"><b>Fill Selection without a prompt</b><br><a href="readme-images/examples/fill-empty-crossing-top.jpg"><img src="readme-images/examples/fill-empty-crossing-top.jpg" width="100%"></a><br><small>Fibo 2.0 Edit Turbo · the prompt left empty</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Layout to Image</b><br><a href="readme-images/examples/layout-to-image-window.png"><img src="readme-images/examples/layout-to-image-window.png" width="100%"></a><br><small>Three boxes in the Layout window of PxC</small></td>
<td width="50%" valign="top"><a href="readme-images/examples/layout-to-image-1.jpg"><img src="readme-images/examples/layout-to-image-1.jpg" width="100%"></a><br><small>Ideogram 4.6 · “a photograph of a medieval landscape with mountains and green pastures, medieval castle and a small town around it.” · Drop the picture on PxC to load its settings and boxes.</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Fill Selection: two buttons</b><br><a href="readme-images/new-features/fill-selection-1.webp"><img src="readme-images/new-features/fill-selection-1.webp" width="100%"></a><br><small>"Add something new" or "Edit what's there"; with an empty prompt the selection blends into its surroundings.</small></td>
<td width="50%" valign="top"><b>Choose a variant</b><br><a href="readme-images/new-features/fill-selection-2.webp"><img src="readme-images/new-features/fill-selection-2.webp" width="100%"></a><br><small>Fill and Remove make three versions; click one to see it in PhotoCraft, Apply keeps it.</small></td>
</tr>
<tr>
<td width="50%" valign="top"><b>Cut out</b><br><a href="readme-images/new-features/cut-out.jpg"><img src="readme-images/new-features/cut-out.jpg" width="100%"></a><br><small>SAM 3 selects what you click (it turns blue); Use as selection hands it to Fill or Remove.</small></td>
<td width="50%"></td>
</tr>
</table>

<a href="EXAMPLES.md"><img src="readme-images/all-examples.svg" alt="All examples"></a>
<!-- examples:end -->

## Features

- **Supported models:** local only, they run in ComfyUI on your GPU.
  - Ideogram 4.6
  - Qwen Image 2.1
  - Flux 3 Klein
  - Flux 2 Klein
  - Fibo 2.0 Edit Turbo
  - MiniMax H3 Image
  - MOSS Image
  - Ideogram 4
  - Krea 2 Turbo
  - Z-Image Turbo
  - Kandinsky ImageSR 2.0
  - your own model files (experimental, some checkpoints may not work): SD 1.5, SDXL, Pony, Illustrious, NoobAI, SD 3.5, Flux 1, Chroma, Anima

  Not every model offers every function: see [which model offers which function](docs/usage-tips.md#which-model-offers-which-function).
- **Eight generation modes** (what each does, with tips: [Functions at a glance](docs/usage-tips.md#functions-at-a-glance)):
  - <img src="readme-images/icons/text-to-image.png" alt="" width="20" height="20">&nbsp; [Text to Image](docs/usage-tips.md#text-to-image)
  - <img src="readme-images/icons/layout.png" alt="" width="20" height="20">&nbsp; [Layout to Image](docs/usage-tips.md#layout-to-image): draw boxes where things go
  - <img src="readme-images/icons/expand.png" alt="" width="20" height="20">&nbsp; [Expand Image](docs/usage-tips.md#expand-image)
  - <img src="readme-images/icons/fill.png" alt="" width="20" height="20">&nbsp; [Fill Selection](docs/usage-tips.md#fill-selection): changes only the area you select; [Add something new](docs/usage-tips.md#add-something-new) or [Edit what's there](docs/usage-tips.md#edit-whats-there), also with an empty prompt or a reference image
  - <img src="readme-images/icons/remove.png" alt="" width="20" height="20">&nbsp; [Remove Selection](docs/usage-tips.md#remove-selection)
  - <img src="readme-images/icons/edit.png" alt="" width="20" height="20">&nbsp; [Edit](docs/usage-tips.md#edit), with five modes in a list: [Edit image](docs/usage-tips.md#edit-image) · [Multi image edit](docs/usage-tips.md#multi-image-edit) · [Sketch to image](docs/usage-tips.md#sketch-to-image) · [Scribble on photo](docs/usage-tips.md#scribble-on-photo) · [Scribble with reference](docs/usage-tips.md#scribble-with-reference)
  - <img src="readme-images/icons/refine.png" alt="" width="20" height="20">&nbsp; [Refine Image](docs/usage-tips.md#refine-image)
  - <img src="readme-images/icons/upscale.png" alt="" width="20" height="20">&nbsp; [Upscale](docs/usage-tips.md#upscale)
- **LLMs included:** tick "Enhance my Prompt with LLM" and a text model rewrites your prompt in detail; in the sketch and scribble modes it reads your drawing and writes the prompt itself, so you only draw. [More](docs/usage-tips.md#more-features)
- **Variants and choice:** Fill and Remove make three variants; a small window shows them all, one click puts that one in PhotoCraft.
- <img src="readme-images/icons/cut.png" alt="" width="20" height="20">&nbsp;**Cut out** (BiRefNet, RMBG-2.0, RMBG-3.0, SAM 3): four models cut an object free, with soft masks even behind hair, glass and smoke, or select what you click; as a selection or a new layer with a mask.
- **Reference images:** drop, paste or add pictures to the reference slots and name them in the prompt with @.
- <img src="readme-images/icons/queue.png" alt="" width="20" height="20">&nbsp;**Queue and batch:** add runs while one is on, or run a whole folder; several PxC installations can share one ComfyUI.
- **Your own prompts and LoRAs:** save any prompt under a name; each model keeps its own custom LoRAs, with trigger words if you use the LoRA Manager.
- **Model files made easy:** **Download missing files** gets each model as one pack, in the right ComfyUI folders; you can also pick files you already have ([more](docs/usage-tips.md#model-files)).

**[Documentation / Usage Tips](docs/usage-tips.md)**: tips for every mode, which model offers what, all other features and the shortcuts.

## Before you start

You need:

- **Windows 10/11, Linux or macOS (beta)** with a GPU with at least 8 GB VRAM (only tested on NVIDIA).
- **[PhotoCraft](https://github.com/storytold/photocraft/releases) 0.23.1 or newer**: the image editor where you work.
- **[ComfyUI](https://github.com/comfyanonymous/ComfyUI#installing)**: runs the AI models; leave it running while you work. Flux 2, Ideogram 4 and 4.6, Layout to Image, Upscale with Flux 3 and the tiles option of Upscale with Fibo also need the add-on [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) ([ComfyUI Easy Install](https://github.com/Tavris1/ComfyUI-Easy-Install) recommended, it includes that). **Kandinsky ImageSR needs the ComfyUI add-on [kandinsky-imagesr](https://github.com/kandinskylab/kandinsky-image-sr)**, version 0.2.2 or newer: install it in ComfyUI Manager (no Manager? [with git](docs/model-downloads.md#kandinsky)); “Download missing files” does not install add-ons.
- **[Python](https://www.python.org/downloads/windows/) 3.10 or newer**. No Python yet? On Windows the setup offers to install it for you, or take the portable ZIP, which brings its own.
- **About 12 to 20 GB of free disk space** for most models; the exact size of each one is in [Model downloads](docs/model-downloads.md).

ComfyUI can also run on another computer in your network (Windows, Linux and macOS): start it there with `--listen`, then enter its address in PxC under gear ▸ **Other settings** ▸ **ComfyUI address**.

Then follow [Install on Windows](docs/install-windows.md), [Install on Linux](docs/install-linux.md) or [Install on macOS (beta)](docs/install-macos.md).

**Tip:** install with git (`git clone https://github.com/phil-haderer/pxc.git`, then the setup) and every later update is one button: **Update now** in gear ▸ Other settings.

## More pages

- Install: [Windows](docs/install-windows.md) · [Linux](docs/install-linux.md) · [macOS (beta)](docs/install-macos.md)
- [Update](docs/update.md)
- [Model downloads](docs/model-downloads.md): every file with its size, folder and link
- [Documentation / Usage Tips](docs/usage-tips.md)
- [Style prompt examples](docs/styles.md)
- [Help](docs/help.md) and how to report a problem
- [Manual install and known limitations](docs/manual-install.md)
- [All examples](EXAMPLES.md) and the [Changelog](CHANGELOG.md)

> Unofficial community project, not affiliated with PhotoCraft, ArtCraft or Storyteller. PhotoCraft is in early alpha.

## License

PxC's code is free to use under your choice of [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). The AI models are not
included; each has its own licence on its model page.

## Credits

PxC started as a fork of [photocraft-comfyui-bridge](https://github.com/Peszemeszek/photocraft-comfyui-bridge) by Przemysław Kudaka (Peszemeszek), MIT or Apache-2.0. Parts of its code for the PhotoCraft and ComfyUI connection are still in PxC.

Also uses [ComfyUI](https://github.com/comfyanonymous/ComfyUI), the [Inter](https://rsms.me/inter/) font (SIL OFL 1.1), [Lucide](https://lucide.dev) icons (ISC), style texts from [Krea2-Style-Explorer](https://github.com/ThetaCursed/Krea2-Style-Explorer) by ThetaCursed (MIT) and name matching adapted from ComfyUI Model Linker by kianxyzw (MIT). The box editor of Layout to Image was inspired by the one in [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) by kijai.

Photos: Magnific, Freepik, Pexels, Unsplash
