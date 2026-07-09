"""文字卡片视频样片：文案 -> TTS 配音 -> 文字卡片帧 -> FFmpeg 合成。

运行：python scripts/demo_video.py（产出 content/demo/sample.mp4）
"""

import asyncio
import subprocess
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFont

OUT_DIR = Path("content/demo")
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"
SIZE = (1080, 1920)  # 竖屏 9:16
BG = (24, 26, 32)
FG = (240, 238, 230)
ACCENT = (214, 168, 110)

SEGMENTS = [
    "凌晨一点的便利店，比朋友圈真实多了。",
    "买关东煮的上班族、补货的店员、算零钱的学生——每个人都在认真地过自己的日子。",
    "人间不清醒，但人间值得。",
]
VOICE = "zh-CN-XiaoxiaoNeural"


def wrap(text: str, per_line: int = 12) -> list[str]:
    return [text[i : i + per_line] for i in range(0, len(text), per_line)]


def make_card(text: str, index: int, path: Path) -> None:
    img = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(img)
    title_font = ImageFont.truetype(FONT_PATH, 52)
    body_font = ImageFont.truetype(FONT_PATH, 72)
    small_font = ImageFont.truetype(FONT_PATH, 40)
    draw.text((SIZE[0] / 2, 260), "人间不清醒", font=title_font, fill=ACCENT, anchor="mm")
    draw.line([(SIZE[0] / 2 - 60, 330), (SIZE[0] / 2 + 60, 330)], fill=ACCENT, width=3)
    lines = wrap(text)
    total_h = len(lines) * 110
    y = SIZE[1] / 2 - total_h / 2
    for line in lines:
        draw.text((SIZE[0] / 2, y), line, font=body_font, fill=FG, anchor="mm")
        y += 110
    draw.text(
        (SIZE[0] / 2, SIZE[1] - 220),
        f"— {index + 1} / {len(SEGMENTS)} —",
        font=small_font,
        fill=(120, 122, 130),
        anchor="mm",
    )
    img.save(path)


async def tts(text: str, path: Path) -> None:
    await edge_tts.Communicate(text, VOICE).save(str(path))


def audio_duration(path: Path) -> float:
    out = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    clips: list[Path] = []
    for i, seg in enumerate(SEGMENTS):
        card = OUT_DIR / f"card_{i}.png"
        audio = OUT_DIR / f"seg_{i}.mp3"
        clip = OUT_DIR / f"clip_{i}.mp4"
        make_card(seg, i, card)
        await tts(seg, audio)
        duration = audio_duration(audio) + 0.5
        subprocess.run(
            [
                "ffmpeg", "-y", "-loop", "1", "-i", str(card), "-i", str(audio),
                "-t", f"{duration:.2f}", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", str(clip),
            ],
            check=True, capture_output=True,
        )
        clips.append(clip)
    concat_file = OUT_DIR / "concat.txt"
    concat_file.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-c", "copy", str(OUT_DIR / "sample.mp4"),
        ],
        check=True, capture_output=True,
    )
    print(f"样片输出：{OUT_DIR / 'sample.mp4'}")


if __name__ == "__main__":
    asyncio.run(main())
