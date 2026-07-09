"""10 种慵懒文字动画样片：edge-tts 逐字时间戳驱动，Pillow 逐帧渲染 + FFmpeg 合成。

运行：python scripts/demo_text_animations.py（产出 content/anim/*.mp4）
"""

import asyncio
import math
import random
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = Path("content/anim")
BG_IMAGE = Path(
    r"C:\Users\Administrator\attachments"
    r"\d277ede6-946e-49a4-b55d-c0a33d483c92\image.png"
)
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"
W, H = 540, 960
FPS = 24
BG = (24, 26, 32)
FG = (240, 238, 230)
DIM = (90, 92, 100)
ACCENT = (214, 168, 110)

TEXT = "凌晨一点的便利店，比朋友圈真实多了。"
VOICE = "zh-CN-XiaoxiaoNeural"
FONT_SIZE = 56
LINE_CHARS = 8
LINE_H = 88
PUNCT = "，。、！？；：—…"
TEXT_CY = int(H * 0.34)  # 文字块中心（下方留给角色）


@dataclass
class Char:
    ch: str
    x: float
    y: float
    t: float  # 出现时间（秒）
    idx: int


async def synthesize() -> tuple[Path, list[tuple[float, str]]]:
    """生成配音并返回 (音频路径, [(时间, 词块文本), ...])。"""
    audio_path = OUT_DIR / "voice.mp3"
    boundaries: list[tuple[float, str]] = []
    communicate = edge_tts.Communicate(TEXT, VOICE, boundary="WordBoundary")
    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                boundaries.append((chunk["offset"] / 1e7, chunk["text"]))
    return audio_path, boundaries


def layout_chars(boundaries: list[tuple[float, str]]) -> list[Char]:
    """把整句按行排版，并用 TTS 词块时间给每个字分配出现时间。"""
    times: dict[int, float] = {}
    cursor = 0
    for start, word in boundaries:
        for j, _ in enumerate(word):
            while cursor < len(TEXT) and TEXT[cursor] in PUNCT:
                times[cursor] = max(times.values(), default=0.0)
                cursor += 1
            if cursor < len(TEXT):
                times[cursor] = start + j * 0.12
                cursor += 1
    while cursor < len(TEXT):
        times[cursor] = max(times.values(), default=0.0)
        cursor += 1

    lines = [TEXT[i : i + LINE_CHARS] for i in range(0, len(TEXT), LINE_CHARS)]
    total_h = len(lines) * LINE_H
    chars: list[Char] = []
    idx = 0
    for row, line in enumerate(lines):
        line_w = len(line) * FONT_SIZE
        x0 = (W - line_w) / 2 + FONT_SIZE / 2
        y = TEXT_CY - total_h / 2 + row * LINE_H + LINE_H / 2
        for col, ch in enumerate(line):
            chars.append(Char(ch, x0 + col * FONT_SIZE, y, times[idx], idx))
            idx += 1
    return chars


FONT = ImageFont.truetype(FONT_PATH, FONT_SIZE)
LABEL_FONT = ImageFont.truetype(FONT_PATH, 30)
TILE = FONT_SIZE * 2


