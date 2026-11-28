# Klipku — Port Linux

Port Linux (x86_64) dari Klipku 1.4.0 — aslinya aplikasi Windows.
Repo asli: https://github.com/creative273/klipku

## Yang diubah dari versi Windows

- `electron/main.js` — pakai `engine/venv/bin/python` (fallback `python3` sistem),
  tanpa `python.exe` / `windowsHide`. Data di `~/.config/Klipku` (Electron `userData`),
  output di `~/Videos/Klipku`. Update installer menerima `.AppImage`, bukan `.exe`.
- `scripts/fetch-engine.sh` — setara Linux dari `fetch-engine.ps1`:
  venv Python sistem + pip, ffmpeg sistem (atau static build),
  Deno Linux, model YuNet, font Google.
- `backend/keys.py` — keyring sistem kalau ada, fallback file
  `~/.config/Klipku/keys.json` mode `0600` kalau keyring tidak tersedia
  (di server/headless biasanya begitu). Tidak pernah disimpan di DB.
- `backend/app_update.py` — di Linux mencari aset `.AppImage` di GitHub Releases,
  bukan `.exe`.
- `package.json` — tambah `npm run dist:linux`
  (`electron-builder --linux AppImage --x64`) dan konfigurasi `linux`.
- `ui/index.html` — teks hint API key disesuaikan (bukan lagi “Windows Credential Manager”).
- Backend lainnya (`config.py` dll) sudah lintas-platform: `EXE` kosong di Linux,
  `NO_WINDOW = 0`, path ffmpeg/deno dari `engine/bin`.

Yang **tidak** diubah: pipeline, render, transkrip, deteksi wajah, UI.

## Kebutuhan sistem

- Ubuntu 22.04+ / Debian 12+ (atau distro sejenis), x86_64
- Python 3.11+ (`python3`, `python3-venv`, `python3-pip`)
- Node.js 20+ (`node`, `npm`)
- `ffmpeg` + `ffprobe` sistem (disarankan, sudah termasuk libass),
  atau script akan mengunduh static build
- `curl`, `unzip`, `git`
- Untuk AppImage: `libfuse2` di runtime lama, atau jalankan dengan
  `--appimage-extract-and-run` kalau FUSE tidak ada

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip nodejs npm ffmpeg curl unzip git
# Node 20+ kalau apt masih Node lama: pakai NodeSource / nvm
```

## Jalankan dari source

```bash
./scripts/fetch-engine.sh   # sekali, unduh engine (~500 MB–1 GB, tergantung pip cache)
npm ci                      # sekali, unduh Electron
./run-linux.sh              # buka aplikasi
```

Backend saja (tanpa jendela Electron, untuk tes):

```bash
export KLIPKU_ENGINE="$PWD/engine"
export KLIPKU_TOKEN="test-token"
./engine/venv/bin/python backend/server.py --port 8765
curl -H "X-Klipku-Token: test-token" http://127.0.0.1:8765/health
```

## Build AppImage

```bash
./scripts/fetch-engine.sh
npm ci
npm run dist:linux
# hasil: dist/Klipku-1.4.0-linux-x64.AppImage
./dist/Klipku-1.4.0-linux-x64.AppImage
```

## Catatan

- API key Groq / Gemini / OpenRouter tetap dibutuhkan untuk AI pemilih momen
  dan transkrip online — sama seperti versi Windows. Transkrip offline
  (Faster-Whisper) tidak butuh key, model diunduh dari Pengaturan.
- Auto-update di dalam aplikasi hanya bisa mengunduh `.AppImage` kalau rilis
  GitHub menyediakan aset itu (workflow Linux di `.github/workflows/build-linux.yml`).
  Kalau tidak ada, update manual dengan build ulang.
- Diuji di mesin Linux ini: `npm run dist:linux` + selftest backend
  (lihat `LINUX-BUILD-NOTES.md` kalau ada).
