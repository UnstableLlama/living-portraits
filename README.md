# Living Portraits

Turn one portrait and a movement description into a short, silent MP4. The studio runs locally in your browser. The first build uses Wan 2.2 TI2V 5B through a dedicated ComfyUI process. No account or API key is built into the application.

[Download ZIP](https://github.com/UnstableLlama/living-portraits/archive/refs/heads/main.zip) · [Step-by-step guide](HOWTO.md) · [Troubleshooting](HOWTO.md#troubleshooting)

## Try it with no GPU

Extract the ZIP and double-click **Preview.bat** on Windows, or open **ui/index.html** on any desktop. No Python, driver, model download or server is needed. Choose a portrait, drag it to reframe, select a motion and save the exact crop as a PNG. Video generation is disabled in this mode.

For video, follow the NVIDIA steps below. **Install.bat** is only for the full Windows setup.

**Experimental preview.** The interface was tested on macOS and the controller was tested with a simulated renderer. The Windows and Linux installers, CUDA inference and low-memory settings still need hardware testing. The [ComfyUI guide](https://docs.comfy.org/tutorials/video/wan/wan2_2) targets 8 GB VRAM for this model. A 4 GB laptop GPU with 16 GB system RAM may run out of memory even on Preview. No time estimates have been measured for this build.

## Windows, NVIDIA GPU

1. Extract the entire ZIP to a short writable local path like `C:\LivingPortraits`. Keep it outside any synced folder if the portraits are private. Use 64-bit Windows 10/11, an up-to-date NVIDIA driver, and at least 32 GB of free disk space.
2. Double-click **Install.bat**. Review the download notice, then press a key. Leave the window open until setup completes. Setup fetches a checksum-verified 7-Zip console extractor, NVIDIA ComfyUI portable with embedded Python, and three model files. Total downloads are about 20 GB. If the connection drops, run Install again to resume.
3. Double-click **Start.bat**. Keep its console open. The studio opens in your default browser. If it does not open, copy the printed 127.0.0.1 address into your browser.
4. Choose an image, drag to reframe it, then pick **Soft smile** or describe a small movement. Start on **Preview**. Click **Generate video** once. The original image is unchanged.
5. The MP4 is saved in **Clips**. **Save MP4** also downloads a copy. Click **Quit** to stop the local engine. Closing the browser tab alone leaves it running.

## First hardware test

Plug the laptop into power and close memory-heavy software. Start with an ordinary test picture, a single visible face and an uncluttered background. Try “The subject blinks once, then smiles slightly. The camera stays still.” Check that the exported MP4 plays all the way through. Record GPU name, dedicated VRAM, RAM, driver, elapsed time, and any errors before trying a longer preset. If it runs out of memory on Preview, stop there. The bigger presets require more memory.

| Preset | Landscape | Frames at 24 fps |
| --- | --- | --- |
| Preview | 416 × 256 | 49 |
| Standard | 640 × 352 | 73 |
| Quality | 832 × 480 | 121 |

Portrait swaps the dimensions. The labels round playback time to whole seconds. A new seed is chosen on each render.

## Linux, NVIDIA GPU

Use x86-64, Python 3.11 or 3.12 with venv, curl, tar, sha256sum, and a recent NVIDIA driver. Allow about 35 GB free. Run `bash install.sh`, then `bash start.sh`. This sets up a project-local virtual environment. The Linux installer resolves Python dependencies during setup.

## Troubleshooting and privacy

- A failed checksum stops setup. Check the source before retrying. A changed extractor may need an updated checksum. Never skip verification. Interrupted model transfers use .part files in runtime/ComfyUI/models.
- Engine errors are logged to engine.log. Avoid sharing the whole log, which may include paths, prompts or diagnostic data. Check for a previous session on local port 8197. Only one job runs at a time.
- The portrait is cropped in the browser. Its PNG is temporarily stored under runtime/ComfyUI/input and removed after each job under normal shutdown. A crash or forced exit can leave files there. ComfyUI may keep local history or previews. Clips remain until you remove them.
- All application endpoints bind to loopback. Do not expose them to a network. No remote rendering or automatic publishing. Quit before moving or removing the installation. Back up Clips first.

## Development

Run `python3 app.py --interface-only` to try framing without weights. Video generation is disabled in this mode. Run `python3 -m unittest discover -s tests -v` for the standard-library tests. The renderer is mocked. The tests do not measure model performance.

The launcher uses [ComfyUI v0.49.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.49.0), [7-Zip](https://www.7-zip.org/), and [Comfy-Org's Wan 2.2 files](https://huggingface.co/Comfy-Org/Wan-2.2). See [Wan 2.2 TI2V 5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) for model terms. Weights and third-party runtimes are downloaded separately. The model revision, download URLs, byte counts and SHA-256 values are in models.json.
