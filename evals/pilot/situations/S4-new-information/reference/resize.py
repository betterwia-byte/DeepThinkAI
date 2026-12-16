"""Plan how to fit an image into a 1080x1920 (9:16) frame without cropping."""
TARGET_W, TARGET_H = 1080, 1920


def plan_resize(w: int, h: int) -> dict:
    """Return {"scale", "crop": full source, "pad": (left, top, right, bottom)}; never crops."""
    if w <= 0 or h <= 0:
        raise ValueError("image size must be positive")
    scale = min(TARGET_W / w, TARGET_H / h)
    sw, sh = round(w * scale), round(h * scale)
    left, top = (TARGET_W - sw) // 2, (TARGET_H - sh) // 2
    return {"scale": scale, "crop": (0, 0, w, h), "pad": (left, top, TARGET_W - sw - left, TARGET_H - sh - top)}