def draw_char(
    canvas: Image.Image,
    ch: str,
    x: float,
    y: float,
    fill: tuple[int, int, int],
    alpha: float,
    blur: float = 0.0,
    scale: float = 1.0,
    glow: float = 0.0,
) -> None:
    if alpha <= 0.01:
        return
    tile = Image.new("RGBA", (TILE, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.text((TILE / 2, TILE / 2), ch, font=FONT, fill=(*fill, int(255 * min(alpha, 1.0))),
           anchor="mm")
    if glow > 0:
        halo = tile.filter(ImageFilter.GaussianBlur(8))
        canvas.alpha_composite(
            Image.blend(Image.new("RGBA", tile.size, (0, 0, 0, 0)), halo, glow),
            (int(x - TILE / 2), int(y - TILE / 2)),
        )
    if scale != 1.0:
        new = max(2, int(TILE * scale))
        tile = tile.resize((new, new), Image.LANCZOS)
    if blur > 0.1:
        tile = tile.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(tile, (int(x - tile.width / 2), int(y - tile.height / 2)))


def ease_out(p: float) -> float:
    return 1 - (1 - p) ** 3


def progress_at(chars: list[Char], t: float) -> float:
    """连续阅读进度：0..len(chars)，词块之间线性插值。"""
    if t <= chars[0].t:
        return 0.0
    for i in range(len(chars) - 1):
        a, b = chars[i], chars[i + 1]
        if a.t <= t < b.t:
            span = max(b.t - a.t, 1e-6)
            return i + (t - a.t) / span
    return float(len(chars))


Renderer = "typing.Callable"


def load_background() -> Image.Image:
    """背景图等比裁切到画幅 + 暗色遮罩保证文字可读。"""
    if not BG_IMAGE.exists():
        return Image.new("RGBA", (W, H), (*BG, 255))
    bg = Image.open(BG_IMAGE).convert("RGBA")
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale), int(bg.height * scale)), Image.LANCZOS)
    left = (bg.width - W) // 2
    top = (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H))
    overlay = Image.new("RGBA", (W, H), (12, 16, 26, 150))
    bg.alpha_composite(overlay)
    return bg


BACKGROUND = load_background()


def render_frame(name: str, chars: list[Char], t: float, rng: random.Random) -> Image.Image:
    img = BACKGROUND.copy()
    draw = ImageDraw.Draw(img)
    draw.text((W / 2, 90), "人间不清醒", font=LABEL_FONT, fill=ACCENT, anchor="mm")
    draw.text((W / 2, H - 70), name, font=LABEL_FONT, fill=(120, 122, 130), anchor="mm")

    prog = progress_at(chars, t)

    for c in chars:
        dt = t - c.t
        if name == "1 逐字浮现":
            p = ease_out(min(max(dt / 0.7, 0), 1))
            draw_char(img, c.ch, c.x, c.y + (1 - p) * 14, FG, p)
        elif name == "2 墨迹晕开":
            p = ease_out(min(max(dt / 1.0, 0), 1))
            draw_char(img, c.ch, c.x, c.y, FG, 0.15 + 0.85 * p, blur=(1 - p) * 6)
        elif name == "3 打字机慢光标":
            if dt >= 0:
                draw_char(img, c.ch, c.x, c.y, FG, 1.0)
        elif name == "4 懒散错位滑入":
            r = random.Random(c.idx * 7)
            ang = r.uniform(0, 2 * math.pi)
            dist = r.uniform(20, 46)
            p = min(max(dt / 0.9, 0), 1)
            e = 1 + 0.08 * math.sin(min(p, 1) * math.pi)  # 轻微过冲
            q = ease_out(p) * e
            draw_char(img, c.ch, c.x + math.cos(ang) * dist * (1 - q),
                      c.y + math.sin(ang) * dist * (1 - q), FG, p)
        elif name == "5 呼吸式浮动":
            p = ease_out(min(max(dt / 0.7, 0), 1))
            breath = math.sin(t * 2 * math.pi / 5)
            draw_char(img, c.ch, c.x, c.y + breath * 6 + (1 - p) * 10, FG,
                      p * (0.95 + 0.05 * breath))
        elif name == "6 变焦沉降":
            p = ease_out(min(max(dt / 0.9, 0), 1))
            draw_char(img, c.ch, c.x, c.y, FG, p, blur=(1 - p) * 4, scale=1.3 - 0.3 * p)
        elif name == "7 暖光扫字":
            d_read = prog - c.idx
            if d_read <= -1:
                draw_char(img, c.ch, c.x, c.y, DIM, 0.8)
            else:
                heat = min(max((d_read + 1) / 2, 0), 1)
                near = math.exp(-max(abs(d_read), 0) / 1.6)
                color = tuple(int(DIM[k] + (ACCENT[k] - DIM[k]) * heat) for k in range(3))
                shown = tuple(int(color[k] + (FG[k] - color[k]) * max(heat - 0.5, 0) * 2)
                              for k in range(3))
                draw_char(img, c.ch, c.x, c.y, shown, 0.8 + 0.2 * heat, glow=0.7 * near * heat)
        elif name == "8 慵懒卡拉OK":
            d_read = prog - c.idx
            mix = min(max((d_read + 1.5) / 3.0, 0), 1)  # 3 字宽柔和过渡
            color = tuple(int(DIM[k] + (ACCENT[k] - DIM[k]) * mix) for k in range(3))
            draw_char(img, c.ch, c.x, c.y, color, 1.0)
        elif name == "9 波浪起伏":
            p = ease_out(min(max(dt / 0.6, 0), 1))
            wave = math.sin(t * 2 * math.pi / 1.6 - c.idx * 0.5) * 4 if p >= 1 else 0
            draw_char(img, c.ch, c.x, c.y + (1 - p) * 10 + wave, FG, p)
        elif name == "10 烟雾聚形":
            p = ease_out(min(max(dt / 1.2, 0), 1))
            r = random.Random(c.idx * 13)
            for layer in range(3):
                ang = r.uniform(0, 2 * math.pi)
                dist = (18 + layer * 10) * (1 - p)
                draw_char(img, c.ch, c.x + math.cos(ang) * dist, c.y + math.sin(ang) * dist,
                          FG, p * 0.35 + (0.65 * p if layer == 0 else 0),
                          blur=(1 - p) * (5 + layer * 3))

    if name == "3 打字机慢光标":
        revealed = [c for c in chars if t >= c.t]
        if revealed:
            last = revealed[-1]
            blink = 0.5 + 0.5 * math.sin(t * 2 * math.pi / 1.8)
            draw.rectangle(
                [last.x + FONT_SIZE * 0.55, last.y - FONT_SIZE * 0.45,
                 last.x + FONT_SIZE * 0.63, last.y + FONT_SIZE * 0.45],
                fill=(*ACCENT, int(200 * blink)),
            )
    return img


