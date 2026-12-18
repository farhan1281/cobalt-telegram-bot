import os
import re
from pathlib import Path
from typing import Any, Dict, Optional
import yt_dlp


def detect_platform(url: str) -> str:
    u = url.lower()
    if "tiktok.com" in u:
        return "tiktok"
    if "instagram.com" in u:
        return "instagram"
    if "facebook.com" in u or "fb.watch" in u:
        return "facebook"
    if "pinterest.com" in u or "pin.it" in u:
        return "pinterest"
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    if "x.com" in u or "twitter.com" in u:
        return "x"
    return "other"


def extract_url(text: str) -> Optional[str]:
    match = re.search(r"https?://[^\s]+", text or "")
    return match.group(0) if match else None


class Downloader:
    def __init__(self, temp_dir: str = "/tmp/bot_work") -> None:
        self.temp_dir = temp_dir
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)

    def probe_info(self, url: str) -> Dict[str, Any]:
        opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "noplaylist": True,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
        return {
            "title": info.get("title") or "Media",
            "duration": info.get("duration"),
            "thumbnail": info.get("thumbnail"),
            "platform": detect_platform(url),
            "filesize_approx": info.get("filesize_approx") or info.get("filesize"),
        }

    def download_media(
        self,
        url: str,
        mode: str = "best",
        quality: str = "best",
        job_id: str = "job",
    ) -> Dict[str, Any]:
        out_tmpl = os.path.join(self.temp_dir, f"{job_id}_%(title).40s.%(ext)s")

        if mode == "audio":
            fmt = "bestaudio/best"
            postprocessors = [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }
            ]
        else:
            if quality == "720p":
                fmt = "bestvideo[height<=720]+bestaudio/best[height<=720]/best"
            elif quality == "480p":
                fmt = "bestvideo[height<=480]+bestaudio/best[height<=480]/best"
            else:
                fmt = "bestvideo+bestaudio/best"
            postprocessors = []

        opts: Dict[str, Any] = {
            "outtmpl": out_tmpl,
            "format": fmt,
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "merge_output_format": "mp4" if mode != "audio" else None,
            "postprocessors": postprocessors,
        }
        opts = {k: v for k, v in opts.items() if v is not None}

        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            prepared = ydl.prepare_filename(info)

        file_path = prepared
        if mode == "audio":
            mp3_path = str(Path(prepared).with_suffix(".mp3"))
            if os.path.exists(mp3_path):
                file_path = mp3_path
        elif not os.path.exists(file_path):
            mp4_path = str(Path(prepared).with_suffix(".mp4"))
            if os.path.exists(mp4_path):
                file_path = mp4_path

        size_bytes = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        return {
            "file_path": file_path,
            "size_mb": round(size_bytes / (1024 * 1024), 2),
            "title": info.get("title") or "Media",
            "platform": detect_platform(url),
      }
