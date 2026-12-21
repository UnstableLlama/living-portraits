# Living Portraits walkthrough

[Download the latest source ZIP](https://github.com/UnstableLlama/living-portraits/archive/refs/heads/main.zip). In Windows Explorer, right-click the ZIP and choose **Extract All**. Open the extracted folder containing this guide. Keep the files and the ui folder together.

## Try the studio without a graphics card

1. Double-click **Preview.bat**. If your PC restricts batch files, open **ui** and double-click **index.html** instead. It runs in a modern desktop browser. You should see **Preview only**.
2. Choose a JPEG, PNG or WebP smaller than 25 MB. A tall image starts in Portrait mode. The canvas shows the exact crop the model would receive.
3. Choose **Portrait** or **Landscape**. Use the **Zoom** slider (100–400%) or scroll over a detail to zoom toward it. Drag to reposition the picture. **Reset** centers the image and returns to 100%.
4. Select **Soft smile**, **Breeze** or **Slow push in**. Edit the text in Motion. This sets the instruction for a future render. The offline preview does not simulate motion or save the prompt.
5. Select **Preview** under Clip length and click **Save crop**. Open the downloaded PNG. It should be 416 × 256 in Landscape or 256 × 416 in Portrait. Try the other presets to check the crop at different sizes.
6. Close the tab when finished. There is no background process to stop.

**Generate video** stays disabled here by design. This check exercises the interface and image preparation only. It works offline after extraction. Skip Install.bat on a computer without NVIDIA hardware.

## Render on a Windows PC with NVIDIA graphics

Use 64-bit Windows 10 or 11 on an x64 PC. Open Task Manager with Ctrl + Shift + Esc, select Performance, then the NVIDIA GPU. Check the total under **Dedicated GPU memory**. The small preset is experimental on 4 GB. Shared system memory does not count toward this figure.

1. Put the extracted folder in a writable location with a short path, outside cloud sync. Allow 32 GB free. Setup downloads about 20 GB. A current NVIDIA driver and internet connection are required for setup.
2. Run **Install.bat** once. Check the GPU details and wait for **Setup complete**. The installer downloads an isolated runtime and verifies the model files. A temporary interruption can usually be resumed by running Install again.
3. Run **Start.bat** and keep the console window open. Use the tab marked **Local engine**. If needed, open the 127.0.0.1 address printed in the console. It changes each session.
4. Load a picture you have permission to use. Start with one face in good light. Use **Zoom** and drag to frame the eyes, chin and some space above the head. The crop you see is the first frame sent to the model.
5. Choose **Preview** and enter a short instruction such as “She blinks once and gives a small smile. The camera stays still.” Click **Generate video**. Rendering can take many minutes. The timer shows elapsed time. **Cancel render** asks the engine to stop.
6. Play the result. Each successful render saves a new silent MP4 in **Clips**. **Save MP4** downloads another copy. Try Standard or Quality only after a successful small render.
7. Click **Quit** to shut down the local engine. Closing just the browser tab leaves the launcher running.

## Linux

For the interface alone, open ui/index.html. For NVIDIA rendering, check the [Linux requirements](README.md#linux-nvidia-gpu), open a terminal in the extracted folder and run:

```bash
bash install.sh
bash start.sh
```

Use the same rendering steps and Quit button as Windows.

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

## Reporting a problem

[Open an issue](https://github.com/UnstableLlama/living-portraits/issues) with the OS version, whether you used Preview or Start, browser, selected preset, expected result and exact error. For rendering problems add the GPU model, dedicated VRAM, system RAM and driver version. Remove personal paths, prompts, portraits and usernames. Public issues are visible to everyone.

## Removing the app

Quit first. Move any MP4s you want to keep out of Clips. The application, model downloads and its runtime are in the extracted folder. Removing that folder also removes any clips still in it. Files saved to your browser’s Downloads folder are separate.
