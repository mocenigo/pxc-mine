# Documentation / Usage Tips

[← Back to the README](../README.md)

You pick a **function** at the top, type a prompt and press **Generate**. PxC sends the picture (or the selection)
to ComfyUI and puts the result back into PhotoCraft as a new layer in a group, with a soft layer mask where that makes sense.

On this page: [Functions at a glance](#functions-at-a-glance) (every function and mode with its tips) · [Which model offers which function](#which-model-offers-which-function) · [Model files](#model-files) · [More features](#more-features) · [Shortcuts](#shortcuts)

## Functions at a glance

### Text to Image

<img src="../readme-images/icons/text-to-image.png" alt="" width="20" height="20">

- A new picture from text only, as a new layer.
- With **Denoise** below 1.0 it starts from the picture open in PhotoCraft and keeps more of it the lower you go (image to image). Qwen Image keeps much more of your picture than the other models at the same value.
- **Prompt Templates** add a ready-made style ([examples](styles.md)).
- MOSS Image: 35 steps give the most detail.

### Layout to Image

<img src="../readme-images/icons/layout.png" alt="" width="20" height="20">

- Press **Draw layout** (or L) and draw boxes where objects, people and texts go; describe each box.
- The prompt field describes the whole scene and its style.
- **Load canvas as background** (over the canvas in the Layout window) puts your PhotoCraft picture behind the boxes, so you can draw them where things are; the **Opacity** slider beside it sets how strongly it shows, **Remove** takes it away.
- **Templates** in the Layout window save the boxes with the prompt and load them again.
- Ideogram 4.6, Ideogram 4, MOSS Image and Flux 3.

### Expand Image

<img src="../readme-images/icons/expand.png" alt="" width="20" height="20">

- Extend the canvas with the Crop tool and fill the new area white.
- PxC paints the new area.
- Leave the prompt empty, or describe only the surroundings (place, light), never the main subject.

### Fill Selection

<img src="../readme-images/icons/fill.png" alt="" width="20" height="20">

- Changes only the area you select. Choose one of two buttons over the prompt ("Add something new" is chosen at first). Both work with Ideogram 4.6, Qwen Image 2.1, Flux 3, Flux 2, Fibo and MiniMax H3 Image.
- **Prompt Templates** has ready sentences for both buttons, with and without a reference image; click one and type over the selected word.
- Fill and Remove make three variants (×3); a small window shows them, one click puts that one in PhotoCraft. If none fits, run again.

#### Add something new

- **Without a prompt this is Generative Fill as in Photoshop:** leave the prompt empty and the selection is filled to blend into its surroundings, for example to cover a stain, replace part of a landscape or remove an object. It works with every model that can edit pictures: Ideogram 4.6, Qwen Image 2.1, Flux 3, Flux 2, Fibo and MiniMax H3 Image.
- **With a prompt** it puts a new object into the selection. Describe only what should appear in the selection, not the whole picture: "a red bicycle", not "a street with a red bicycle".
- Draw the selection about the size the new object should have.
- **With a reference image** (Ideogram 4.6, Qwen Image 2.1, Flux 2, Flux 3, MiniMax H3 Image; experimental with Flux 3): put one image into the slot under the prompt and say what to do with it, e.g. "place the cup from image 2 on the table" (type @ to pick its name).
- **Context matters most here**, so it stands right under Generate: the new object is not in the picture yet, and the model judges its size, light and shadow only from the surroundings it sees around your selection. A new object that casts a shadow or gives off light changes more of the picture than the selection. Is its shadow or light cut off? Raise **Context** or select a larger area.
- Ideogram 4.6 sends the area around your selection and tells the model the place itself, so "Enable Magic Prompt" stays off (grey) here.

#### Edit what's there

- Changes only what is already in the selection, e.g. "make the table marble". It needs a prompt and sends it as you wrote it.
- The result may reach past the selection where the new object is larger.
- **With a reference image** (Ideogram 4.6, Qwen Image 2.1, Flux 2, Flux 3, MiniMax H3 Image): name both images, e.g. "make the jacket in image 1 the pattern of image 2" or "replace the tree in image 1 with the baobab tree from image 2".
- **Context matters less here**, so it stays in the Advanced settings: what you change is already in the selection and shows the model its size, light and place. More Context only spreads the model's pixels over a larger area, which makes a large selection softer and the run slower.
- Ideogram 4.6 runs Magic Prompt here unless you untick "Enable Magic Prompt": it usually helps, but can change more than you asked for. Unticked, some edits fail.

### Remove Selection

<img src="../readme-images/icons/remove.png" alt="" width="20" height="20">

- Draw a selection around any object, with a little margin, and name it in the prompt field ("car"). It is removed and the background is filled in.
- Select the whole object with a little margin, its shadow included (a part outside the selection stays).
- Name it in a word or two ("lamp", "dump truck"). Describing the surroundings ("held in the hand") can remove them too.
- Keep other objects out of the selection: what reaches into it often goes as well.
- A rest is left? Pick another of the three variants, or run Remove again on the result.
- Qwen Image 2.1 and Flux 2 Klein remove most reliably; Flux 3 Klein and Fibo sometimes leave part of the object; Flux 3 with an empty prompt works well.

### Edit

<img src="../readme-images/icons/edit.png" alt="" width="20" height="20">

Five modes in a list.

#### Edit image

- Changes the whole picture based on your prompt.
- Say what should change, not what the whole picture should become: "make the sky stormy" keeps more than "turn this into a stormy evening".
- Add "keep the layout" (or "keep the composition and the positions") to change less of the picture; it never hurts.
- Or use one of the many **Prompt Templates** (painting, comic, film look ...), which have ready-made edits.

#### Multi image edit

- Edits the picture with reference images (drop or paste images into the slots); can also create new images from a blank canvas.
- Type @ in the prompt to pick a reference image, or click the tag on a slot to put it where your cursor is.
- Name the reference by its tag ("image 2") and say where the object goes and how big it is.
- Highly experimental: the models often change more of the picture than you asked for, or get the size of an added object wrong. Use one reference image per edit and add the next one in a second run.

#### Sketch to image

- Turns a sketch on a white canvas into a picture in the style you choose under **Prompt Templates** (photo, painting, comic ...).
- Replace `SUBJECT` in the prompt box with the subject, and name the surroundings too ("a dog on the grass"), so the object sits in the scene.
- Needs the model's prompt writer file (see [Model downloads](model-downloads.md)). Fibo and MiniMax run it without one.

#### Scribble on photo

- Turns scribbles on a photo into real objects: scribble in bright red or green, or on a layer of its own; only that place changes.
- Replace `SUBJECT` in the prompt with what goes there; name the surroundings too ("a dog on the grass").

#### Scribble with reference

- Like Scribble on photo, but with a reference image: what it shows is placed where you scribbled.
- Replace `SUBJECT` with what it shows ("a beagle dog").

### Refine Image

<img src="../readme-images/icons/refine.png" alt="" width="20" height="20">

- The picture is cleaned up at the same size, as a new layer.
- Each model has one ready-made prompt for it in the prompt field. With Kandinsky ImageSR there is no prompt: it works at 1x, and the **Creativity** slider sets how much new detail it adds.
- Pull **Mix Source/New** below 100 % when the result looks over-sharp.

### Upscale

<img src="../readme-images/icons/upscale.png" alt="" width="20" height="20">

- Pick a factor (1.5x to 4x) in the row "Upscale factor". The whole picture is enlarged into a new document, up to 16 MP. Fibo goes up to 3x.
- **Kandinsky ImageSR 2.0** enlarges 1.5x to 4x without a prompt; the **Creativity** slider (0 to 8) sets how much new detail it adds. With 8 GB of VRAM 3x and 4x can take many minutes, and Stop only works once the picture is finished. It needs the node pack [kandinsky-imagesr](https://github.com/kandinskylab/kandinsky-image-sr), diffusers 0.41.0 or newer in ComfyUI's Python, and an NVIDIA graphics card in ComfyUI's computer ([details](model-downloads.md)).
- Pull **Mix Source/New** below 100 % when the result looks over-sharp.

## Which model offers which function

Not every model offers every function or mode: Krea, for example, only does Text to Image. Every function and model starts with its tested settings; change them under Advanced settings if you like.

| | Flux 3 | Flux 2 | Qwen Image 2.1 | Fibo | Krea 2 | MOSS | MiniMax | Z-Image | Ideogram 4 | Ideogram 4.6 | Kandinsky | Your models |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| Text to Image | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | | ✓ |
| Layout to Image (draw boxes) | ✓ | | | | | ✓ | | | ✓ | ✓ | | |
| Fill Selection | ✓ | ✓ | ✓ | ✓ | | | ✓ | | | ✓ | | |
| Upscale (new file) | ✓ | ✓ | ✓ | ✓ | | | | | | | ✓ | |
| Refine Image (same size) | ✓ | ✓ | ✓ | ✓ | | | ✓ | | | | ✓ | |
| Edit › Edit image | ✓ | ✓ | ✓ | ✓ | | | ✓ | | | ✓ | | |
| Edit › Multi image edit (experimental) | ✓ | ✓ | ✓ | | | | ✓ | | | ✓ | | |
| Edit › Sketch to image | ✓ | ✓ | ✓ | ✓ | | | ✓ | | | | | |
| Edit › Scribble on photo | ✓ | ✓ | ✓ | ✓ | | | ✓ | | | | | |
| Edit › Scribble with reference | ✓ | ✓ | ✓ | | | | | | | | | |
| Remove Selection | ✓ | ✓ | ✓ | ✓ | | | | | | ✓ | | |
| Expand Image | ✓ | ✓ | ✓ | ✓ | | | ✓ | | | ✓ | | |

## Model files

- **Download missing files** (gear window ▸ the model) gets each model as one pack, every file in the right ComfyUI folder. The lists for downloading by hand are on [Model downloads](model-downloads.md).
- Already have a model? Pick your own file in the gear window ▸ Model Links: bf16, fp8, nvfp4, or GGUF with [ComfyUI-GGUF](https://github.com/city96/ComfyUI-GGUF).
- Keep your models in a shared folder or under other names? **Link** picks the file; for symlinks, the live preview decoders and the Kandinsky bundle folder see [Model files and their folders](models-map.md) (every path, size and SHA-256, also as [plain text](models-map.txt)).
- Seven other versions (Qwen Image 2.1 Turbo, MOSS Image Base, Kromoss, Fibo 2.0 Dev, Krea 2 Turbo fp8, MiniMax H3 w4a8, Z-Image Base) are recognised and run with their model-card settings.
- **Hide this model** is for models you do not use; **Check files** (Model Links ▸ ⋯) finds damaged downloads.

## More features

**Prompts**
- <img src="../readme-images/icons/palette.png" alt="" width="20" height="20">&nbsp;**Prompt Templates** add a ready-made style ([examples](styles.md)) or one of your own saved prompts.
- <img src="../readme-images/icons/describe.png" alt="" width="20" height="20">&nbsp;**Describe Canvas:** an LLM describes your picture, so you can reuse the description as a prompt for Text to Image.
- **Enhance my Prompt with LLM** (Text to Image, Fill Selection, Edit image, Multi image edit): a text model rewrites your prompt in detail; for edits it looks at the canvas and reference images first, and **Reroll prompt** has it write a new one. In Sketch to image, Scribble on photo and Scribble with reference it reads your drawing and writes the full prompt itself. In Remove Selection it names what to remove when you leave the prompt empty. MiniMax H3 Image offers it in Text to Image and Edit image only.

**Results**
- **Variants:** several results as layers in one group; Fill and Remove instead show three versions in a small window beside PxC, where you pick one. A **live preview** shows the picture while it is made.
- <img src="../readme-images/icons/undo.png" alt="" width="20" height="20">&nbsp;<img src="../readme-images/icons/redo.png" alt="" width="20" height="20">&nbsp;**Undo / Redo** in the header take back or bring back the last AI result.
- <img src="../readme-images/icons/history.png" alt="" width="20" height="20">&nbsp;**History** (⋯ menu, bottom right) brings back earlier settings.
- **Clean VRAM** (⋯ menu) unloads every model from the GPU memory in ComfyUI.
- **Save every image automatically** (Other settings ▸ Save image): one tick per function. Saved Text to Image and Layout to Image pictures keep their settings: drop one on PxC to load its prompt or all its settings again.

**Selection, reference pictures and cut-out**
- <img src="../readme-images/icons/cut.png" alt="" width="20" height="20">&nbsp;**Cut out** (scissors, bottom right): one window with four tabs. **BiRefNet** and **RMBG-2.0** cut out the main object (press Compute), **SAM 3** selects what you click or name, **RMBG-3.0** draws a soft mask also for glass, hair and smoke (optionally with a note what the object is made of). With a selection, only the rectangle around it is used (lasso or rectangle). **Create layer with mask** adds a copy of the picture with the mask as a new layer; **Use as selection** makes it the selection, ready for Fill or Remove. **Grow** (bottom right) makes the blue area wider (plus) or narrower (minus) by whole pixels; press **Refresh** to see it. Needs the optional files under [Model downloads](model-downloads.md).
- Drop, paste (Ctrl+V) or add pictures to the **reference slots**; name a slot in the prompt with **@** or a click on its tag. The scissors on a slot cut out its background with BiRefNet.

**Queue, batch and team use**
- While a run is on, Generate becomes **Add to queue** (Text to Image, Layout to Image, Edit image, Refine Image, Upscale).
- <img src="../readme-images/icons/batch.png" alt="" width="20" height="20">&nbsp;**Batch** runs Refine Image, Upscale or Edit image on all open pictures or a whole folder.
- <img src="../readme-images/icons/queue.png" alt="" width="20" height="20">&nbsp;The **queue** window (Q, or the list symbol at the bottom right) shows every waiting and running job with its progress.
- **Team use:** run ComfyUI on one strong PC or server and point several PxC installations at it (gear window ▸ Other settings ▸ ComfyUI address). The queue lists your own jobs and, read-only, the jobs of the others, and the progress bar shows how many jobs are ahead of yours.

**Settings and files**
- **Save settings** / **Load defaults** at the bottom of Advanced settings; a blue dot marks a changed value.
- **Custom LoRAs** (their own fold-out above Advanced settings ▸ Add): each model keeps its own list, with no limit on the number. **Disable custom LoRAs in PxC** (Other settings) hides them and sends none.
- **Trigger words** (optional): with [ComfyUI-Lora-Manager](https://github.com/willmiao/ComfyUI-Lora-Manager) installed in ComfyUI, a tag icon in a custom LoRA's row lists its trigger words (a word, several or a whole sentence); a click adds one to the prompt. Other settings ▸ LoRA Manager can add them by itself when you pick a LoRA. Without it everything works as before.
- **Start ComfyUI from PxC:** gear window ▸ Other settings ▸ **Start ComfyUI** ▸ **ComfyUI start file** (for the portable ComfyUI `run_nvidia_gpu.bat`), then **Start ComfyUI**, or tick **Start ComfyUI when PxC starts**. Only for ComfyUI on this computer; off by default.
- Window too small or too big? Gear <img src="../readme-images/icons/gear.png" alt="gear" width="20" height="20"> window ▸ **Other settings** ▸ **Interface scale**.

## Shortcuts

The shortcuts work only while the PxC window is active: click into it first.

| Shortcut | Does |
|---|---|
| Ctrl+Enter | Generate |
| Ctrl+Alt+Enter | Stop the run |
| Ctrl+Shift+S | Save image |
| Ctrl+C | Copy canvas (in a text field it copies the text) |
| Q | Open the queue |
| L | Open the Layout window (while Layout to Image is the function) |
| A | Open or close the Advanced settings |
| C | Open the Cut out window |
| Esc | Close the queue or the settings |
