# Changelog

All notable changes to PxC. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the
version numbers follow [Semantic Versioning](https://semver.org/). The text of each GitHub release is the same as its
entry here.

## [Unreleased]

## [1.3.10] - 2026-12-20

Kandinsky ImageSR works with the normal version of its ComfyUI add-on (0.2.2 or newer) instead of "nightly", and PxC explains it more clearly when the add-on does not load.

### Updating from 1.3.9
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.10-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.10-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.
- **Kandinsky ImageSR:** in ComfyUI Manager, press **Update** for `kandinsky-imagesr` (0.2.2 or newer), then restart
  ComfyUI. If you installed "nightly", you can stay on it.

### Fixed
- Kandinsky ImageSR: PxC now asks for version 0.2.2 or newer of its ComfyUI add-on `kandinsky-imagesr` instead of "nightly"; the normal versions from 0.2.1 on load the model file PxC downloads. On 0.1.2: update the add-on in ComfyUI Manager, then restart ComfyUI.
- Kandinsky ImageSR: a "PyInit__C" error when the add-on loads now gets a short message with the link to the add-on's troubleshooting steps.

## [1.3.9] - 2026-12-18

A list of every model file with its folder for your own model folders, no title bar on Linux, and a quicker message when ComfyUI is not running.

### Updating from 1.3.8
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.9-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.9-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.

### Added

- [Model files and their folders](docs/models-map.md): every model file with its path inside ComfyUI, size and SHA-256 (also as plain text), and how to link files you keep elsewhere.

### Changed

- Linux: the PxC window has no title bar of its own any more, like on Windows and macOS; drag it by its header. `PCCOMFY_TITLEBAR=1` brings the title bar back.
- When a new version is out, the blue dot is on the gear and also on "Other settings" in the settings window, where the update line is.

### Fixed

- Generate while ComfyUI is not running now says so at once ("No connection to ComfyUI …") instead of showing "Preparing" for a long time.
- The progress bar stays empty while a run is prepared and grows only with the real steps; it no longer jumps to about a fifth right after Generate.

## [1.3.8] - 2026-12-18

Cut out can grow or shrink its area, Kandinsky ImageSR uses the FLUX.1 VAE you already have, PxC finds models in the folders of your own `extra_model_paths.yaml`, and many small fixes.

### Updating from 1.3.7
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.8-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.8-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.

### Added

- Extra model folders: PxC also reads the extra_model_paths.yaml your ComfyUI is started with (`--extra-model-paths-config`), and gear ▸ Other settings ▸ "Extra model folders (yaml)" lets you choose one by hand. The line under it shows which files are in use.
- Cut out: a "Grow" field with arrows at the bottom right makes the blue area wider (plus) or narrower (minus) by whole pixels; Refresh shows it, and Use as selection and Create layer with mask take the changed area. Works in every tab; grey while nothing is selected.
- Choose a variant (Fill and Remove): click the shown variant again to hide it and see your picture as it was before the run.
- Draw layout: drag the corner to make the window any size. The canvas keeps the shape of the picture and sits in the middle, with empty space beside or above and below it.
- Kandinsky ImageSR uses the FLUX.1 VAE you already have (`ae.safetensors`): PxC makes Kandinsky's VAE from it, no second download. It is found by itself; gear ▸ Model Links ▸ Kandinsky ImageSR also lists it.

### Changed

- The Cut out symbol closes the Cut out window when it is open.
- The icons are drawn as a font: sharp on a Mac with a Retina screen and at every display scaling.
- Custom LoRAs: the list is in alphabetical order. The folder or file name no longer moves a LoRA to the top.
- Other settings: while the ComfyUI address is another computer, the "Start ComfyUI" section shows one line instead of the start file: start ComfyUI on that computer.
- Fill Selection always opens with an empty prompt field. The prompt you typed in another function waits and comes back there.
- Typing @ in the prompt: the picture in PhotoCraft is now listed as "canvas".
- Turbo (Qwen) and the size (MiniMax) now stand above the reference images instead of below them.
- The description under the reference images takes two lines at most. Its tooltip shows all of it, and the copy icon copies it.
- Describe on a reference image no longer writes into the prompt field. The description stands under the reference images; copy it into the prompt with the copy icon.
- macOS: a Prompt Template in Fill Selection puts the cursor at the end of the sentence instead of selecting a word.
- macOS: resizing a layout box shows the system's resize cursors, easy to see on the dark canvas.
- Queue: the lines between the columns are one light grey line from the heading to the bottom.
- Draw layout: the order and delete icons sit at the bottom of the box list, and the background row spans canvas and list, so both start on one line.
- Draw layout: Opacity stays right after Load canvas as background, the box list is narrower, and the tags for the whole picture wrap and grow like the box fields. With no box chosen, the box fields are greyed out.
- Show feather without a selection says what to do as a hint, no longer as a red error.

### Fixed

- Queue: the column lines below the heading no longer show the resize arrows for a moment.
- Draw layout: a box description typed with Enter no longer leaves an empty row in the box list.
- Small windows: the title keeps its distance from the ✕, and the grey buttons have no border line now.
- Save prompt opens in front of the settings window and stays there.
- The file list of the chain symbol in Model Links is only as high as its files; one file no longer stands in a tall empty list.
- Kandinsky ImageSR: when only its VAE is missing and you have ae.safetensors, the blue button says "Use ae.safetensors" instead of "Download missing files · 0 MB".
- Trigger words from LoRA Manager: an instruction with a colon, such as "Next Scene:", goes in front of the prompt, where the LoRA expects it. After a full stop the next word follows a space instead of ", ".

## [1.3.7] - 2026-12-17

A fix for macOS: Fill Selection and Remove Selection with several variants no longer hang at "Waiting for results…".

### Updating from 1.3.6
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.7-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.7-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.

### Fixed
- macOS: Fill and Remove with several variants (×2, ×3) stayed at "Waiting for results…"; the window to choose a variant
  opens now, without stray lines through the pictures.
- An error while a result arrives no longer leaves the PxC window hanging.

## [1.3.6] - 2026-12-16

Fill Selection gets Prompt Templates, ready sentences for typical edits. Kandinsky ImageSR also works with ComfyUI on
another computer and says what to do when its node pack is too old, and MiniMax H3 Image gets "Enhance my Prompt with
LLM" back in Text to Image and Edit image.

### Updating from 1.3.5

- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.6-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.6-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.

### Added

- Prompt Templates in Fill Selection: ready sentences for typical edits, one list for "Add something new" and one for "Edit what's there", with and without a reference image. The first word to replace is already selected.
- Kandinsky ImageSR also works with ComfyUI on another computer in your network. The model files, with the folder `kandinsky-sr-bundle`, must be on that computer.
- MiniMax H3 Image: "Enhance my Prompt with LLM" is back in Text to Image and Edit image (off at first). Its text model no longer thinks before it writes, so it takes a few seconds and no longer runs out of room.

### Changed

- A missing ComfyUI node pack now stands in a box at the top of the model's page in the settings and is named together with missing files; the install pages say which models need one.
- Ideogram 4.6, Fill Selection "Edit what's there": "Enable Magic Prompt" can now be unticked (on at every start).

### Fixed

- Kandinsky ImageSR: a node pack too old for the model file (ComfyUI Manager's version 0.1.2) is now named, with the way out: switch kandinsky-imagesr to version nightly.
- Deleting or replacing a custom prompt asks in a PxC window instead of a Windows box. The Save prompt window has buttons of the usual size.


## [1.3.5] - 2026-12-15

Fill Selection is rebuilt: "Add something new" puts an object into your selection, "Edit what's there" changes what is
already in it, also with a reference image, and Fill works with an empty prompt on all six Fill models (Ideogram 4.6,
Qwen Image 2.1, Flux 3, Flux 2, Fibo and MiniMax H3 Image). Layout to Image can load your picture behind the boxes, and
Kandinsky ImageSR 2.0 is a new model for Upscale and Refine Image.

The most important fixes: a Fill result with the red mark of the selection never goes into your picture; PhotoCraft no
longer asks "Delete group?" at every run when a layer group is hidden; a failed step in PhotoCraft no longer leaves a
layer "mask" behind or takes your selection away; Ideogram 4.6 Fill with an empty prompt works at the edge of the picture.

### Updating from 1.3.3

- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.5-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.5-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.

### Added

- Layout to Image: "Load canvas as background" over the canvas of the Layout window puts your PhotoCraft picture behind the boxes, so you can draw them where things are; the Opacity slider beside it sets how strongly it shows (kept), Remove takes it away.
- Fill Selection: two buttons over the prompt, "Add something new" (chosen when you open it; with an empty prompt it fills the selection to match its surroundings) and "Edit what's there" (Qwen Image 2.1, Flux 2, Flux 3, Fibo and Ideogram 4.6). "Edit what's there" needs a prompt, sends it as it is and changes only what is in the selection, and the result may reach past it where the new object is larger; Ideogram 4.6 always runs Magic Prompt there.
- MiniMax H3 Image now offers Fill Selection: with an empty prompt it fills the selection to match the surroundings, with "Edit what's there" and "Add something new" like the other models, both also with a reference image. It needs the MiniMax outpaint LoRA that Expand Image uses.
- Fill Selection with an empty prompt now works with Flux 2 and Fibo too: Flux 2 paints the selection black and replaces it, Fibo blurs it and fills it to match the surroundings.
- Ideogram 4.6, Fill Selection "Add something new": the new object fits the scene better and the picture around it stays as it was. PxC sends the area around your selection (as large as Context says, 50 % at first), up to 3 MP (up to 4 MP with "Send selection in original size"), and tells the model the place itself, so "Enable Magic Prompt" stays off there (shown grey).
- Fill Selection "Edit what's there" with a reference image (Qwen Image 2.1, Flux 2, Flux 3, Ideogram 4.6 and MiniMax H3 Image): no red outline or emptied area any more; your text goes as it is (name both images, e.g. "make the jacket in image 1 the pattern of image 2"), and a small shift of the picture around the selection is taken back.
- Settings, Save image: "Save every image from these modes automatically" now has one tick per function (all off at first) and also covers Edit (every tab), Fill Selection, Remove Selection, Expand Image, Refine Image and Upscale. Results that go into your picture are saved when they stay there (a discarded variant is not saved), as the whole picture exactly as the document shows it.
- Kandinsky ImageSR 2.0, a new model for Upscale and Refine Image: enlarges the picture 1.5x to 4x, or cleans it up at its own size, without a prompt; the Creativity slider (0 to 8) sets how much new detail it adds. Once it is installed, a click on Upscale opens with it. It needs the node pack kandinsky-imagesr, an NVIDIA graphics card and ComfyUI on the same computer. With 8 GB of VRAM 3x and 4x can take many minutes, and Stop only works once the picture is finished.
- Settings: "Disable custom LoRAs in PxC" hides Custom LoRAs everywhere and sends none; each model keeps its list.

### Changed

- Fill Selection, "Add something new": the Context slider stands right under Generate, because the shadow or light of a new object often needs more of it; with "Edit what's there" it stays in the Advanced settings.
- Flux 3 Klein, Fill Selection: Context starts at 50 % and now also works with an empty prompt.
- Fill Selection with a reference image but no prompt: a click on the grey "Add a prompt first" says what to write, with an example.
- Custom LoRAs: no limit on the number of LoRAs per model; Shift+click on a LoRA's remove button removes all of them.
- Layout to Image: more room in the Layout window. The list of the boxes is closed at first (the white arrow beside the canvas opens it), Generate stands in the "Show JSON" row, and the hint about the box colours is in the colour picker.
- Settings: "Start ComfyUI" has its own section under Connection, and a long page scrolls instead of making the window taller.
- Model Links: the files that fit stand on top and again in the alphabetical list of all files.
- MiniMax H3 Image: "Enhance my Prompt with LLM" is switched off for now. Its text model often ran out of room before it wrote anything, so the picture was made without a prompt; your prompt now always goes out as you typed it.
- Reference images stand under "Enhance my Prompt with LLM" / "Enable Magic Prompt".
- Shorter, clearer messages when something is missing (no selection, no prompt, a LoRA ComfyUI does not know, Quick Mask without a selection, a reference image for Multi image edit).

### Fixed

- Fill Selection: a result that still shows the red mark around the selection never goes into your picture; PxC tries once more with another seed and otherwise says so.
- A hidden layer group in your picture no longer makes PhotoCraft ask "Delete group?" when a run starts; the group stays as it is.
- Switching the document tab in PhotoCraft while PxC reads the picture, or a failed step there, no longer leaves a layer "mask" in your document or takes your selection away.
- Ideogram 4.6: Fill Selection with an empty prompt works at the edge of the picture, and "Reroll prompt" and "Reroll every run" give Magic Prompt a new caption.
- Layout to Image: the words of a box stay readable, also near the edge of the canvas and in the fields under it, and the loaded background is read again by itself after you crop or resize the picture.
- Text fields: a double-click selects only the word, copied text no longer brings an empty line along, and a right-click in an empty field opens Cut / Copy / Paste at once.
- "Enhance my Prompt with LLM" writes once for all pictures of a run (×3); only the seed changes from picture to picture. When the text model writes nothing, your own prompt is used instead of an empty one.
- Fill Selection and Remove: "Load defaults" sets the number of variants back to ×3, not ×1.
- Small corrections to texts, icons and spacing.

## [1.3.3] - 2026-12-12

PxC no longer opens a new connection to ComfyUI every second, Layout to Image templates keep their prompt, and PxC can
start ComfyUI for you.

### Updating from 1.3.2
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.3-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.3-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.
- **Linux with PhotoCraft as an AppImage:** run `./setup-linux.sh` once more, so it finds the AppImage and repairs the
  menu entries.

### Added
- **PxC can start ComfyUI for you**: gear ▸ Other settings ▸ **ComfyUI start file**: choose the file you start ComfyUI with (for the portable ComfyUI `run_nvidia_gpu.bat`), press **Start ComfyUI**, or tick **Start ComfyUI when PxC starts**. Only for ComfyUI on this computer; off by default.
- **Linux: PhotoCraft as an AppImage works on the first try**: the setup finds the AppImage through PhotoCraft's own menu entry (start it once) or in `/usr/bin`, offers to make it executable, checks that it starts and names the fix (FUSE missing, wrong processor, a drive that allows no programs), and asks with your desktop's own file dialog.

### Changed
- **Faster start of a run without a selection** (Edit, Refine, Image to image and the like): PxC reads the picture straight from PhotoCraft without opening a temporary copy, so there is no short flicker of an extra tab.
- **Ideogram 4.6: the prompt checkbox is now called "Enable Magic Prompt"**, Ideogram's own name for its prompt writer (it was "Enhance my Prompt with LLM").

### Fixed
- **No more new connection to ComfyUI every second**: the ComfyUI dot now asks your system whether ComfyUI is still listening on its port, without connecting (it looked like a port scan in network monitors). ComfyUI is asked directly only once a minute, after it starts, and every 5 s when it runs on another computer. A closed ComfyUI still turns the dot red within a second.
- **Layout to Image: Templates keep the prompt**: Save as… and Save current (overwrite) now save the prompt of the whole picture with the boxes, and Load puts it back (before, only the tags and the boxes were saved). Insert its boxes only leaves your prompt as it is.
- **Layout window: typing in the box fields works like in the prompt field**: a click into the field of a box (after a double-click) no longer closes it, and the fields under the canvas (Text, caption, tags) and the tags of the whole picture keep their cursor; click, select, right-click Cut / Copy / Paste / Select all and Ctrl+Z / Ctrl+Y all work.
- **Linux: a moved or updated AppImage** is found again at the next start, also in a subfolder of Downloads or Desktop.
- **Linux: PhotoCraft's own menu entry no longer disappears** after the PxC setup (the PxC entry no longer names the AppImage).

## [1.3.2] - 2026-12-11

A Linux fix only. On Windows and macOS nothing changed: you need not update.

### Updating from 1.3.1
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files). Your settings stay; the setup script need not run again.
  If the setup had stopped at "Menu entry", run `./setup-linux.sh` once more.

### Fixed
- **Linux: choosing PhotoCraft in the file dialog** failed with `"/usr/bin/photocraft.AppImage" does not exist`: the
  dialog added ".AppImage" to the name of an installed `photocraft` program (from the .deb or .rpm). It now takes the
  file as chosen.

## [1.3.1] - 2026-12-11

### Updating from 1.3.0
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, open it, go into its folder `pxc-<version>` and copy
  everything in it over your PxC folder (replace the files), then restart PxC. Your settings stay; the setup script
  need not run again.
- **Portable ZIP** (`pxc-1.3.1-windows-portable.zip`): copy what is in its folder `PxC` over your PxC folder. New
  installs on Windows can take it too; it starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.1-macos.zip` below and copy what is in its folder `pxc` over your PxC folder.

### Added
- **Where PhotoCraft is, in `config.toml`**: `[photocraft]` then `exe = '...'` (Windows: `data\config.toml` in the PxC
  folder), for a start without `--photocraft`, e.g. `Start PxC.bat`.

### Fixed
- **"PhotoCraft did not open the control port 7878"**: when Windows reserves the port (Hyper-V, WSL, Docker) or another
  program has it, PxC now takes a free port by itself. A slow first start of PhotoCraft gets up to 90 s, and the message
  says whether PhotoCraft closed itself (another copy open) and names its path and the settings file.

## [1.3.0] - 2026-12-10

The highlights of this release:

- **New models:** Ideogram 4.6, Z-Image Turbo and Ideogram 4.
- **macOS support (beta).**
- **Fill without a prompt** (Qwen Image 2.1, Flux 3 Klein and Ideogram 4.6): leave the prompt empty and the selection blends into its surroundings, for example to cover a stain.
- **Layout to Image:** draw boxes where objects, people and texts go, describe each, and generate (Ideogram 4.6, Ideogram 4, MOSS Image and Flux 3). The box editor is modelled on the one in ComfyUI-KJNodes by kijai.
- **Cut out:** four models to cut an object free, among them RMBG-3.0 for soft masks even behind hair, glass and smoke, and SAM 3 to select an object by clicking it; as a selection or a new layer with a mask.
- **Fill with a reference image:** put one image into it and write what to place, e.g. "place the cup from image 2 on the table" (Qwen, Flux 2, Flux 3, Ideogram 4.6).
- **Choose your variant:** Fill and Remove make three variants; a small window shows them all, one click puts that one in PhotoCraft (or switch back to the previous behaviour in the settings).
- **Your models:** your own SD 1.5, SDXL and other model files from ComfyUI; PxC recognises them and assigns a fitting preset, each with its own settings and LoRAs.
- **LoRA trigger words:** with the LoRA Manager (by willmiao), one click puts a LoRA's trigger words into the prompt.
- **Higher resolution:** pictures can be generated at up to 8 MP (more than 4 MP is experimental and depends on your GPU/VRAM).
- **Settings saved with the picture:** saved Text to Image and Layout to Image generations save their settings as metadata. Drop one on PxC to load its prompt or all its settings again.
- **Faster and more reliable:** many optimisations and bug fixes.

### Updating from 1.2.x
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, *not* the portable ZIP. Open it, go into its folder
  `pxc-<version>` and copy everything in it over your PxC folder (replace the files), then restart PxC. Unpacking the
  ZIP into your folder only adds a new folder and keeps the old version. Your settings stay; the setup script need
  not run again.
- **The portable ZIP** (`pxc-<version>-windows-portable.zip`) is for new installs on Windows; you don't need to switch. It starts with its own, fresh settings.
- **macOS (beta):** download `pxc-1.3.0-macos.zip` below; the steps are in the README, "Install on macOS (beta)".

### Added
- **A lock in Layout to Image, Cut out, Queue and Settings**: locked (the start), the window moves with PxC; unlocked,
  it stays where you put it, and PxC opens it there next time.
- **Fill Selection with an empty prompt** (Qwen Image 2.1 and Flux 3): the selection blends into its surroundings, for
  example to cover a stain. With a prompt nothing changes.
- **Fill Selection with a reference image** (Qwen Image 2.1, Flux 2, Flux 3): put one image into the slot under the
  prompt and say what to do with it, e.g. “place the cup from image 2 on the table” (type @ to pick its name); the object
  lands inside your selection. With an image Generate waits for a prompt. Flux 3 shows a flask (experimental).
- **Choose a variant** for Fill Selection and Remove Selection: with ×2 or ×3, a small window beside PxC shows every
  variant when all are done ("Waiting for results…" over PxC while they go into PhotoCraft). A click shows that one in PhotoCraft, Apply keeps it, Keep all keeps every layer, Discard all
  (or ✕) keeps none (Other settings, Fill & Remove, "Add all as layers" turns the window off). Fill and Remove start at ×3 when you
  switch to them (your own number: "Variants at start" there), the other functions go back to ×1. While the window
  is open, PxC starts nothing new and queues nothing: make your choice first.
  Drag its corner to make the pictures larger or smaller; the button in its header shows them side by side or one
  below the other (both are remembered).
- **Your models**, for Text to Image with your own model files from ComfyUI's checkpoints and diffusion_models folders:
  SD 1.5, SDXL (Pony, Illustrious and NoobAI too), SD 3.5, Flux 1, Chroma and Anima. PxC recognises the family of each file
  by itself and finds the text encoders and VAE a file does not bring along; a file it does not recognise, or one that
  misses a part, shows a warning sign and the reason in the settings. You pick a file under the model chip (choose, hide or
  remove them in the settings). With a negative prompt that opens like the Advanced settings, can be made taller and is
  kept for each file, Clip skip and Prediction for SD 1.5 and SDXL, and Save settings and custom LoRAs for each file. Each
  file starts from a value preset of its family you pick in the settings (for example "SDXL · Fast (few steps)"); until
  then PxC suggests one from the file name. SD 3.5, Flux 1, Chroma and the presets "SDXL · Pony" and "Anima · Standard"
  are not tested with PxC yet: a flask sign marks them as experimental. "Find models" brings back every file found
  (your preset picks stay), "Find preset" puts the recognised preset back for one file.
- **Hires fix** for SDXL files in Your models (Advanced settings): the picture is drawn at the
  model's own size, made larger with 4x-UltraSharp (or Lanczos) and drawn again 1.5 or 2 times larger with more detail
  (Denoise 0.5 at the start); the result opens as a new document.
- **Expand Image for MiniMax H3 Image**, with ausboss' outpaint LoRA (155 MB, in the MiniMax download list): the new
  margin is filled at about 4 MP and the picture stays in place. Describe only the surroundings in the prompt. Without
  the LoRA (or the file picked for it in the settings) only Expand is locked, the rest of MiniMax works.
- **A die beside the seed** sets it back to random (-1); it shows whenever the seed is not -1.
- **Z-Image Base** as a variant of Z-Image Turbo (pick its file in Model Links): 30 steps at CFG 4, with a negative
  prompt field; Turbo stays as it was.
- **Clean VRAM** in the ⋯ menu: unloads every model from the GPU memory in ComfyUI (grey while a run is on).
- **Save every image automatically** (Other settings, Save image): every picture of Text to Image and Layout to Image
  goes into the save folder as soon as it is ready, named with model and function and ending in "-pxc"; "Set to ComfyUI
  output folder" points the folder at ComfyUI's output. Saved pictures keep their settings: drop one on PxC (or "Load
  from image…" in the ⋯ menu) and choose in the small window "Load settings" beside PxC: only its prompt or all its
  settings, Layout to Image with its boxes (its window opens with them). The file name
  pattern has a new placeholder {model}.
- **Cut out** is one window now (the scissors, bottom right): the tabs SAM 3 (what was Pick object), BiRefNet, RMBG-2.0
  and the new **RMBG-3.0**, which draws a soft mask also for glass, hair and smoke, optionally with a note what the object
  is made of, and a Hard edge box (needs ComfyUI 0.46). You see the mask before you use it; with a selection only its
  area is used. The window minimises to its header (the button in it, or a double-click on the header). A round arrow
  beside its title reads the picture (or your selection) from PhotoCraft again.
- **Create layer with mask** in that window puts the object on a new layer with an editable layer mask; your selection
  stays as it is. **Use as selection** now works for every tab.
- **Trigger words of your LoRAs:** with the optional ComfyUI-Lora-Manager installed in ComfyUI, a tag icon in a custom
  LoRA's row opens its trigger words (a word, several, or a whole sentence); a click adds one to the prompt, "Add all"
  takes them all (also a short one like "cyborg" beside "cyborg style"). Other settings has a section LoRA Manager: whether it was found, "Add trigger words when a LoRA is
  picked" and "Open LoRA Manager".
- **Custom LoRAs fold out on their own:** their own row above the Advanced settings, opened and closed by itself;
  closed, it says how many LoRAs are on.
- **Z-Image Turbo**, a fast photo-real model for Text to Image (8 steps): the canvas size up to 4 MP at the start, "Enhance my Prompt
  with LLM" with its own text encoder (off at the start). About 12 GB of files.
- **Anima**, an anime and illustration model for Text to Image (Turbo, about 10 steps): up to 1 MP, with a negative prompt
  under the prompt that is kept as you type it, and custom LoRAs. About 5.6 GB of files.
- **Layout to Image** (MOSS Image): draw boxes on a black canvas where objects, people and texts go, say what each one is
  (double-click a box to type it there; the exact words of a text box), then Generate. Boxes are drawn, moved and
  copied as in the box editor of ComfyUI-KJNodes (Ctrl+drag draws over a box). The prompt is written in the Layout
  window or in the main field, and the Text to Image styles work here too. Each box shows its number and type and keeps
  its colour; the list sorts by drag and drop. Like KJNodes: Output, Grid (guides, snap to grid) and Text options on
  top (grid and font size as sliders), Templates, Show JSON and Copy JSON. Each box has one colour (Box colour): a colour you pick
  goes onto the object with MOSS Image and Ideogram 4; Flux 3 ignores it (the swatch is grey there). The
  canvas follows the shape of the picture in front in PhotoCraft. The window can be minimised; Ctrl+Enter generates
  from it, and while a Layout to Image run is on, Generate puts the next one in the queue. Needs a current
  ComfyUI-KJNodes.
- **Layout to Image with Flux 3 Klein:** the same boxes for Flux 3, without the prompt writer (as fast as Text to
  Image). Boxes are objects or texts; say colours in the description and put a text box's words in its Text field.
- **A new colour picker** for the box colour: a colour field, a hue bar, Hex and the colours you used last, in the
  look of PxC instead of the Windows dialog.
- **Ideogram 4**, a ninth model that places objects and text precisely: Text to Image and Layout to Image, with the
  presets Quality, Default and Turbo in the Advanced settings. In Text to Image its own text encoder always rewrites
  your prompt into the JSON that Ideogram needs (↻ for a new text). About 19 GB of new files (it uses the Qwen Image text
  encoder); needs ComfyUI 0.46 or newer and a current ComfyUI-KJNodes.
- **Ideogram 4.6**, its own model next to Ideogram 4: Text to Image, Edit Image, Multi image edit, Fill Selection (also with an empty
  prompt or a reference image), Remove Selection, Expand Image and Layout to Image (about 2.5 times faster than Ideogram 4). With "Enhance my Prompt with LLM" its Magic Prompt rewrites your prompt into a detailed
  caption; off, your words go in as they are. Edit keeps the unchanged parts of the picture pixel for pixel. About 10.4 GB of new files (non-commercial licence, Hugging
  Face login); needs ComfyUI 0.48 or newer.
- **Reroll every run:** beside the new ↻ icon (it replaces the "Reroll prompt" button), a checkbox lets the text model
  write a new prompt on every Generate click.
- **Right-click in a text field** (prompt and every other field): Cut, Copy, Paste, Select all.
- **Keys C and L:** C opens and closes the Cut out window, L the Layout window (in Layout to Image). Q, A, C and L
  work in every PxC window, not only in the main one.
- The **Queue** window can be minimised to its header, like the Layout and Cut out windows.
- The **Queue** can show the newest runs on top: the button "Oldest first" / "Newest first" above the list (with Newest
  first the finished runs move below), and a scroll bar when the list is longer than the window.
- **Cut out** says under the picture what each tab's model is good at.
- The **Layout window** shows Stop run and Stop all beside Generate while a run is on.

### Changed
- Ideogram 4 Text to Image shows "Enhance my Prompt with LLM" ticked and greyed out (it always writes its prompt),
  with Reroll prompt and "Reroll every run" always beside it.
- Krea 2 Text to Image starts with the sampler euler_ancestral and the scheduler beta.
- Flux 3 Fill Selection has "Send selection in original size" again, to test it on large pictures (off at the start).
- The size row in the Advanced settings goes up to **8 MP** (more than 4 MP is experimental); in Fill and Remove
  Selection it says "Send selection in original size"; its tooltip starts with a VRAM warning. Qwen Image 2.1
  stops at 4 MP on GPUs with less than 20 GB VRAM and at 6 MP above (Text to Image excepted).
- The model list is alphabetical; Your models comes last, behind a thin line.
- **Edge feather** goes up to 20 % (was 10 %) for a wider soft seam.
- **Style prompts is now called Prompt Templates**, with that title in its window, and the window opens beside PxC like
  the Settings, its top level with the top of PxC, with an ✕ at the top right.
- **Qwen Image 2.1's Turbo LoRA** is back in the main window, right under "Enhance my Prompt" (it was in the Advanced
  settings); Qwen Image 2.1 Turbo, which has it built in, shows no LoRA row.
- The slider **Mask density** is gone from the Advanced settings: every result comes with its layer mask at full
  density (Flux 3 Fill Selection started at 0 % before). Context, Edge feather and Layer mask stay.
- **Remove Selection blends in better:** the result covers the whole selection with a soft edge of 8 % outside it, and
  the small shift and the brightness change the model drew around it are taken back, so no
  bright seam or jump in the picture shows at the edge.
- The tab **Insert reference** (Flux 3, under Fill) is gone: Fill Selection with a reference image does the same, also
  with Qwen and Flux 2, and works with any selection, not only a rectangle.
- **Fill Selection says that it adds something new:** the tip and the README name Edit image for changing what is there
  and Remove Selection for taking it away.
- Fill Selection and Remove Selection have no tip line under the prompt any more: the grey hint in the empty prompt field
  says what to type, the same way in both.
- The flask sign (experimental) only marks **Your models** now, in the model list and in the settings list, no longer
  the single files. The message under a file that is not offered says that a file it needs is missing.
- **Cut out:** Find and the RMBG-3.0 note are hints inside their fields (no labels); Compute is a blue button at the
  bottom left (SAM 3: Undo point and Clear points there, RMBG-3.0: Hard edge after Compute); Use as selection turns
  blue once there is a result; BiRefNet and RMBG-2.0 lost their empty row on top.
- **Draw layout** closes the Layout window on a second click; the box colour note says that the neon frame colour does
  not reach the picture.
- Other settings: Fill & Remove, Appearance & Maintenance, Save image, LoRA Manager in this order; the line
  "Save every image from these modes automatically" breaks after the colon; "Find preset" looks like a button.
- After you pick a LoRA, the name field has the focus and its text is selected: the next key press starts a search.
- **Custom LoRAs:** Add opens the list of your LoRAs at once, typing narrows it and Enter takes the first one; a word that
  is no LoRA does not stay in the field.
- Your models: the row "Use canvas size up to" is gone for SD 1.5 and SDXL files, which always draw at their own sizes.
- Your models: the Denoise row of Text to Image stands above the negative prompt.
- Remove Selection starts with a narrower soft edge (Edge feather 4 % instead of 10 %).
- The warning that small selections do not work well with Qwen is gone: in a test they did.
- **Edit canvas** is called **Edit image** now.
- The tip under the prompt of Edit is shorter and points to Style prompts.
- **Multi image edit** is marked experimental (a flask in the Edit list; its tooltip advises one reference image per
  edit), and Fibo no longer offers it: in a test it repainted the whole picture.
- Five Edit and Sketch styles hit their look better: Film look (cool blue night), Etching (cross-hatched), 1930s
  rubber-hose cartoon, 90s anime (VHS grain) and Synthwave (neon retro) have new texts.
- The layer group of a run with several pictures is named like its layers, with the model: "Qwen Image 2.1 Fill
  Selection #3" instead of "Fill Selection 3".
- **Generate** with nothing changed since the last run (same settings, prompt, seed and picture) says “Same as the last run” and makes no picture; a second click runs it anyway.
- The Queue, Layout and Cut out windows stay on screen when PhotoCraft is minimised; each has its own minimise button.
- In the **Layout window** the colour swatch alone opens the colour picker (a second click closes it); the picker shows the last colours in two rows of five.
- The **Layout window** can be made narrower: the hint line at the bottom is gone, its tips are behind the "?" top left beside Output, and Ctrl held over a box shows a crosshair.
- **Stop batch** is called **Stop all** now. It shows as soon as something of the window waits in the queue,
  and it stops the run and everything of the window that waits (batches of the ⋯ menu that wait go on).
- **Two icons became one:** the Pick object button is gone, and the scissors open the Cut out window with everything
  in it (the "Both" entry is gone too).
- The settings page "Additional" is called **Cut out & Preview** now: it holds the files of the Cut out window and the
  live preview, as before.
- **The settings window fits its content:** Model Links is as high as the open model's page (at most 85 % of the
  screen, a longer page scrolls), Other settings as high as its content; you can only change the width by hand now.
  The mouse wheel over an SDXL checkpoint list scrolls the page instead of changing the checkpoint.
- MiniMax Text to image no longer suggests ticking "Enhance my Prompt with LLM": a blind test showed no better pictures
  with it, only longer runs.

### Fixed
- Qwen Image 2.1 on 8 GB cards could freeze ComfyUI in the middle of a run; PxC no longer asks ComfyUI for its status
  while a picture is being made (ComfyUI issue #17435).
- With PxC on a monitor left of the main one, the Sampler list opened on the other screen.
- Fill and Remove Selection on large pictures are faster: the soft edge of a large selection took up to 9 s per
  variant and is now ready in under a second, and with ×2 or ×3 PxC talks less to PhotoCraft.
- Layer mask **hard (from selection)** uses the selection the run started with: a selection changed while the run is on no longer leaves the result without a mask.
- The question "Are you sure you want to close PxC?" stays in front when you click into the queue, Cut out or the settings.
- PhotoCraft 0.24.2 no longer shows “unknown command "updates.status"” when you click the circular arrow next to
  ComfyUI; PxC reads PhotoCraft's version where 0.24 names it.
- **Edit image** keeps real transparency: when Qwen Image 2.1 removes a background, the result arrives see-through in
  PhotoCraft; before, it had a solid fill and a glow around the subject.
- **Scribble on photo:** a scribble of two parts close together (two figures) is redrawn in one go on large pictures too;
  before, at 8 MP only the larger part changed and the other showed through faintly.
- **Multi image edit:** a typed “image 2” now reaches Qwen (“<image2>”) and MiniMax (“<Picture 2>”) in the name they understand.
- **Remove Selection** with a typed text like “remove the plant, preserve the railing” no longer sends “Remove the remove the plant …”;
  the part after the comma becomes its own sentence.
- **Denoise** in Text to image: 0.9 no longer makes a whole new picture on fast models (Z-Image, Qwen, MOSS, Krea 2, Fibo,
  MiniMax); every value below 1.0 starts from the picture and changes it step by step. Qwen changes the picture more,
  as much as the other models.
- **Custom LoRAs** stays closed (arrow dimmed) while a model has no LoRA; only Add opens it, and it closes again when the last LoRA is removed.
- The PxC window opened last (queue, settings, Cut out, Layout …) is in front of the others, and the close question
  always stands in front of them all.
- When PhotoCraft closes, PxC and its small windows go at once, not about 3 seconds later.
- Grey entries in PxC's menus show their tooltip too; it says why they are grey.
- **Ctrl+V, Ctrl+C, Ctrl+A and the other Ctrl shortcuts** now work with any keyboard layout (Russian, Greek …), not only
  with a Latin one.
- The queue, settings, Layout, Cut out and batch windows open on the left of PxC when there is no room on its right.
- Windows: the queue and PxC's other small windows no longer stay behind PhotoCraft when you click into it;
  like the gear window, they stay above the PxC window, and they step aside with PxC while a PhotoCraft menu is open.
- Closing or minimising PhotoCraft left PxC's small windows (the close question, the queue, the Layout window …) on
  screen after PxC was gone; they now go and come back together with PxC.
- Windows: after a run, typing could do nothing in PxC and its small windows (keys and fields) until you clicked into
  another program and back; a click into a PxC window now always takes the keyboard.
- The Generate button could stay "Add to queue" after the runs were over, for example when PhotoCraft did
  not hand over the picture of a queued run; it comes back now.
- "The job finished without output images" on every run on some systems (for example with ComfyUI's
  `--disable-smart-memory`): ComfyUI reports a run as done a moment before its result can be read, and PxC now waits
  for it (issue #9).
- With the Qwen Image 2.1 Turbo file, a blue dot beside Steps marked it as changed when ComfyUI's file list came
  after the window had started; the values the Turbo file sets count as startup values now (issue #9).
- Linux: PhotoCraft as an AppImage can be chosen during setup (the file dialog showed only a file called
  `photocraft`); PxC also looks in your home folder and `~/AppImages`, says when an AppImage is not executable, and
  remembers the path you chose (issue #8).
- Windows setup: a Python under a user folder with umlauts (for example `C:\Users\Jörg`) was reported as not
  found; the setup finds it now.
- Windows portable ZIP: the unused helper programs of pip and venv (`f2py.exe`, `wsdump.exe` and similar), which two
  virus scanners flagged as a false alarm, are no longer in the ZIP.
- When PhotoCraft does not save the picture of a run, PxC says so clearly instead of showing a temp file path, and a
  picture that is still being written is read again (issue #7).
- When the connection to PhotoCraft breaks off in the middle of a step that changes the document, PxC no longer sends
  it a second time (which could add a layer twice); it says so instead (issue #7). A connection PhotoCraft closed
  while a long run was computing is renewed before PxC sends the result, so that case still just works.
- A model folder in ComfyUI's `extra_model_paths.yaml` whose path holds a `#` (for example `D:\AI#2\loras`) is found
  again; only a `#` after a space starts a comment (issue #7).

## [1.2.0] - 2026-11-29

The highlights of this release:

- **Portable Windows version:** unzip and start, no Python, no setup.
- **Pick object:** click a thing in your picture and it becomes the selection (SAM 3).
- **Image to image:** a Denoise slider in Text to Image, for every model.
- **Custom LoRAs per model:** each model keeps and remembers its own list.
- **PhotoCraft 0.24** works, and git installs update with one button.
- **Shortcuts:** A opens the Advanced settings, Ctrl+C copies the canvas.

### Updating from 1.1.x
- **Installed with git:** press **Update now** in gear ▸ Other settings, then restart PxC.
- **Installed from the ZIP:** download **Source code (zip)** below, *not* the portable ZIP. Open it, go into its folder
  `pxc-<version>` and copy everything in it over your PxC folder (replace the files), then restart PxC. Unpacking the
  ZIP into your folder only adds a new folder and keeps the old version. Your settings stay; the setup script need
  not run again.
- **The portable ZIP** (`pxc-<version>-windows-portable.zip`) is for new installs on Windows; you don't need to switch. It starts with its own, fresh settings.

### Added
- **A** opens and closes the Advanced settings (not while you type in a field); the tooltip of **Advanced settings** names it.
- **Ctrl+C** copies the canvas (in a text field it copies the text as before); the ⋯ menu shows both shortcuts, a little smaller, at the right.
- **Section PxC version in Other settings:** your current PxC version and the PhotoCraft version it is connected to,
  **Check for updates** and **Check now** (the answer stands right beside it), and the update note when there is one.
- The update note's **What's new** button is now **Open release page**.
- **Denoise in Text to image** (every model): a slider right above the Advanced settings. 1.0 makes a new picture as
  before; lower values start from the picture open in PhotoCraft and keep more of it (image to image).
- **Pick object:** a footer button opens a window that selects an object with SAM 3: click it (right-click takes a
  part away, or removes a point) or type its name in Find, then **Use as selection**. With a selection, only that part is shown. Needs
  the SAM 3 file (listed under Additional in the gear window and in the model downloads).
- **Portable version (Windows only for now):** a ZIP with its own Python inside: unpack it anywhere (also a USB stick)
  and double-click **Start PxC.bat**; no setup script, no Python install. Your settings stay in the folder's `data`.
  Other settings names the steps to update it. On Linux PxC installs with `setup-linux.sh` as before.

### Changed
- **Fill, Remove and Expand ×n** make the pictures one after the other, like Sketch: each has its own row in the
  queue window and can be cancelled on its own; the first one arrives sooner and 8 GB cards need the memory of one
  picture only. ×1 is unchanged.
- **↻ for every picture:** each picture of a ×n that you cancel (or that fails) gets its own ↻ in the queue window,
  for every function; it makes just that picture again, with its own seed, as a new layer. ↻ works until you start
  your next run, and only while the picture is open at the same size.
- **Custom LoRAs per model:** each model keeps its own list of custom LoRAs (with their strength and tick), through
  function changes and restarts; switching the model shows that model's list. Save settings no longer keeps LoRAs and
  Load defaults no longer clears them; whether a LoRA fits the model is up to you. The one list you had goes to the model
  chosen at the first start; the other models start empty. Up to six custom LoRAs per model (before: four).
- The Advanced settings row **Original size, up to** is now **Send canvas in original size, up to**, next to the row for the
  reference images; their tooltips are short and say which picture they mean.
- Closing PxC with X when nothing runs asks **Are you sure?** (**Keep open** is the default, **Close** next to it).
- Closing PxC during a run asks in a small PxC window with clear buttons: **Keep open** (the default), **Close & let
  it finish**, **Stop run & close**.
- The close question opens next to the PxC window (right of it, else where there is room), not on it.
- The update steps in Other settings say to copy what is in the folder of the release ZIP over your PxC folder
  (replace the files), instead of unpacking the ZIP into it.
- **Save image** is now Ctrl+Shift+S: Ctrl+S belongs to PhotoCraft and does nothing in PxC.
- The update note names your PxC folder (where to copy the new files) and has an **Open PxC folder** button.
- PxC now needs **PhotoCraft 0.23.1** or newer (before: 0.20.2); with an older one it shows a hint.
- Windows takes **Python 3.10** too (as Linux does); before, it needed 3.11 or newer.
- The Advanced settings start with Steps, CFG and Seed: the small heading SAMPLING is gone.
- A line sits above Custom LoRAs; hovering over a custom LoRA shows its full name.
- Text to Image lists Pixel art under Pixel & glitch again.
- The tooltips of **Batch: open images** and **Batch: folder…** name the functions a batch can run.
- **Undo after Expand** hides the result (the group for ×n) like after Fill and Remove; the larger canvas stays. Redo shows it again.
- **Batch** no longer runs Multi image edit (Refine Image, Upscale and Edit canvas remain).
- MOSS Image: the **Turbo LoRA** sits under the UltraReal LoRA, under the prompt (it was in the Advanced settings);
  it still starts off.
- MOSS Image: the **UltraReal LoRA** starts at strength 0.5 (before 1.0), at every start and model switch; before, the
  slider kept the value of your last run.
- The open **Sampler** list is as wide as the longest sampler name, so every name can be read.
- The remove icon (×) of a custom LoRA and the **Use last seed** icon are a little smaller.
- Runs that closing PhotoCraft or PxC stops stay in the queue as Cancelled after the restart, the direct run too.
- A calmer look: the boxes you type into and every drop-down are a little darker than the window, so they no longer
  look like buttons; all text is white; the slider knobs are smaller; tooltips are white on dark like the buttons.
- Fibo Upscale: the tooltips of **Tiles** and **4x UltraSharp first** are short; Tiles names no other model.
- MiniMax H3 Image: the size is a **Size** drop-down, with **Downsize to canvas** right beside it.
- Model settings: the size of a file shows only while it is missing; a needed LoRA says which functions use it; ↺
  shows only when another file than the expected one is chosen. What a file is for stands in one bracket after its
  kind, “(for: …)”, and SAM 3 is listed as a segmentation model.
- Other settings: **Save image** shows its shortcut; Appearance and Maintenance are one section.
- Multi image edit: the tip “Type @ in the prompt to pick from your reference images” stands under the prompt; the
  longer @ tip under the image slots is gone.
- MiniMax and Flux 3 Edit: no empty gap above **Steps** in the Advanced settings.
- The windows **Pick object**, **Batch mode** and **Dry run** move with the PxC window, like the queue.

### Fixed
- **Minimise with PhotoCraft's own button** (top right) now takes PxC along, as the taskbar did; before, PxC stayed
  open on the desktop.
- **PhotoCraft 0.24:** every run with a selection (Fill, Remove, Edit with a selection, the edge preview, Pick
  object) stopped with "no selection"; it works again, with 0.23.1 as before. PxC also reads the version of 0.24.
- Windows setup with only Python 3.10 (or without 3.13 and with an old py launcher): it took the launcher's version
  list as the Python and failed at the virtual environment. It now says when no Python 3.10 or newer is there and
  offers to install Python 3.13; a failed virtual environment stops the setup with a clear message.
- PxC started under the taskbar when its saved place was there; it now starts inside the visible screen area.
- Escape closes the settings and the other windows again after a click elsewhere or after a list or menu was used.
- The gear window no longer slips behind PhotoCraft: it stays above the PxC window.
- Sending cancelled pictures again with ↻ no longer reorders the queue: each keeps its place.
- Edit with Variants ×2 or more shows **Stop batch** from the start, not only after Stop run.
- PhotoCraft started by PxC saves a new picture into your Pictures folder, not into the PxC folder.
- Switching the Turbo LoRA, or loading a Turbo run from History, no longer marks Steps and CFG as changed (blue dots) in the Advanced settings.
- Check now said "No connection to GitHub" on Windows when Windows did not yet hold the root certificate GitHub now
  uses; PxC then asks through Windows' own curl, which loads it. PxC also tries a second time, and the message names
  the reason (for example "timed out").

## [1.1.1] - 2026-11-25

### Added
- **Save settings / Load defaults** in the Advanced settings: they save and load the settings of the current function
  page (no reference images).
- **Closing PxC during a run** asks whether to stop the run; when PhotoCraft closes, the run stops at ComfyUI too.

### Changed
- Undo and Redo sit in the head next to the gear; Generate takes the full width.
- The style picker shows five styles per row.
- Stop batch shows only while a batch runs; with a small Interface scale, "Add to queue" becomes "Queue" when it does
  not fit.
- Same gaps between all buttons of the Generate row; smaller Save settings and Add LoRA icons.
- New README window picture and example pictures.

### Fixed
- The live preview disappears after queued runs and after Stop.

## [1.1.0] - 2026-11-25

### Added
- **Generate while a run is on:** for Text to Image, Edit, Refine Image and Upscale, Generate becomes **Add to queue**
  for the same function (any model): the picture in front and the settings are taken at the click, the result comes as
  a new layer. Variants ×n become n queue jobs; the first picture runs at once.
- **Queue window:** a row per variant with its number (1/3, 2/3 …), the progress in the Status column, coloured status
  words, columns ordered from what a run is to how far it is, finished rows stay at their place. ✕ stops a waiting or
  running picture, ↻ in the same column runs a stopped or failed one again, ⏸ sits right next to ✕. **Pause all** and
  **Resume all** act on every queued picture; **Clear finished** and **Clear all** clean up.
- **Refine Image** has its own function again (next to Upscale) with one tested prompt per model (Qwen Image 2.1: keep
  the colours, Flux 2: neutral light, Flux 3: restore old photos with its Restore LoRA; Fibo and MiniMax use the
  Flux 2 text). MiniMax H3 Image can refine too.
- **Reroll prompt in Sketch to image and Scribble** (Flux 3, Flux 2, Qwen): the text model writes a new prompt on the
  next run.
- Pick reference images with **@** in the prompt (Multi image edit).
- When ComfyUI runs out of GPU memory, PxC frees it and tries the run once more.
- A thin blue progress line in the head while the window is minimised.

### Changed
- The functions are named the same everywhere, as in the function list: **Text to Image**, **Expand Image**,
  **Fill Selection**, **Remove Selection**, **Edit**, **Refine Image**, **Upscale** (queue, messages, tips, Advanced
  settings, README).
- Undo and Redo are locked during a run (a click on the grey button says why) and leave Upscale out.
- The footer: the queue at the outside, the run history in the **⋯** menu.
- A stopped run keeps the prompt its text model already wrote, so the next run does not write a new one.
- Shorter Sketch to image tip; the README shows the window next to PhotoCraft and a sharper logo.

### Fixed
- The window no longer jumps from the top-left corner at the start and stays above PhotoCraft.
- Undo hides the result layer after Remove, Fill and a direct run.
- Quick Mask in PhotoCraft is switched off before a run takes the picture; only one thread talks to PhotoCraft at a time.
- Cut out is greyed out while a run or a queue job is on.
- Stop batch ends only the batch that runs; queued variants take the picture of their own run.
- No "tile 2" in the status line of functions without tiles.

## [1.0.8] - 2026-11-21

### Added
- **MiniMax H3 Image: Sketch to image and Scribble on photo.** MiniMax is also first in the model list.
- **Style picker:** Styles opens a box of square preview pictures, grouped by chips; Custom prompts are listed in the
  same box (click = use, right-click = use, append, edit or delete). A style replaces a prompt you have not touched.
  Text to image also offers the Edit canvas styles, in the same order.
- **Model variants:** known variants of a model file (for example Kromoss for MOSS Image) are recognised and run with
  their own settings.
- Each custom LoRA row has its own on/off tick.
- **Advanced settings** are grouped; a dot marks every value you changed from the start value.
- Model Links: a coloured chip shows the state of each model; the file list marks the file in use and real
  replacements with dots, with a legend. Undo has no time limit, one step per click.
- The queue window keeps finished runs of other PCs as "Done".

### Changed
- **Generate turns into Stop** while a run is on (with a short guard against double clicks); the Edit tabs are a
  list right under the head chips, and functions and models are two list chips in the head, as wide as their lists.
- PCs sharing one ComfyUI take turns picture by picture.
- Remove: picking it always empties the prompt field; your text comes back when you leave Remove.
- Qwen Image Fill: the layer mask follows the object, so an object drawn larger than the selection is no longer cut
  off. MiniMax Scribble on photo does the same.
- Sketch prompts use SUBJECT as the placeholder; new, shorter tips under the prompt for Edit canvas, Multi image edit
  and Scribble on photo.
- The MOSS prompt writer writes short English prompts.
- Styles renamed alike across modes; eight styles removed; no "Ready" line; no outlines on the blue buttons and the
  progress bar.

### Fixed
- The settings window stays inside the screen's work area and always opens at full height.
- Escape closes the queue or settings window but never stops a run; Stop during a batch ends only that batch.
- Linux: copied pictures stay on the X11 clipboard (with time limits), the batch window keeps its bottom edge.
- Qwen Turbo in Expand runs without the sigma schedule.

## [1.0.7] - 2026-11-19

### Added
- **Update check:** once a day at the start PxC asks GitHub whether a newer version is out (GitHub sees your IP
  address and the PxC version, nothing else). A newer version shows as a blue dot on the gear and a line at the top of
  Gear ▸ Other settings with **What's new** (the release page) and **Skip this version**. **Check now** asks at once;
  untick **Check for updates** to stop it. If you installed with `git clone`, **Update now** runs `git pull` for you.

### Changed
- **Model Links redesigned:** a narrower settings window; you pick the model in a field, and every file has its own
  field that opens the search right below it (instead of the chain icon). One blue button **Download missing files**
  shows the size. Undo, Reset and Check files moved into the menu **⋯**. The pages Model Links and Other settings are
  chips like the function buttons, and **Supported Modes** sits above the mode tiles.

## [1.0.6] - 2026-11-19

### Added
- **Queue window for the whole network:** it lists every run at ComfyUI, your own and those of other PCs, in the
  order they run, with the columns #, Sent by, Picture, Status, Progress, Function and Time. Generate tells every queue
  window how many variants it makes.
- **Progress column:** a text bar for your own running run, the time since start for a run of another PC.
- Orders of different PCs on one ComfyUI run one after the other. When others have jobs waiting, PxC places your next
  batch picture early ("Sent"); Pause and ✕ take it back out.
- Queue window comforts: a double-click on a heading fits the column to its longest text, a right-click on a heading
  resets the widths, widths and window size stay after a restart, Time shows "starts in ~3 min", Delete cancels and
  Space pauses or resumes the selected row, and a clear hint when ComfyUI is not connected.

### Changed
- The Generate row fills the full width: Generate and the variants piece are as wide as the tab "Edit canvas".
- Undo and Redo are square buttons; the one you can use is blue.

### Removed
- The short LICENSE file again: GitHub showed the licence as "Other" with it. The licence stays MIT or Apache-2.0
  (LICENSE-MIT, LICENSE-APACHE).

### Fixed
- Queue columns no longer jump when you drag a column border.
- The queue window opens on Linux (it stopped with a cursor error).

## [1.0.5] - 2026-11-18

### Added
- **Reroll prompt:** a button next to Enhance my Prompt with LLM has the text model write a new prompt.
- The window frame turns blue while PxC has the focus.
- Issue forms, CONTRIBUTING, SECURITY, a CHANGELOG and a LICENSE file that names the MIT or Apache-2.0 choice.

### Changed
- Sketch to image: styles that are not line styles end with "No drawing lines left.", so no sketch lines stay in the
  picture.
- Text to image style prompts cleaned up and merged; the anime golden-sky style has no background any more.
- The window and the report say "PxC" instead of "plugin".
- The last row of model chips is centred; the last-seed icon is smaller.
- Shorter and corrected tooltips (Enhance my Prompt with LLM, the MiniMax Text to image tip and others).
- README: a personal note, a new feature list and a square logo.

### Fixed
- A test of cancelling Describe Canvas failed now and then on Windows.

## [1.0.4] - 2026-11-17

### Changed
- MiniMax H3 Image: Edit and Multi image edit now start at 4 MP with the prompt writer off (a blind test showed no
  gain from it at 4 MP, at about 50 s extra per picture). The Qwen 3.5 9B writer is optional for MiniMax, the download
  drops to about 38 GB.
- README: an Examples section with before/after pictures for every function, Text to image with built-in styles, and
  new window screenshots.

### Removed
- `check-windows.bat` (a developer diagnosis tool).

## [1.0.3] - 2026-11-17

### Changed
- README rebuilt: "Before you start" lists the requirements, then one complete install guide each for Windows and
  Linux; every step is written only once.
- Shorter texts in Functions and More in the window; disk space corrected to 13 to 19 GB per model.

## [1.0.2] - 2026-11-17

### Fixed
- An own function icon file is closed right after reading (Windows test failure in 1.0.1).

### Changed
- README shorter and clearer; the model download tables show the ComfyUI folder below each file name.

## [1.0.1] - 2026-11-17

### Changed
- README: shorter quick start (ComfyUI and the KJNodes add-on in one point, no graphics card line, no tab details).

### Fixed
- Two tests now pass on the CI machines of the install matrix (Linux program name, slow refused connection on Windows).

## [1.0.0] - 2026-11-17

First release of **PxC**: generative AI for PhotoCraft with local models through ComfyUI. Results arrive as new layers
in your document.

### Added
- Six functions: Text to image, Expand, Fill, Remove, Edit (with Sketch to image and Scribble tabs) and
  Upscale / Refine; plus Remove background.
- Seven models: Flux 3 Klein, Flux 2 Klein, Qwen Image 2.1, Fibo 2.0 Edit Turbo, Krea 2 Turbo, MOSS Image and
  MiniMax H3 Image.
- Windows 10/11 and Linux, an NVIDIA graphics card, PhotoCraft 0.20.2 or newer.
- One custom node pack: ComfyUI-KJNodes.

[Unreleased]: ../../compare/v1.2.0...HEAD
[1.2.0]: ../../compare/v1.1.1...v1.2.0
[1.1.1]: ../../compare/v1.1.0...v1.1.1
[1.1.0]: ../../compare/v1.0.8...v1.1.0
[1.0.8]: ../../compare/v1.0.7...v1.0.8
[1.0.7]: ../../compare/v1.0.6...v1.0.7
[1.0.6]: ../../compare/v1.0.5...v1.0.6
[1.0.5]: ../../compare/v1.0.4...v1.0.5
[1.0.4]: ../../compare/v1.0.3...v1.0.4
[1.0.3]: ../../compare/v1.0.2...v1.0.3
[1.0.2]: ../../compare/v1.0.1...v1.0.2
[1.0.1]: ../../compare/v1.0.0...v1.0.1
[1.0.0]: ../../releases/tag/v1.0.0
