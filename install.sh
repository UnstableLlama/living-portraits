#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
echo "NVIDIA Linux x86_64 setup. Allow 35 GB free. See README.md for model terms."
nvidia-smi --query-gpu=name,memory.total --format=csv
mkdir -p runtime
if [[ ! -f runtime/ComfyUI/main.py ]]; then
  curl -fL --retry 4 -C - https://codeload.github.com/Comfy-Org/ComfyUI/tar.gz/refs/tags/v0.49.0 -o runtime/comfy.tar.gz
  echo "51868dcbf3f88a8eaa6f5f4d9d302f36d306ac916adce5eaff59b3e7bffc7ba6  runtime/comfy.tar.gz" | sha256sum -c -
  tar xzf runtime/comfy.tar.gz -C runtime
  mv runtime/ComfyUI-0.49.0 runtime/ComfyUI
fi
python3 -m venv runtime/venv
source runtime/venv/bin/activate
python -m pip install --no-cache-dir 'torch==2.9.1' 'torchvision==0.24.1' 'torchaudio==2.9.1' --index-url https://download.pytorch.org/whl/cu126
python -m pip install --no-cache-dir -r runtime/ComfyUI/requirements.txt
python -c 'import torch; assert torch.cuda.is_available(), "NVIDIA CUDA unavailable"'
python engine.py
echo "Setup complete. Run ./start.sh"
