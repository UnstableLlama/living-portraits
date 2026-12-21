# Living Portraits

Turn one portrait and a movement description into a short, silent MP4. The studio runs locally in your browser. The first build uses Wan 2.2 TI2V 5B through a dedicated ComfyUI process. No account or API key is built into the application.

**[Download ZIP](https://github.com/UnstableLlama/living-portraits/archive/refs/heads/main.zip)** · [No GPU](#try-the-studio-without-a-graphics-card) · [Windows](#render-on-a-windows-pc-with-nvidia-graphics) · [Linux](#linux) · [Troubleshooting](#troubleshooting)

## How to get started

[Download the ZIP](https://github.com/UnstableLlama/living-portraits/archive/refs/heads/main.zip). In Windows Explorer, right-click the ZIP and choose **Extract All**. Open the extracted folder containing this guide. Keep the files and the `ui` folder together.

## Try the studio without a graphics card

1. Double-click **Preview.bat**. If your PC restricts batch files, open **ui** and double-click **index.html** instead. It runs in a modern desktop browser. You should see **Preview only**.
2. Choose a JPEG, PNG or WebP smaller than 25 MB. A tall image starts in Portrait mode. The canvas shows the exact crop the model would receive.
3. Choose **Portrait** or **Landscape**. Click **Fit** to show the whole photo. Use **Zoom** or the mouse wheel to zoom in or out. Extra space stays black in both the saved crop and the frame sent to the model. Drag to reposition the picture. **Reset** centers the image and returns to 100%.
4. Select **Soft smile**, **Breeze** or **Slow push in**. Edit the text in Motion. This sets the instruction for a future render. The offline preview does not simulate motion or save the prompt.
5. Select **Preview** under Clip length and click **Save crop**. Open the downloaded PNG. It should be 416 × 256 in Landscape or 256 × 416 in Portrait. Try the other presets to check the crop at different sizes.
6. Close the tab when finished. There is no background process to stop.

**Generate video** stays disabled here by design. This check exercises the interface and image preparation only. It works offline after extraction. Skip Install.bat on a computer without NVIDIA hardware.

## Render on a Windows PC with NVIDIA graphics

**Experimental preview.** The interface was tested on macOS and the controller was tested with a simulated renderer. The Windows and Linux installers, CUDA inference and low-memory settings still need hardware testing. The [ComfyUI guide](https://docs.comfy.org/tutorials/video/wan/wan2_2) targets 8 GB VRAM for this model. A 4 GB laptop GPU with 16 GB system RAM may run out of memory even on Preview. No time estimates have been measured for this build.

Use 64-bit Windows 10 or 11 on an x64 PC. Open Task Manager with Ctrl + Shift + Esc, select Performance, then the NVIDIA GPU. Check the total under **Dedicated GPU memory**. The small preset is experimental on 4 GB. Shared system memory does not count toward this figure.

1. Put the extracted folder in a writable location with a short path, outside cloud sync. Allow 32 GB free. Setup downloads about 20 GB. A current NVIDIA driver and internet connection are required for setup.
2. Run **Install.bat** once. Setup includes embedded Python, so no separate Python installation is needed. Check the GPU details and wait for **Setup complete**. The installer downloads an isolated runtime and verifies the model files. A temporary interruption can usually be resumed by running Install again.
3. Run **Start.bat** and keep the console window open. Use the tab marked **Local engine**. If needed, open the 127.0.0.1 address printed in the console. It changes each session.
4. Load a picture you have permission to use. Start with one face in good light. Use **Zoom** and drag to frame the eyes, chin and some space above the head. The crop you see is the first frame sent to the model.
5. Choose **Preview** and enter a short instruction such as “She blinks once and gives a small smile. The camera stays still.” Click **Generate video**. Rendering can take many minutes. The timer shows elapsed time. **Cancel render** asks the engine to stop.
6. Play the result. Each successful render saves a new silent MP4 in **Clips**. **Save MP4** downloads another copy. Try Standard or Quality only after a successful small render.
7. Click **Quit** to shut down the local engine. Closing just the browser tab leaves the launcher running.

## Clip sizes

| Preset | Landscape | Frames at 24 fps |
| --- | --- | --- |
| Preview | 416 × 256 | 49 |
| Standard | 640 × 352 | 73 |
| Quality | 832 × 480 | 121 |

Portrait swaps the dimensions. The labels round playback time to whole seconds. A new seed is chosen on each render.

## Linux

Use x86-64, Python 3.11 or 3.12 with venv, curl, tar, sha256sum, and a recent NVIDIA driver. Allow about 35 GB free.

```bash
bash install.sh
bash start.sh
```

Use the same rendering steps and Quit button as [Windows](#render-on-a-windows-pc-with-nvidia-graphics).

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Blank page or unstyled controls | Extract the whole ZIP. Check that ui contains index.html, style.css and app.js. Open index.html in Edge, Chrome or Firefox. |
| Generate stays gray | Preview only always disables generation. In Local engine mode, load a portrait and enter a motion prompt. |
| No NVIDIA driver or CUDA unavailable | Use Preview.bat for the interface. For rendering check the NVIDIA driver and restart the PC after updating it. |
| Checksum mismatch | Stop. Inspect the exact file and source listed in the installer. A changed upstream file needs review. Do not bypass the check. |
| Engine port in use | Quit the other studio session before starting a new one. |
| Out of memory or heavy paging | Cancel the render. Close other GPU-heavy programs and try Preview. If that fails, the GPU or system RAM may be insufficient. |
| Engine stopped | Read the last lines of engine.log in the application folder. Check free disk space, then restart once. |

## Privacy and local files

- The portrait is cropped in the browser. Its PNG is temporarily stored under runtime/ComfyUI/input and removed after each job under normal shutdown. A crash or forced exit can leave files there. ComfyUI may keep local history or previews. Clips remain until you remove them.
- All application endpoints bind to loopback. Do not expose them to a network. No remote rendering or automatic publishing. Quit before moving or removing the installation. Back up Clips first.

## Save a diagnostic report

After a render finishes, fails or is cancelled, click **Save diagnostic report** at the bottom of the studio. This downloads the latest JSON file. Earlier reports are in the **Diagnostics** folder beside the launcher. Open a file in a text editor to review it before sharing. Share the report instead of engine.log. The application never uploads it. Delete reports from Diagnostics and Downloads when you no longer need them.

The recorder starts with a video job and stops when it ends. Preview.bat and interface-only mode do not run it. A crash or forced exit can prevent the final report from being written.

- **summary** shows sampled peaks, including system RAM and GPU memory per device, and minimum free space on the application drive.
- **samples** records system-wide usage about once a second. Other applications can affect these values. It includes CPU, RAM, swap, disk space and NVIDIA GPU model, driver, VRAM, utilization, temperature and power where available. Windows paging rates include memory-mapped files. On Linux the swap counters are cumulative bytes and the summary gives changes during the job. Unsupported values may be missing or null.
- **node_seconds** groups wall time by ComfyUI node type. Model loading measures loader nodes. Lazy loading and offloading can also add time inside sampling or decoding. **sampling_intervals** measures the time between reported steps, including setup before the first step. Missing engine events can leave timing details incomplete.
- **settings** includes the resolution, frame count, seed and sampling settings. **outcome** and **error_category** describe how the job ended. The report excludes images, prompts, account names, paths, raw errors and logs.

## Reporting a problem

[Open an issue](https://github.com/UnstableLlama/living-portraits/issues) with the OS version, whether you used Preview or Start, browser, selected preset, expected result and exact error. For rendering problems add the GPU model, dedicated VRAM, system RAM and driver version. Remove personal paths, prompts, portraits and usernames. Public issues are visible to everyone.

## Removing the app

Quit first. Move any MP4s you want to keep out of Clips. The application, model downloads and its runtime are in the extracted folder. Removing that folder also removes any clips still in it. Files saved to your browser’s Downloads folder are separate.

## Development

Run `python3 app.py --interface-only` to try framing without weights. Video generation is disabled in this mode. Run `python3 -m unittest discover -s tests -v` for the standard-library tests. The renderer is mocked. The tests do not measure model performance.

The launcher uses [ComfyUI v0.49.0](https://github.com/Comfy-Org/ComfyUI/releases/tag/v0.49.0), [7-Zip](https://www.7-zip.org/), and [Comfy-Org's Wan 2.2 files](https://huggingface.co/Comfy-Org/Wan-2.2). See [Wan 2.2 TI2V 5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) for model terms. Weights and third-party runtimes are downloaded separately. The model revision, download URLs, byte counts and SHA-256 values are in models.json.
