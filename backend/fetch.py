"""Tahap fetch: unduh dari URL dengan yt-dlp (paket Python) atau pakai file lokal."""
import re
from pathlib import Path

from config import BIN
from proc import Cancelled

RES_HEIGHT = {"720p": 720, "1080p": 1080, "2k": 1440, "4k": 2160}


def safe_name(text: str, limit=60) -> str:
    text = re.sub(r'[<>:"/\\|?*\x00-\x1f\']', "", text or "video").strip(" .")
    return (text[:limit] or "video").strip()


def download(url: str, work: Path, resolution: str, job, emit) -> dict:
    import os

    import yt_dlp
    from config import DENO

    max_h = RES_HEIGHT.get(resolution, 1080)

    def hook(d):
        if job.cancelled.is_set():
            raise Cancelled()
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            if total:
                got = d.get("downloaded_bytes", 0)
                emit("progress", stage="fetch", pct=round(got * 100 / total, 1),
                     detail=f"Mengunduh video · {got / 1e6:.0f} dari {total / 1e6:.0f} MB")

    # Cookies YouTube (opsional, paling ampuh lawan bot-check):
    # file cookies.txt di work dir, atau path di env YOUTUBE_COOKIES_FILE.
    cookiefile = None
    for cand in (os.environ.get("YOUTUBE_COOKIES_FILE"),
                 work / "cookies.txt",
                 work.parent.parent / "cookies.txt"):
        if cand and Path(cand).exists():
            cookiefile = str(cand)
            break

    # Runtime JS (deno) WAJIB eksplisit: yt-dlp memakainya untuk
    # men-generate PO Token (WebPO) — tanpa ini klien web modern
    # tidak bisa melewati pemeriksaan bot YouTube.
    js_runtimes = {}
    if DENO.exists():
        js_runtimes = {"deno": {"path": str(DENO)}}

    # Impersonasi TLS browser (curl-cffi): YouTube memakai TLS
    # fingerprinting untuk bot-check. Tanpa ini, request dari server
    # (mis. GitHub Actions) mudah dikenali sebagai bot. Kalau
    # curl-cffi tidak terpasang, lewati saja (tanpa impersonasi).
    impersonate = None
    try:
        import curl_cffi  # noqa: F401
        from yt_dlp.networking.impersonate import ImpersonateTarget
        impersonate = ImpersonateTarget(client="chrome")
    except ImportError:
        pass

    # YouTube memblokir IP datacenter GitHub Actions ("Sign in to confirm
    # you're not a bot"). Sesuai README yt-dlp terbaru, klien default
    # sekarang tv_samsung,visionos,web — coba itu dulu (dengan PO Token),
    # lalu klien-klien baru lain (web_safari, mweb, android_vr), baru
    # klien lama (android, ios, tv, web). Tiap klien punya format yang
    # cocok dengannya (ios hanya menyediakan format gabungan).
    fmt_separate = f"bv*[height<={max_h}]+ba/b[height<={max_h}]/bv*+ba/b"
    clients = [
        ("default", fmt_separate),
        ("tv_samsung", fmt_separate),
        ("visionos", fmt_separate),
        ("web_safari", fmt_separate),
        ("mweb", fmt_separate),
        ("android_vr", fmt_separate),
        ("android", fmt_separate),
        ("ios", "b/best"),
        ("tv", fmt_separate),
        ("web", fmt_separate),
    ]
    info = None
    path = None
    last_err = None
    for client, fmt in clients:
        args = {"player_client": [client]}
        if client in ("default", "web_safari", "mweb", "web"):
            args["fetch_pot"] = ["always"]
        opts = {
            "format": fmt,
            "merge_output_format": "mp4",
            "outtmpl": str(work / "source.%(ext)s"),
            "ffmpeg_location": str(BIN),
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "progress_hooks": [hook],
            "socket_timeout": 30,
            "retries": 3,
            "overwrites": True,
            # Linux: proxy egress di VM ini memakai CA sendiri (SSL gagal
            # tanpa ini).
            "nocheckcertificate": True,
            "extractor_args": {"youtube": args},
            "js_runtimes": js_runtimes,
        }
        if impersonate:
            opts["impersonate"] = impersonate
        if cookiefile:
            opts["cookiefile"] = cookiefile
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=True)
                path = Path(ydl.prepare_filename(info)).with_suffix(".mp4")
            break
        except Cancelled:
            raise
        except Exception as e:  # noqa: BLE001
            if job.cancelled.is_set():  # yt-dlp membungkus exception dari hook
                raise Cancelled() from None
            last_err = str(e).replace("\x1b[0;31mERROR:\x1b[0m ", "").strip()
            emit("progress", stage="fetch", pct=0,
                 detail=f"Klien {client} ditolak YouTube, coba klien berikutnya…")
    if info is None:
        raise RuntimeError(f"Download gagal: {(last_err or 'semua klien ditolak')[-400:]}") from None
    if not path.exists():
        cands = sorted(work.glob("source.*"), key=lambda p: p.stat().st_size, reverse=True)
        if not cands:
            raise RuntimeError("Download selesai tapi file video tidak ditemukan")
        path = cands[0]
    heatmap = []
    for h in (info.get("heatmap") or []):
        try:
            s_, e_, v_ = float(h["start_time"]), float(h["end_time"]), float(h["value"])
            if e_ > s_:
                heatmap.append({"s": round(s_, 2), "e": round(e_, 2), "v": round(max(0.0, min(1.0, v_)), 3)})
        except (KeyError, TypeError, ValueError):
            continue
    return {"path": path, "title": info.get("title") or "video", "heatmap": heatmap}
