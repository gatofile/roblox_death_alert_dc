"""Visual selection detection; independent of Windows and Discord."""
import numpy as np


def selection_box(image):
    """Return client-relative (left, top, right, bottom) or None."""
    width, height = image.size
    # Hotbar is bottom-centred. Search the entire width (all slots), not
    # individual fixed coordinates; square size is inferred from its border.
    top = max(0, height - max(110, round(height * .20)))
    pixels = np.asarray(image.crop((0, top, width, height)).convert("RGB"), dtype=np.int16)
    r, g, b = pixels.transpose(2, 0, 1)
    blue = (r >= 30) & (r <= 160) & (g >= 80) & (g <= 210) & (b >= 155) & (b - g >= 30) & (g - r >= 13)
    # Find continuous horizontal blue runs. A selected item has two matching
    # horizontal edges and two matching vertical edges, unlike most icons.
    min_side, max_side = 14, min(220, max(24, height // 3))
    edges = np.diff(np.pad(blue, ((0, 0), (1, 1))), axis=1)
    rows = []
    for y, row in enumerate(edges):
        points = np.flatnonzero(row)
        rows.append([(int(a), int(z)) for a, z in zip(points[::2], points[1::2])
                     if min_side <= z-a <= max_side])
    for y, runs in enumerate(rows):
        for x, end in runs:
            side = end - x
            # A selected square must have a nearly square extent.
            tolerance = max(3, round(side * .10))
            for yy in range(y + side - tolerance, min(len(rows), y + side + tolerance + 1)):
                if yy <= y:
                    continue
                for xx, zz in rows[yy]:
                    if abs(xx-x) > tolerance or abs(zz-end) > tolerance:
                        continue
                    lo, hi = max(0, x-2), min(width, end+2)
                    band = max(2, round(side * .13))
                    left = blue[y:yy+1, lo:min(hi, x+band)].any(axis=1).mean()
                    right = blue[y:yy+1, max(lo, end-band):hi].any(axis=1).mean()
                    interior = blue[y+band:yy-band+1, x+band:end-band]
                    if (min(left, right) >= .78 and interior.size and interior.mean() < .60
                            and abs((x+end)/2-width/2) <= side*6.5):
                        return x, top+y, end, top+yy+1
    return None


class Monitor:
    """Arm on selection, alert once per disappearance, rearm on selection."""
    def __init__(self, delay=3.0):
        self.delay = delay
        self.armed = False
        self.selected_count = 0
        self.missing_since = None
        self.latched = False

    def observe(self, selected, now):
        if selected is None:  # no valid capture, never treat as absence
            self.selected_count = 0
            self.missing_since = None
            return False
        if selected:
            self.selected_count += 1
            self.missing_since = None
            if self.selected_count >= 2:
                self.armed = True
                self.latched = False
            return False
        self.selected_count = 0
        if not self.armed or self.latched:
            return False
        if self.missing_since is None:
            self.missing_since = now
        return now - self.missing_since >= self.delay

    def delivered(self):
        self.latched = True
        self.missing_since = None
