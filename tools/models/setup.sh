#!/usr/bin/env bash
# Prepares an Ubuntu machine for making models: Blender as a Python module, and a software graphics card for pictures.
# Safe to run again. After it, use `.venv/bin/python tools/models/street/cone.py`.
set -e
cd "$(dirname "$0")/../.."
root=$([ "$(id -u)" = 0 ] || echo sudo)
if ! ls /usr/share/vulkan/icd.d/lvp_icd*.json >/dev/null 2>&1 || ! pkg-config --exists alsa 2>/dev/null; then
    $root apt-get update -q
    $root apt-get install -y -q mesa-vulkan-drivers libvulkan1 libxi6 libxkbcommon0 libxxf86vm1 libxfixes3 libsm6 libgl1 libegl1 libasound2-dev libudev-dev pkg-config
fi
# Blender 5.0 needs Python 3.11 exactly.
if [ ! -x .venv/bin/python ]; then
    py=$(command -v python3.11) || { echo "Python 3.11 is missing"; exit 1; }
    "$py" -m venv .venv || { "$py" -m pip install --user virtualenv && "$py" -m virtualenv .venv; }
    .venv/bin/pip install -q bpy==5.0.1 numpy
fi
.venv/bin/python -c "import bpy; print('Blender', bpy.app.version_string)"
command -v cargo >/dev/null || { echo "Rust is missing: see https://rustup.rs"; exit 1; }
cargo --version
