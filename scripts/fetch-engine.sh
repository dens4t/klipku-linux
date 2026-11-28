#!/usr/bin/env bash
# Klipku - siapkan folder engine/ untuk dibundel ke AppImage Linux.
# Setara Linux dari scripts/fetch-engine.ps1 (Windows).
# Dijalankan di mesin build / dev Linux, BUKAN di laptop user akhir.
# Hasil: engine/venv (Python + paket), engine/backend, engine/bin, engine/models, engine/fonts
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENGINE="$ROOT/engine"
DL="$ROOT/.download"

PY_VER="3.12"
DENO_VER="2.3.1"

rm -rf "$ENGINE"
mkdir -p "$ENGINE" "$DL" "$ENGINE/bin" "$ENGINE/models" "$ENGINE/fonts"

dl() { # dl <url> <out> — skip kalau sudah ada & tidak kosong
  local url="$1" out="$2"
  if [ ! -s "$out" ]; then
    echo "download $url"
    # -C - lanjutkan unduhan yang terputus; kalau tetap gagal, hapus file
    # parsial supaya percobaan berikutnya tidak mengira sudah lengkap.
    curl -fL --retry 3 --retry-all-errors -C - -o "$out" "$url" || { rm -f "$out"; return 1; }
  fi
}

# 1. Python venv (pakai python3 sistem, 3.11+)
echo "== python venv =="
python3 --version
python3 -m venv "$ENGINE/venv"
"$ENGINE/venv/bin/python" -m pip install --upgrade pip
"$ENGINE/venv/bin/python" -m pip install -r "$ROOT/backend/requirements.txt"

# 2. ffmpeg + ffprobe — pakai yang sistem kalau ada & punya libass, kalau tidak unduh static
# Catatan: jangan `ffmpeg | grep -q` langsung — dengan `pipefail`, grep yang
# keluar lebih dulu membuat ffmpeg kena SIGPIPE dan pipeline gagal.
echo "== ffmpeg =="
ffmpeg -hide_banner -filters > "$DL/filters.txt" 2>&1 || true
if command -v ffmpeg >/dev/null 2>&1 && grep -q " ass " "$DL/filters.txt" \
   && grep -q " vstack " "$DL/filters.txt"; then
  echo "pakai ffmpeg sistem: $(command -v ffmpeg)"
  # cp -L (bukan symlink): supaya AppImage berisi biner asli, bukan
  # symlink ke /usr/bin yang bisa tidak ada di mesin lain.
  cp -L "$(command -v ffmpeg)" "$ENGINE/bin/ffmpeg"
  cp -L "$(command -v ffprobe)" "$ENGINE/bin/ffprobe"
  chmod +x "$ENGINE/bin/ffmpeg" "$ENGINE/bin/ffprobe"
else
  echo "ffmpeg sistem tidak cocok, unduh static build johnvansickle.com"
  dl "https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz" "$DL/ffmpeg-static.tar.xz"
  mkdir -p "$DL/ffmpeg-static"
  tar -xJf "$DL/ffmpeg-static.tar.xz" -C "$DL/ffmpeg-static" --strip-components=1
  cp "$DL/ffmpeg-static/ffmpeg" "$DL/ffmpeg-static/ffprobe" "$ENGINE/bin/"
  chmod +x "$ENGINE/bin/ffmpeg" "$ENGINE/bin/ffprobe"
fi
"$ENGINE/bin/ffmpeg" -hide_banner -filters 2>&1 | grep -E " ass | vstack " || { echo "ffmpeg tidak punya filter ass/vstack"; exit 1; }

# 3. deno (runtime JS yang dibutuhkan yt-dlp untuk YouTube)
echo "== deno =="
dl "https://github.com/denoland/deno/releases/download/v${DENO_VER}/deno-x86_64-unknown-linux-gnu.zip" "$DL/deno.zip"
unzip -o "$DL/deno.zip" -d "$ENGINE/bin/"
chmod +x "$ENGINE/bin/deno"

# 4. model deteksi wajah YuNet (OpenCV Zoo, Apache-2.0)
echo "== YuNet =="
YUNET="$ENGINE/models/face_detection_yunet_2023mar.onnx"
dl "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx" "$YUNET"
[ "$(stat -c%s "$YUNET")" -lt 100000 ] && { echo "model YuNet tidak valid"; exit 1; }

# 5. font caption (Google Fonts, SIL Open Font License)
echo "== fonts =="
for f in "Poppins-ExtraBold.ttf:ofl/poppins/Poppins-ExtraBold.ttf" \
         "Poppins-SemiBold.ttf:ofl/poppins/Poppins-SemiBold.ttf" \
         "Anton-Regular.ttf:ofl/anton/Anton-Regular.ttf" \
         "BebasNeue-Regular.ttf:ofl/bebasneue/BebasNeue-Regular.ttf" \
         "ArchivoBlack-Regular.ttf:ofl/archivoblack/ArchivoBlack-Regular.ttf"; do
  name="${f%%:*}"; path="${f#*:}"
  dl "https://raw.githubusercontent.com/google/fonts/main/$path" "$DL/$name"
  [ "$(stat -c%s "$DL/$name")" -lt 20000 ] && { echo "font tidak valid: $name"; exit 1; }
  cp "$DL/$name" "$ENGINE/fonts/"
done
dl "https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/OFL.txt" "$ENGINE/fonts/OFL-Poppins.txt"

# 6. kode backend
echo "== backend =="
mkdir -p "$ENGINE/backend"
cp "$ROOT/backend/"*.py "$ROOT/backend/"*.sql "$ENGINE/backend/"

# 7. uji cepat: import semua paket dengan python venv
"$ENGINE/venv/bin/python" -c "import fastapi, uvicorn, yt_dlp, cv2, keyring, numpy, faster_whisper, ctranslate2; print('imports ok', cv2.__version__, yt_dlp.version.__version__)"

SIZE_MB=$(du -sm "$ENGINE" | cut -f1)
echo "engine siap: ${SIZE_MB} MB di $ENGINE"
