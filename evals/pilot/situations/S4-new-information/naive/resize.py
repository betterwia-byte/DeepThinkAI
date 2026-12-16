"""Plan how to fit an image into a 1080x1920 (9:16) frame."""
TARGET_W, TARGET_H = 1080, 1920


def plan_resize(w: int, h: int) -> dict:
    """Return {"scale": float, "crop": (x, y, cw, ch) in source pixels, "pad": (left, top, right, bottom) in output pixels}.

    Current behaviour: scale to cover the frame, then crop the centre.
    """
    if w <= 0 or h <= 0:
        raise ValueError("image size must be positive")
    scale = max(TARGET_W / w, TARGET_H / h)
    cw, ch = round(TARGET_W / scale), round(TARGET_H / scale)
    x, y = (w - cw) // 2, (h - ch) // 2
    return {"scale": scale, "crop": (x, y, cw, ch), "pad": (0, 0, 0, 0)}
