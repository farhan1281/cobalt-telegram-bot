import os
import subprocess
from pathlib import Path
from typing import Optional


class MediaTools:
    def __init__(self, temp_dir: str = "/tmp/bot_work") -> None:
        self.temp_dir = temp_dir
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)

    def _run(self, args: list[str]) -> str:
        proc = subprocess.run(
            ["ffmpeg", "-y", *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg error: {proc.stderr[-500:]}")
        return args[-1]

    def _out(self, name: str) -> str:
        return os.path.join(self.temp_dir, name)

    def trim_video(self, input_path: str, start: str, end: str, job_id: str) -> str:
        out_path = self._out(f"{job_id}_trimmed.mp4")
        return self._run(["-ss", start, "-to", end, "-i", input_path, "-c", "copy", out_path])

    def compress_video(self, input_path: str, crf: int = 28, job_id: str = "job") -> str:
        out_path = self._out(f"{job_id}_compressed.mp4")
        return self._run([
            "-i", input_path,
            "-vcodec", "libx264",
            "-crf", str(crf),
            "-preset", "fast",
            "-acodec", "aac",
            "-b:a", "128k",
            out_path,
        ])

    def mute_video(self, input_path: str, job_id: str) -> str:
        out_path = self._out(f"{job_id}_muted.mp4")
        return self._run(["-i", input_path, "-an", "-c:v", "copy", out_path])

    def change_speed(self, input_path: str, speed: float, job_id: str) -> str:
        speed = max(0.5, min(2.0, speed))
        video_pts = 1.0 / speed
        out_path = self._out(f"{job_id}_speed.mp4")
        return self._run([
            "-i", input_path,
            "-filter_complex", f"[0:v]setpts={video_pts}*PTS[v];[0:a]atempo={speed}[a]",
            "-map", "[v]", "-map", "[a]",
            out_path,
        ])

    def to_gif(self, input_path: str, fps: int = 12, width: int = 480, job_id: str = "job") -> str:
        out_path = self._out(f"{job_id}.gif")
        vf = f"fps={fps},scale={width}:-1:flags=lanczos"
        return self._run(["-i", input_path, "-vf", vf, out_path])

    def safe_reformat(
        self,
        input_path: str,
        job_id: str,
        mirror: bool = True,
        border_px: int = 12,
        pitch_semitones: float = 0.5,
    ) -> str:
        """ফরম্যাট/ট্রান্সফর্মেশন টুল (আইনি কপিরাইট ছাড়পত্র নয়)।"""
        out_path = self._out(f"{job_id}_safe.mp4")
        vf_parts = []
        if mirror:
            vf_parts.append("hflip")
        if border_px > 0:
            vf_parts.append(f"pad=iw+{border_px*2}:ih+{border_px*2}:{border_px}:{border_px}:black")
        vf = ",".join(vf_parts) if vf_parts else "null"

        pitch_factor = 2 ** (pitch_semitones / 12.0)
        af = f"asetrate=44100*{pitch_factor},aresample=44100"

        return self._run([
            "-i", input_path,
            "-vf", vf,
            "-af", af,
            "-map_metadata", "-1",
            "-vcodec", "libx264",
            "-crf", "25",
            "-preset", "fast",
            "-acodec", "aac",
            "-b:a", "128k",
            out_path,
        ])

    @staticmethod
    def cleanup(path: Optional[str]) -> None:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass
