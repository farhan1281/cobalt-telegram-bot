import os
from pathlib import Path
from typing import List, Optional
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter


class ImageTools:
    def __init__(self, temp_dir: str = "/tmp/bot_work") -> None:
        self.temp_dir = temp_dir
        Path(self.temp_dir).mkdir(parents=True, exist_ok=True)

    def _out(self, name: str) -> str:
        return os.path.join(self.temp_dir, name)

    def resize_image(self, input_path: str, width: int, height: int, job_id: str) -> str:
        out_path = self._out(f"{job_id}_resized.jpg")
        with Image.open(input_path) as img:
            img = img.convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
            img.save(out_path, "JPEG", quality=90, optimize=True)
        return out_path

    def compress_image(self, input_path: str, quality: int = 65, job_id: str = "job") -> str:
        out_path = self._out(f"{job_id}_comp.jpg")
        with Image.open(input_path) as img:
            img = img.convert("RGB")
            img.save(out_path, "JPEG", quality=max(15, min(95, quality)), optimize=True)
        return out_path

    def strip_exif(self, input_path: str, job_id: str) -> str:
        out_path = self._out(f"{job_id}_clean.png")
        with Image.open(input_path) as img:
            data = list(img.getdata())
            clean = Image.new(img.mode, img.size)
            clean.putdata(data)
            clean.save(out_path)
        return out_path

    def add_watermark(
        self,
        input_path: str,
        text: str,
        job_id: str,
        opacity: int = 120,
    ) -> str:
        out_path = self._out(f"{job_id}_wm.png")
        with Image.open(input_path) as base:
            rgba = base.convert("RGBA")
            overlay = Image.new("RGBA", rgba.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)
            margin = 20
            draw.text((margin, rgba.height - 40), text, fill=(255, 255, 255, opacity))
            merged = Image.alpha_composite(rgba, overlay)
            merged.convert("RGB").save(out_path, "JPEG", quality=92)
        return out_path

    def safe_image_edit(self, input_path: str, job_id: str) -> str:
        """ফরম্যাট/লেআউট বদলানোর টুল (আইনি কপিরাইট ছাড়পত্র নয়)।"""
        out_path = self._out(f"{job_id}_safe.jpg")
        with Image.open(input_path) as img:
            rgb = img.convert("RGB")
            rgb = rgb.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            rgb = ImageEnhance.Color(rgb).enhance(1.08)
            rgb = rgb.filter(ImageFilter.SMOOTH)
            rgb.save(out_path, "JPEG", quality=88, optimize=True)
        return out_path

    def images_to_pdf(self, image_paths: List[str], job_id: str) -> str:
        out_path = self._out(f"{job_id}_merged.pdf")
        imgs = [Image.open(p).convert("RGB") for p in image_paths]
        if not imgs:
            raise ValueError("No images provided for PDF.")
        first, rest = imgs[0], imgs[1:]
        first.save(out_path, "PDF", save_all=True, append_images=rest)
        for im in imgs:
            im.close()
        return out_path

    @staticmethod
    def cleanup(path: Optional[str]) -> None:
        if path and os.path.exists(path):
            try:
                os.remove(path)
            except OSError:
                pass
