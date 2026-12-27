#!/bin/bash
# Har sessiyada bir marta: ovoz modeli va kutubxonalar (~340 MB, bepul)
set -e
D="${FACELESS_HOME:-$HOME/.faceless-shorts}/kokoro"; mkdir -p "$D"
python3 -c "import kokoro_onnx,scipy,playwright" 2>/dev/null || python3 -m pip install -q --break-system-packages kokoro-onnx scipy playwright
U=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do [ -s "$D/$f" ] || { curl -fsSL -o "$D/$f.part" "$U/$f"; mv "$D/$f.part" "$D/$f"; }; done
fc-list | grep -qi "Poppins" || echo "OGOHLANTIRISH: Poppins shrifti yo'q"
echo TAYYOR
