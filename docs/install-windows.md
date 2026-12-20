# Install on Windows

[← Back to the README](../README.md)

There are three ways to get PxC. They differ in what you need and in how you [update](update.md) later:

| Way | You need | Update later |
|---|---|---|
| **A. Portable ZIP** (easiest to start) | nothing else: it brings its own Python | copy the new portable ZIP over it |
| **B. ZIP and setup** | Python 3.10 or newer (the setup offers to install it) | copy the new ZIP over it |
| **C. git and setup** (recommended, easy updates) | Python 3.10 or newer and [Git](https://git-scm.com/downloads/win) | one button: **Update now** |

> [!IMPORTANT]
> **Some models need a node pack in ComfyUI, and “Download missing files” does not install it.** Install it on the computer that runs ComfyUI, then restart ComfyUI:
> - **Kandinsky ImageSR:** `kandinsky-imagesr`, version 0.2.2 or newer: install it in ComfyUI Manager (or with git, see [Model downloads](model-downloads.md#kandinsky)).
> - **Flux 2, Ideogram 4 and 4.6, Layout to Image, Upscale with Flux 3, the tiles of Upscale with Fibo:** [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) ([ComfyUI Easy Install](https://github.com/Tavris1/ComfyUI-Easy-Install) includes it).

1. **Get PxC**, one of:
   - **A. Portable:** download `pxc-<version>-windows-portable.zip` from the newest release on the **Releases** page of this repository (right side of the page) and unpack it to a folder you keep. Skip step 2. Settings stay in the folder `data` beside it, so you can move or copy the whole folder. The ZIP is not signed, so Windows SmartScreen may ask once (More info ▸ Run anyway).
   - **B. ZIP:** click **Code ▸ Download ZIP** (green button on the repository's main page) and unpack it to a folder you keep, for example `C:\programs\pxc`.
   - **C. git:** open a terminal in the folder where PxC should go and run `git clone https://github.com/phil-haderer/pxc.git`.
2. **Set up** (only B and C): double-click **`setup-windows.bat`** in the PxC folder. It sets everything up and puts **PxC** on your desktop; it finds `photocraft.exe` itself and asks once if it can't. No Python yet? It offers to install Python 3.13 with one key press. Otherwise it opens the download page: install Python 3.13 with the default options, then run `setup-windows.bat` again.
3. **Start**: start ComfyUI, close PhotoCraft if it is open, then double-click **PxC** on your desktop (portable: **`Start PxC.bat`** in the folder `PxC`). PhotoCraft opens and the PxC window appears next to it. The portable version finds PhotoCraft by itself; if not: `Start PxC.bat --photocraft "C:\path\to\photocraft.exe"`, or put the path into `data\config.toml` in the PxC folder (`[photocraft]` then `exe = 'C:\path\to\photocraft.exe'`, see `config.example.toml`).
4. **Get a model**: in the PxC window click the gear <img src="../readme-images/icons/gear.png" alt="gear" width="20" height="20"> ▸ pick a model ▸ **Download missing files**, then restart ComfyUI (it reads its model folders only when it starts). **Starter pack we recommend:** **Qwen Image 2.1** for editing (Fill, Remove, Expand, Edit, Upscale) and **MOSS Image** for Text to Image, about 30 GB together. **Flux 3 Klein** and **Ideogram 4.6** need a free Hugging Face account once (the button opens the page; log in and accept the licence there). You can also download the files by hand: see [Model downloads](model-downloads.md).
5. **Generate**: pick a function and a model, type a prompt and press **Generate** (Ctrl+Enter). The status line at the bottom tells you what is happening.
