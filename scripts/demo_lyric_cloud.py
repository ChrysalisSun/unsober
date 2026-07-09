"""歌词式队列字幕 + 云朵视频叠加 样片。

字幕：新句从底部浮现；旧句依次上移、缩小、变透明（不叠加，类似歌词队列）。
云朵：屏幕上方叠加云朵，云内嵌随机测试视频（半透明）。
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
ASSETS = Path("assets")
BG_IMAGE = ASSETS / "background_island.png"
FONT_PATH = "C:/Windows/Fonts/msyh.ttc"
W, H = 540, 960
FPS = 24
FG = (240, 238, 230)
VOICE = "zh-CN-XiaoxiaoNeural"

SENTENCES = [
    "凌晨一点的便利店，",
    "比朋友圈真实多了。",
    "货架上的关东煮，",
    "安慰着没吃晚饭的大人。",
    "人间不清醒，但人间值得。",
]
TEXT = "".join(SENTENCES)

FONT = ImageFont.truetype(FONT_PATH, 40)
BASE_Y = 850          # 当前句所在位置
SLOT_H = 78           # 队列每级上移距离
ENTER_DUR = 0.6       # 入场动画时长
PUSH_DUR = 0.7        # 上移过渡时长
MAX_VISIBLE = 4


@dataclass
class Line:
    text: str
    start: float


async def synthesize() -> tuple[Path, list[Line]]:
    audio_path = OUT_DIR / "lyric_voice.mp3"
    boundaries: list[tuple[float, str]] = []
    communicate = edge_tts.Communicate(TEXT, VOICE, boundary="WordBoundary")
    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                boundaries.append((chunk["offset"] / 1e7, chunk["text"]))

    # 依据词块累计字符数确定每句起始时间
    lines: list[Line] = []
    sent_idx = 0
    consumed = 0
    bounds_chars = 0
    sent_lens = [len(s.rstrip("，。、！？")) for s in SENTENCES]
    plain = TEXT
    for start, word in boundaries:
        if sent_idx >= len(SENTENCES):
            break
        if len(lines) == sent_idx:
            lines.append(Line(SENTENCES[sent_idx], start))
        bounds_chars += len(word)
        # 当前句在全文中的截止（按非标点字符计）
        target = sum(sent_lens[: sent_idx + 1])
        if bounds_chars >= target:
            sent_idx += 1
    _ = consumed, plain
    return audio_path, lines


def load_background() -> Image.Image:
    bg = Image.open(BG_IMAGE).convert("RGBA")
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale), int(bg.height * scale)), Image.LANCZOS)
    left = (bg.width - W) // 2
    top = (bg.height - H) // 2
    bg = bg.crop((left, top, left + W, top + H))
    overlay = Image.new("RGBA", (W, H), (12, 16, 26, 150))
    bg.alpha_composite(overlay)
    return bg


def draw_line(canvas: Image.Image, text: str, cy: float, scale: float, alpha: float) -> None:
    if alpha <= 0.02:
        return
    pad = 20
    bbox = FONT.getbbox(text)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tile = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(tile)
    d.text((pad - bbox[0], pad - bbox[1]), text, font=FONT,
           fill=(*FG, int(255 * min(alpha, 1.0))))
    if scale != 1.0:
        tile = tile.resize((max(2, int(tile.width * scale)),
                            max(2, int(tile.height * scale))), Image.LANCZOS)
    canvas.alpha_composite(tile, (int(W / 2 - tile.width / 2), int(cy - tile.height / 2)))


def ease(p: float) -> float:
    return 1 - (1 - p) ** 3


def render(lines: list[Line], duration: float) -> Path:
    background = load_background()
    frames_dir = OUT_DIR / "frames_lyric"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True)
    total = int(duration * FPS)
    for fi in range(total):
        t = fi / FPS
        img = background.copy()
        for i, line in enumerate(lines):
            if t < line.start:
                continue
            # 被后续句子推上去的级数（含过渡）
            pushed = 0.0
            for later in lines[i + 1:]:
                if t >= later.start:
                    pushed += ease(min((t - later.start) / PUSH_DUR, 1.0))
            if pushed > MAX_VISIBLE:
                continue
            enter = ease(min((t - line.start) / ENTER_DUR, 1.0))
            y = BASE_Y + (1 - enter) * 50 - pushed * SLOT_H
            scale = 1.0 - 0.10 * pushed
            alpha = enter * max(1.0 - 0.28 * pushed, 0.0)
            draw_line(img, line.text, y, scale, alpha)
        img.convert("RGB").save(frames_dir / f"f_{fi:04d}.png")
    out = OUT_DIR / "lyric_base.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
         "-i", str(frames_dir / "f_%04d.png"), "-i", str(OUT_DIR / "lyric_voice.mp3"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
         "-t", f"{duration:.2f}", str(out)],
        check=True,
    )
    return out


def composite(base: Path) -> Path:
    """叠加角色（既定参数）和云朵视频。"""
    vids = list((OUT_DIR / "testvids").glob("*.mp4"))
    vid = random.choice(vids)
    print("云朵视频：", vid.name)
    out = OUT_DIR / "lyric_cloud_preview.mp4"
    cw, ch = 480, 386  # 云朵显示尺寸（1139x916 等比，1.5 倍）
    cx, cy = (W - cw) // 2 - 30, 40
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error",
         "-i", str(base),
         "-i", str(OUT_DIR / "avatar_green.webm"),
         "-stream_loop", "-1", "-i", str(vid),
         "-i", str(ASSETS / "cloud" / "feather_mask.png"),
         "-i", str(ASSETS / "cloud" / "cloud_big.png"),
         "-i", str(ASSETS / "cloud" / "cloud_small_1.png"),
         "-i", str(ASSETS / "cloud" / "cloud_small_2.png"),
         "-filter_complex",
         "[1:v]colorkey=0x00ff00:0.3:0.1,despill=type=green,scale=123:-1,format=rgba[c];"
         "[c]pad=iw:2*ih:0:ih:color=0x00000000[p];"
         "[p]rotate=-PI/36:ow='hypot(iw,ih)':oh=ow:c=0x00000000[r];"
         "[0:v][r]overlay=x='50-w/2':y='465-h/2'[s1];"
         # 不按云朵形状剪裁；边缘径向虚化（越靠边越透明），整体 50% 透明
         f"[2:v]crop='min(iw,ih*{cw}/{ch})':'min(ih,iw*{ch}/{cw})',scale={cw}:{ch}[v2];"
         f"[3:v]scale={cw}:{ch},format=gray[mk];"
         "[v2][mk]alphamerge,format=rgba,colorchannelmixer=aa=0.5[cl];"
         f"[s1][cl]overlay=x={cx}:y={cy}[s2];"
         # 云朵图整体不透明度 3%，仅隐约可见
         f"[4:v]scale={cw}:{ch},format=rgba,colorchannelmixer=aa=0.03[rim];"
         f"[s2][rim]overlay=x={cx}:y={cy}[s3];"
         # 角色与云朵之间的两个小云朵（气泡尾迹）
         "[5:v]scale=30:30,format=rgba,colorchannelmixer=aa=0.3[b1];"
         "[6:v]scale=50:50,format=rgba,colorchannelmixer=aa=0.15[b2];"
         "[s3][b1]overlay=x=25:y=458[s4];"
         "[s4][b2]overlay=x=30:y=405",
         "-map", "0:a", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy",
         "-shortest", str(out)],
        check=True,
    )
    return out


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    audio, lines = await synthesize()
    for ln in lines:
        print(f"{ln.start:6.2f}s  {ln.text}")
    duration = lines[-1].start + 4.0
    base = render(lines, duration)
    out = composite(base)
    print("输出：", out)


if __name__ == "__main__":
    asyncio.run(main())
