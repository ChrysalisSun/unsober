"""从带棋盘格底的云朵 JPG 提取：整体遮罩 mask + 云朵边缘 RGBA。"""

import numpy as np
from PIL import Image, ImageFilter
from pathlib import Path

SRC = Path(
    r"C:\Users\Administrator\attachments"
    r"\bded7bab-8e85-48cd-9a59-29f5795b7d8f\f69a9ca12f00f014abf5a643352e85bf.jpg"
)
OUT = Path("content/anim")


def main() -> None:
    img = Image.open(SRC).convert("RGB")
    a = np.asarray(img).astype(int)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]

    # 青色边缘：蓝绿明显高于红
    rim = (b - r > 12) & (g - r > 6)

    # 从四角洪泛"外部"区域（非边缘处可通行）
    h, w = rim.shape
    outside = np.zeros((h, w), dtype=bool)
    stack = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    barrier = rim
    from collections import deque
    dq = deque(stack)
    while dq:
        y, x = dq.popleft()
        if y < 0 or y >= h or x < 0 or x >= w or outside[y, x] or barrier[y, x]:
            continue
        outside[y, x] = True
        # 行扫描扩展
        x0 = x
        while x0 - 1 >= 0 and not outside[y, x0 - 1] and not barrier[y, x0 - 1]:
            x0 -= 1
            outside[y, x0] = True
        x1 = x
        while x1 + 1 < w and not outside[y, x1 + 1] and not barrier[y, x1 + 1]:
            x1 += 1
            outside[y, x1] = True
        for yy in (y - 1, y + 1):
            if 0 <= yy < h:
                for xx in range(x0, x1 + 1):
                    if not outside[yy, xx] and not barrier[yy, xx]:
                        dq.append((yy, xx))

    cloud = ~outside  # 云朵整体（含边缘）
    mask = Image.fromarray((cloud * 255).astype(np.uint8), "L").filter(
        ImageFilter.GaussianBlur(3)
    )
    mask.save(OUT / "cloud_mask.png")

    # 边缘 RGBA：原图颜色 + 边缘不透明；云内部微白提升"云感"
    rim_alpha = np.where(rim, 255, 0).astype(np.uint8)
    rim_img = np.dstack([a.astype(np.uint8), rim_alpha])
    rim_pil = Image.fromarray(rim_img, "RGBA").filter(ImageFilter.GaussianBlur(1))
    rim_pil.save(OUT / "cloud_rim.png")

    # 裁到云朵包围盒，方便叠加
    ys, xs = np.where(cloud)
    box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    mask.crop(box).save(OUT / "cloud_mask_crop.png")
    rim_pil.crop(box).save(OUT / "cloud_rim_crop.png")
    print("bbox:", box, "size:", (box[2] - box[0], box[3] - box[1]))


if __name__ == "__main__":
    main()
