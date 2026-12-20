# Install on Linux

[← Back to the README](../README.md)

> [!IMPORTANT]
> **Some models need a node pack in ComfyUI, and “Download missing files” does not install it.** Install it on the computer that runs ComfyUI, then restart ComfyUI:
> - **Kandinsky ImageSR:** `kandinsky-imagesr`, version 0.2.2 or newer: install it in ComfyUI Manager (or with git, see [Model downloads](model-downloads.md#kandinsky)).
> - **Flux 2, Ideogram 4 and 4.6, Layout to Image, Upscale with Flux 3, the tiles of Upscale with Fibo:** [ComfyUI-KJNodes](https://github.com/kijai/ComfyUI-KJNodes) ([ComfyUI Easy Install](https://github.com/Tavris1/ComfyUI-Easy-Install) includes it).

1. **System packages** (Python 3.10+ with tkinter and venv):

   ```bash
   # Debian/Ubuntu
   sudo apt install python3 python3-tk python3-venv
   # Fedora
   sudo dnf install python3 python3-tkinter
   # Arch
   sudo pacman -S python tk
   # optional, to paste pictures from the clipboard: wl-clipboard (Wayland) or xclip (X11)
   sudo apt install wl-clipboard xclip
   # only if setup-linux.sh says libXcursor is missing (needed to drag pictures onto the reference slots)
   sudo apt install libxcursor1      # Fedora: libXcursor, Arch: libxcursor
   ```

2. **Get PxC**: best with git, so you can update later with one button (**Update now**): `git clone https://github.com/phil-haderer/pxc.git`. Without git: click **Code ▸ Download ZIP** (green button on the repository's main page) and unpack it.
   **PhotoCraft as an AppImage** (from the [PhotoCraft releases](https://github.com/storytold/photocraft/releases), the `linux-x86_64` file on a normal PC): start it once before the setup. It then adds itself to your application menu, and the setup finds it there wherever it lies. If it is not executable yet, the setup offers to fix that; if it cannot start because FUSE is missing, the setup prints the command for your distribution (Ubuntu 24.04 / Mint 22: `sudo apt install libfuse2t64`).

3. **Set up**: open a terminal in the PxC folder and run `./setup-linux.sh`. It makes a private Python environment, installs the packages and adds **PxC** to your application menu. It never installs system packages itself; if something is missing it prints the command for your distribution. (`./setup-linux.sh --check` only looks and changes nothing.)
4. **Start**: start ComfyUI, close PhotoCraft if it is open, then start **PxC** from the menu (or run `./pxc.sh`). PhotoCraft is found through its own menu entry, in `PATH`, `/opt`, `/usr/bin`, your home folder, `~/Applications`, `~/AppImages`, `~/.local/bin`, as an AppImage or as a Flatpak. If it is somewhere else, PxC asks for it once (in your desktop's file dialog) and remembers it; if you move or update the AppImage later, PxC finds it again.
5. **Get a model and generate**: as in steps 4 and 5 of [Install on Windows](install-windows.md).
