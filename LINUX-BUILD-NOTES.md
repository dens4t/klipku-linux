# Catatan build Linux (diuji 28 Nov 2026, di VM Linux ini)

## Yang sudah terverifikasi

- Clone: `creative273/klipku` v1.4.0, commit `9e0c773`.
- `scripts/fetch-engine.sh` selesai, exit 0, ~68 detik (pip dari cache).
  - `engine/` 713 MB, `engine/venv` Python 3.12.3.
  - Imports OK: `cv2 4.10.0`, `yt-dlp 2026.11.23`.
  - ffmpeg sistem `/usr/bin/ffmpeg` 8.1.2, filter `ass` + `vstack` OK.
    Disalin ke `engine/bin/` (bukan symlink) supaya AppImage berisi biner asli.
    Catatan: biner `/usr/bin/ffmpeg` kecil dan dinamis — butuh libav sistem di
    mesin target. Untuk AppImage yang benar-benar portabel, lebih baik pakai
    static build johnvansickle.com (fallback di script, pernah gagal sekali
    karena koneksi terputus, `curl -C -` + retry sudah ditambahkan).
  - Deno 2.3.1, model YuNet `face_detection_yunet_2023mar.onnx` (228 KB),
    font Google (Poppins, Anton, BebasNeue, ArchivoBlack).
- Backend selftest: **6/6 OK** (`OVERALL: True`).
  - ffmpeg filter ass+vstack, render Gaming 9:16 + caption 2.8 detik,
    ffprobe 1080x1920, YuNet, yt-dlp + deno, penyimpanan API key.
  - Awalnya 5/6: tes keyring mentah gagal di Linux headless
    (“No recommended backend was available”). Diperbaiki dengan menguji
    `backend/keys.py` (keyring kalau ada, fallback file `keys.json` 0600),
    bukan `keyring` mentah — lihat `backend/selftest.py`.
- Perbaikan bug di `fetch-engine.sh` (percobaan pertama):
  - `ffmpeg | grep -q` dengan `set -o pipefail` selalu gagal karena grep
    keluar duluan dan ffmpeg kena SIGPIPE. Sekarang output ffmpeg ditulis
    dulu ke file, baru di-`grep`.
  - `dl()` sekarang pakai `curl -C - --retry-all-errors`, dan hapus file
    parsial kalau unduhan tetap gagal.

## Build AppImage — SELESAI

- `npm ci`: 405 packages, exit 0.
- `npm run dist:linux`: exit 0, ~133 detik.
  - `dist/Klipku-1.4.0-linux-x64.AppImage` — **321 MB**
  - SHA256: `54d5d89f10c9624920345c45d6eee1955469eb92909b70ca8d84f53fb3a3c520`
    (juga di `dist/SHA256SUMS.txt`)
  - Electron 33.2.1, `dist/linux-unpacked` juga tersedia (1.3 GB total dist).
- Tes AppImage:
  - `--appimage-extract`: engine di dalam AppImage lengkap, imports OK
    (`cv2 4.10.0`), ffmpeg 8.1.2.
  - Backend dari AppImage: `/health` OK — app 1.4.0, Python 3.12.3,
    ffmpeg 8.1.2, deno 2.3.1, yt-dlp 2026.11.23, opencv 4.10.0,
    yunet_model true; tanpa token ditolak “token salah” (benar).
  - GUI di xvfb (20 detik, dari hasil extract): Electron jalan, membuat
    `~/.config/Klipku/Klipku/klipku.db`. Error D-Bus di log itu normal
    di headless, bukan kegagalan app.
  - **Catatan penting:** AppImage langsung gagal di VM ini tanpa FUSE
    (`libfuse.so.2` tidak ada). Di mesin target, pasang `libfuse2`,
    atau jalankan `./Klipku-1.4.0-linux-x64.AppImage --appimage-extract-and-run`,
    atau extract dulu lalu jalankan `squashfs-root/klipku`.
- Git lokal: commit `9796e74` + `3852d11`, belum ada remote.
  Untuk GitHub Actions: buat repo baru / fork, lalu
  `git remote add origin <url-repo-Anata> && git push -u origin main`,
  lalu jalankan workflow `build-linux` dari tab Actions (atau push tag `v*`).

## Cara pakai (ringkas)

```bash
./scripts/fetch-engine.sh
npm ci
./run-linux.sh            # jalan dari source
npm run dist:linux        # build AppImage
```
