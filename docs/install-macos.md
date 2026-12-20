# Install on macOS (beta)

[← Back to the README](../README.md)

macOS support is new and has been tested on few Macs so far: please tell us in the **Issues** of this repository what works and what does not (your Mac, macOS version and, for errors, the Terminal output).

> [!IMPORTANT]
> **Some models need a node pack in ComfyUI, and “Download missing files” does not install it.** Install it on the computer that runs ComfyUI, then restart ComfyUI:
> - **Kandinsky ImageSR:** `kandinsky-imagesr`, version 0.2.2 or newer: install it in ComfyUI Manager (or with git, see [Model downloads](model-downloads.md#kandinsky)).
> - **Flux 2, Ideogram 4 and 4.6, Layout to Image, Upscale with Flux 3, the tiles of Upscale with Fibo:** [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) ([ComfyUI Easy Install](https://github.com/Tavris1/ComfyUI-Easy-Install) includes it).

1. **Python 3.13:** install it from [python.org](https://www.python.org/downloads/macos/) ("macOS 64-bit universal2"); it brings Tk.
2. **Get PxC:** download `pxc-<version>-macos.zip` from the newest release on the **Releases** page of this repository and double-click it; you get a folder `pxc`. Move it where you want to keep it. With git instead (then **Update now** works later): `git clone https://github.com/phil-haderer/pxc.git`.
3. **Set up:** open Terminal, type `cd ` (with a space), drag the `pxc` folder into the window, press Return, then run `./setup-mac.sh`. It makes a private Python environment, installs the packages and looks for PhotoCraft.app. (`./setup-mac.sh --check` only looks and changes nothing.)
4. **Start:** start ComfyUI, close PhotoCraft if it is open, then double-click **`PxC.command`** in the folder (the first time: right-click ▸ Open ▸ Open, because macOS asks). PhotoCraft opens and the PxC window appears next to it. If PhotoCraft is not found: `PHOTOCRAFT=/path/to/PhotoCraft.app ./PxC.command`.
5. **ComfyUI on another computer:** start it there with `--listen`, then enter its address in gear <img src="../readme-images/icons/gear.png" alt="gear" width="20" height="20"> ▸ **Other settings** ▸ **ComfyUI address**, e.g. `http://192.168.0.10:8188`; a green tick means it works.
6. **Get a model and generate**: as in steps 4 and 5 of [Install on Windows](install-windows.md) (download the models on the computer that runs ComfyUI).