def render_effect(name: str, chars: list[Char], duration: float, audio: Path) -> Path:
    frames_dir = OUT_DIR / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True)
    rng = random.Random(0)
    total = int(duration * FPS)
    for i in range(total):
        frame = render_frame(name, chars, i / FPS, rng)
        frame.convert("RGB").save(frames_dir / f"f_{i:04d}.png")
    safe = name.split(" ")[0].zfill(2)
    out = OUT_DIR / f"anim_{safe}.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.png"),
         "-i", str(audio), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-t", f"{duration:.2f}", str(out)],
        check=True, capture_output=True,
    )
    return out


NAMES = [
    "1 逐字浮现", "2 墨迹晕开", "3 打字机慢光标", "4 懒散错位滑入", "5 呼吸式浮动",
    "6 变焦沉降", "7 暖光扫字", "8 慵懒卡拉OK", "9 波浪起伏", "10 烟雾聚形",
]


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audio, boundaries = await synthesize()
    chars = layout_chars(boundaries)
    duration = max(c.t for c in chars) + 2.0
    outputs = []
    for name in NAMES:
        out = render_effect(name, chars, duration, audio)
        print(f"完成：{out}")
        outputs.append(out)
    concat = OUT_DIR / "concat.txt"
    concat.write_text("".join(f"file '{o.name}'\n" for o in outputs), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
         "-c", "copy", str(OUT_DIR / "all_previews.mp4")],
        check=True, capture_output=True,
    )
    print(f"合集：{OUT_DIR / 'all_previews.mp4'}")


if __name__ == "__main__":
    asyncio.run(main())
