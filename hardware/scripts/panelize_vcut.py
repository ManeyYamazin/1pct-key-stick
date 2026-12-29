#!/usr/bin/env python3
"""
1% Key Stick — 8x2 Butt-to-Butt V-Cut Panelizer (96.0 x 96.0 mm) for JLCPCB.

Layout:
  - Single board: 12.000 x 48.000 mm
      Single Gerber X: [19.40000, 31.40000] mm (center 25.40000 mm)
      Single Gerber Y: [-10.60000, 37.40000] mm (USB-A tip at Y = +37.40000 mm)
  - Panel: 8 columns x 2 rows = 16 boards, 0 mm spacing, 96.000 x 96.000 mm
      Row 0 (Y in [0, 48] mm):   180 deg rotated -> USB-A tips at Y = 0 mm (Bottom outer router-cut edge)
      Row 1 (Y in [48, 96] mm):    0 deg         -> USB-A tips at Y = 96 mm (Top outer router-cut edge)
      Center horizontal V-Cut at Y = 48 mm (butt-to-butt tail ends)
      7 vertical V-Cuts at X = 12, 24, 36, 48, 60, 72, 84 mm
"""

from __future__ import annotations

import math
import os
import re
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Geometry Constants (Gerber units: 1 mm = 100,000 units, FSLAX45Y45)
# ---------------------------------------------------------------------------
SCALE = 100_000  # 1e5 units per mm

SINGLE_X_MIN = 1_940_000   # 19.40000 mm
SINGLE_Y_MIN = -1_060_000  # -10.60000 mm
BOARD_W = 1_200_000        # 12.00000 mm
BOARD_H = 4_800_000        # 48.00000 mm

COLS = 8
ROWS = 2
PANEL_W = COLS * BOARD_W   # 96.00000 mm
PANEL_H = ROWS * BOARD_H   # 96.00000 mm

HW_DIR = Path(__file__).resolve().parent.parent
SINGLE_DIR = HW_DIR / "gerber" / "single"
PANEL_DIR = HW_DIR / "gerber" / "panel_8x2_vcut"
PREVIEW_DIR = HW_DIR / "previews"
ZIP_PATH = HW_DIR / "releases" / "1pct_Key_Stick_Panel_8x2_VCut_96x96mm.zip"

LAYER_FILES = [
    "Gerber_TopLayer.GTL",
    "Gerber_BottomLayer.GBL",
    "Gerber_TopSolderMaskLayer.GTS",
    "Gerber_BottomSolderMaskLayer.GBS",
    "Gerber_TopPasteMaskLayer.GTP",
    "Gerber_TopSilkscreenLayer.GTO",
    "Gerber_BottomSilkscreenLayer.GBO",
]

COORD_LINE_RE = re.compile(
    r"^(?P<g>G0[123])?"
    r"(?:X(?P<x>-?\d+))?"
    r"(?:Y(?P<y>-?\d+))?"
    r"(?:I(?P<i>-?\d+))?"
    r"(?:J(?P<j>-?\d+))?"
    r"(?P<d>D0[123])?\*$"
)


def instances() -> List[Tuple[int, int, int]]:
    """Return list of (row, col, rot_deg) for all 16 panel slots."""
    out = []
    # Row 0: bottom half (Y in [0, 48] mm), rotated 180 deg -> USB tips at Y = 0
    for col in range(COLS):
        out.append((0, col, 180))
    # Row 1: top half (Y in [48, 96] mm), 0 deg -> USB tips at Y = 96
    for col in range(COLS):
        out.append((1, col, 0))
    return out


def transform_xy(x: int, y: int, row: int, col: int, rot_deg: int) -> Tuple[int, int]:
    """Transform single-board Gerber integer coordinate (x, y) to panel coordinate."""
    u = x - SINGLE_X_MIN  # 0 .. BOARD_W
    v = y - SINGLE_Y_MIN  # 0 .. BOARD_H (USB tip at v = BOARD_H)
    if rot_deg == 0:
        px = col * BOARD_W + u
        py = row * BOARD_H + v
    elif rot_deg == 180:
        px = col * BOARD_W + (BOARD_W - u)
        py = row * BOARD_H + (BOARD_H - v)
    else:
        raise ValueError(f"Unsupported rotation: {rot_deg}")
    return px, py


def split_gerber(lines: List[str]) -> Tuple[List[str], List[str], bool]:
    """
    Split EasyEDA Pro RS-274X Gerber into (header_lines, body_lines, uses_polarity).
    Header includes G04 comments at top, %FS, %MO, %AM, %ADD, and G75*.
    Body includes everything up to (excluding) M02*.
    """
    header: List[str] = []
    body: List[str] = []
    in_header = True
    uses_polarity = False

    for raw in lines:
        s = raw.strip()
        if s == "M02*":
            break
        if in_header:
            if (
                s == ""
                or s.startswith("G04")
                or s.startswith("%FS")
                or s.startswith("%MO")
                or s.startswith("%AM")
                or s.startswith("%ADD")
                or s == "G75*"
            ):
                header.append(s)
                if s == "G75*":
                    in_header = False
                continue
            else:
                in_header = False
        if s in ("%LPC*%", "%LPD*%"):
            uses_polarity = True
        body.append(s)

    return header, body, uses_polarity


def panelize_gerber(src_path: Path, dst_path: Path) -> None:
    """Replicate a single-board RS-274X Gerber file into the 8x2 panel."""
    lines = src_path.read_text(encoding="utf-8").splitlines()
    header, body, uses_polarity = split_gerber(lines)

    # Check if body actually has any drawing commands (e.g. GBS is empty)
    has_draws = any(
        COORD_LINE_RE.match(l) and ("X" in l or "Y" in l)
        for l in body
        if not l.startswith("G04") and not l.startswith("%")
    )

    out: List[str] = [
        "G04 Panelized 8x2 Butt-to-Butt V-Cut (96.0 x 96.0 mm) by panelize_vcut.py*",
    ]
    out.extend(header)
    out.append("")

    if not has_draws:
        # Preserve empty layer cleanly (e.g. BottomSolderMaskLayer with all tented vias)
        for line in body:
            if line:
                out.append(line)
        out.append("M02*")
        dst_path.write_text("\n".join(out) + "\n", encoding="utf-8")
        return

    for row, col, rot_deg in instances():
        out.append(f"G04 --- Board R{row}C{col} (rot={rot_deg}deg) ---*")
        if uses_polarity:
            out.append("%LPD*%")
        cur_x = SINGLE_X_MIN
        cur_y = SINGLE_Y_MIN
        for line in body:
            if not line or line.startswith("G04"):
                continue
            m = COORD_LINE_RE.match(line)
            if m and (m.group("x") is not None or m.group("y") is not None):
                x = int(m.group("x")) if m.group("x") is not None else cur_x
                y = int(m.group("y")) if m.group("y") is not None else cur_y
                cur_x, cur_y = x, y
                px, py = transform_xy(x, y, row, col, rot_deg)
                parts = []
                if m.group("g"):
                    parts.append(m.group("g"))
                parts.append(f"X{px}Y{py}")
                if m.group("i") is not None:
                    iv = int(m.group("i"))
                    parts.append(f"I{-iv if rot_deg == 180 else iv}")
                if m.group("j") is not None:
                    jv = int(m.group("j"))
                    parts.append(f"J{-jv if rot_deg == 180 else jv}")
                if m.group("d"):
                    parts.append(m.group("d"))
                out.append("".join(parts) + "*")
            else:
                out.append(line)
        out.append("")

    if uses_polarity:
        out.append("%LPD*%")
    out.append("M02*")
    dst_path.write_text("\n".join(out) + "\n", encoding="utf-8")


def generate_board_outline_gko(dst_path: Path) -> None:
    """
    Generate JLCPCB-compliant Gerber_BoardOutlineLayer.GKO:
      - Exact 96.000 x 96.000 mm outer perimeter rectangle (router-cut)
      - 7 full-span vertical V-Cut lines at X = 12, 24, 36, 48, 60, 72, 84 mm
      - 1 full-span horizontal V-Cut line at Y = 48 mm
      - NO text outside the perimeter (prevents JLCPCB auto-dimension misreads)
    """
    lines = [
        "G04 Layer: BoardOutlineLayer*",
        "G04 Panel: 8x2 Butt-to-Butt V-Cut, 96.0 x 96.0 mm, 0 mm spacing*",
        "G04 Outer perimeter: Router cut (USB-A tips on Y=0 and Y=96 outer edges)*",
        "G04 Internal lines: 7 vertical V-Cuts (X=12..84mm) + 1 horizontal V-Cut (Y=48mm)*",
        "G04 Dimensions in millimeters, FSLAX45Y45*",
        "%FSLAX45Y45*%",
        "%MOMM*%",
        "%ADD10C,0.1524*%",
        "G75*",
        "",
        "G04 Outer Panel Outline (96.0 x 96.0 mm) Start*",
        "G54D10*",
        "G01X0Y0D02*",
        f"G01X{PANEL_W}Y0D01*",
        f"G01X{PANEL_W}Y{PANEL_H}D01*",
        f"G01X0Y{PANEL_H}D01*",
        "G01X0Y0D01*",
        "G04 Outer Panel Outline End*",
        "",
        "G04 Vertical V-Cut Lines (7x, full span Y=0..96mm) Start*",
    ]
    for col in range(1, COLS):
        vx = col * BOARD_W
        lines.append(f"G01X{vx}Y0D02*")
        lines.append(f"G01X{vx}Y{PANEL_H}D01*")
    lines.extend([
        "G04 Vertical V-Cut Lines End*",
        "",
        "G04 Horizontal V-Cut Line (1x, full span X=0..96mm at Y=48mm) Start*",
        f"G01X0Y{BOARD_H}D02*",
        f"G01X{PANEL_W}Y{BOARD_H}D01*",
        "G04 Horizontal V-Cut Line End*",
        "",
        "M02*",
    ])
    dst_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def panelize_drill(src_path: Path, dst_path: Path) -> List[Tuple[float, float]]:
    """Panelize Excellon Drill_PTH_Through.DRL into all 96 plated holes."""
    lines = src_path.read_text(encoding="utf-8").splitlines()
    header: List[str] = []
    holes_single: List[Tuple[int, int]] = []
    in_body = False
    hole_re = re.compile(r"^X(-?\d+(?:\.\d+)?)Y(-?\d+(?:\.\d+)?)$")

    for raw in lines:
        s = raw.strip()
        if s == "%":
            header.append(s)
            in_body = True
            continue
        if not in_body:
            header.append(s)
        else:
            if s in ("G05", "G90") or s.startswith("T"):
                header.append(s)
            elif s == "M30":
                break
            else:
                m = hole_re.match(s)
                if m:
                    x_u = int(round(float(m.group(1)) * SCALE))
                    y_u = int(round(float(m.group(2)) * SCALE))
                    holes_single.append((x_u, y_u))

    out = [
        ";Panelized 8x2 Butt-to-Butt V-Cut (96.0 x 96.0 mm) - 96 PTH via holes",
    ]
    out.extend(header)
    panel_holes_mm: List[Tuple[float, float]] = []
    for row, col, rot_deg in instances():
        for x_u, y_u in holes_single:
            px, py = transform_xy(x_u, y_u, row, col, rot_deg)
            px_mm = px / SCALE
            py_mm = py / SCALE
            panel_holes_mm.append((px_mm, py_mm))
            out.append(f"X{px_mm:.5f}Y{py_mm:.5f}")
    out.append("M30")
    dst_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return panel_holes_mm


def write_readme(dst_path: Path) -> None:
    text = """1% Key Stick - 8x2 V-Cut Panel (96.0 x 96.0 mm)
=================================================
- Single board size : 12.0 mm x 48.0 mm
- Panel array       : 8 columns x 2 rows = 16 boards (0 mm spacing)
- Total panel size  : 96.0 mm x 96.0 mm
- Board thickness   : 1.6 mm (2-layer, LeadFree HASL, Via Tenting)
- Orientation       : Butt-to-butt (Row 0 rotated 180 deg, Row 1 at 0 deg)
                      All 16 USB-A edge-connector tips face the TOP (Y=96mm)
                      and BOTTOM (Y=0mm) outer router-cut edges (NO V-cut on USB tips).
- V-Cut lines       : Drawn on Gerber_BoardOutlineLayer.GKO:
                      * 7 vertical V-Cuts at X = 12, 24, 36, 48, 60, 72, 84 mm (full span Y=0..96mm)
                      * 1 horizontal V-Cut at Y = 48 mm (full span X=0..96mm)
- JLCPCB Order Settings:
  * Different Design: 1
  * Delivery Format : Panel by Customer
  * Panel Size      : 96.0 x 96.0 mm
  * Layers / Thick  : 2 layers, 1.6 mm
  * Surface Finish  : LeadFree HASL
  * Via Covering    : Tented
  * Remark          : 8x2 V-Cut panel (96x96mm, 0mm spacing). 7 vertical V-cuts + 1 center horizontal V-cut on GKO. Outer perimeter router-cut.
"""
    dst_path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# Gerber Parser for Verification & High-Resolution PNG Rendering
# ---------------------------------------------------------------------------
class SimpleGerber:
    """Minimal RS-274X parser supporting EasyEDA Pro primitives (C, R, O, RoundRect, G01/G02/G03, G36/G37, LPC/LPD)."""

    def __init__(self, path: Path):
        self.path = path
        self.apertures: Dict[str, Tuple[str, Tuple[float, ...]]] = {}
        self.ops: List[Tuple] = []  # normalized drawing ops in mm
        self._parse()

    def _parse(self) -> None:
        add_re = re.compile(r"^%ADD(\d+)([A-Za-z]+),([0-9.\-X]+)\*%$")
        cur_ap = None
        cur_x = 0.0
        cur_y = 0.0
        cur_pol = "D"  # D = dark, C = clear
        in_region = False
        region_pts: List[Tuple[float, float]] = []

        for raw in self.path.read_text(encoding="utf-8").splitlines():
            s = raw.strip()
            if not s or s.startswith("G04"):
                continue
            m_add = add_re.match(s)
            if m_add:
                dcode = f"D{m_add.group(1)}"
                kind = m_add.group(2)
                params = tuple(float(v) for v in m_add.group(3).split("X"))
                self.apertures[dcode] = (kind, params)
                continue
            if s == "%LPC*%":
                cur_pol = "C"
                continue
            if s == "%LPD*%":
                cur_pol = "D"
                continue
            if s.startswith("%") or s in ("G75*", "M02*"):
                continue
            if s == "G36*":
                in_region = True
                region_pts = []
                continue
            if s == "G37*":
                if len(region_pts) >= 3:
                    self.ops.append(("poly", cur_pol, list(region_pts)))
                in_region = False
                region_pts = []
                continue
            if s.startswith("G54D") and s.endswith("*"):
                cur_ap = s[3:-1]
                continue
            if re.match(r"^D\d+\*$", s) and s not in ("D01*", "D02*", "D03*"):
                cur_ap = s[:-1]
                continue

            m = COORD_LINE_RE.match(s)
            if m and (m.group("x") is not None or m.group("y") is not None):
                nx = int(m.group("x")) / SCALE if m.group("x") is not None else cur_x
                ny = int(m.group("y")) / SCALE if m.group("y") is not None else cur_y
                d = m.group("d")
                g = m.group("g") or "G01"
                if in_region:
                    if d == "D02":
                        if len(region_pts) >= 3:
                            self.ops.append(("poly", cur_pol, list(region_pts)))
                        region_pts = [(nx, ny)]
                    elif d == "D01":
                        region_pts.append((nx, ny))
                else:
                    if d == "D03":
                        self.ops.append(("flash", cur_pol, cur_ap, nx, ny))
                    elif d == "D01":
                        if g in ("G02", "G03") and (m.group("i") is not None or m.group("j") is not None):
                            iv = int(m.group("i")) / SCALE if m.group("i") is not None else 0.0
                            jv = int(m.group("j")) / SCALE if m.group("j") is not None else 0.0
                            self.ops.append(("arc", cur_pol, cur_ap, g, cur_x, cur_y, nx, ny, iv, jv))
                        else:
                            self.ops.append(("line", cur_pol, cur_ap, cur_x, cur_y, nx, ny))
                cur_x, cur_y = nx, ny


def draw_gerber_layer(
    img: Image.Image,
    gerber: SimpleGerber,
    dark_color: Tuple[int, int, int, int],
    clear_color: Tuple[int, int, int, int],
    px_per_mm: float,
    margin_px: int,
    flip_x: bool = False,
) -> None:
    """Render a SimpleGerber onto an RGBA Pillow image (supports LPC/LPD via scratch layer)."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    w_mm = PANEL_W / SCALE
    h_mm = PANEL_H / SCALE

    def to_px(x_mm: float, y_mm: float) -> Tuple[float, float]:
        xx = (w_mm - x_mm) if flip_x else x_mm
        yy = h_mm - y_mm
        return (margin_px + xx * px_per_mm, margin_px + yy * px_per_mm)

    for op in gerber.ops:
        kind = op[0]
        pol = op[1]
        col = dark_color if pol == "D" else clear_color

        if kind == "poly":
            pts = [to_px(x, y) for x, y in op[2]]
            draw.polygon(pts, fill=col)

        elif kind == "line":
            _, _, ap_code, x0, y0, x1, y1 = op
            ap_kind, params = gerber.apertures.get(ap_code, ("C", (0.15,)))
            w_px = max(1, int(round(params[0] * px_per_mm)))
            p0 = to_px(x0, y0)
            p1 = to_px(x1, y1)
            draw.line([p0, p1], fill=col, width=w_px)
            r = w_px / 2.0
            if r >= 1.0:
                draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=col)
                draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)

        elif kind == "arc":
            _, _, ap_code, gcode, x0, y0, x1, y1, iv, jv = op
            ap_kind, params = gerber.apertures.get(ap_code, ("C", (0.15,)))
            w_px = max(1, int(round(params[0] * px_per_mm)))
            cx = x0 + iv
            cy = y0 + jv
            rad = math.hypot(x0 - cx, y0 - cy)
            a0 = math.atan2(y0 - cy, x0 - cx)
            a1 = math.atan2(y1 - cy, x1 - cx)
            if gcode == "G03":  # CCW
                da = a1 - a0
                if da <= 0:
                    da += 2 * math.pi
            else:  # G02 CW
                da = a1 - a0
                if da >= 0:
                    da -= 2 * math.pi
            steps = max(8, int(abs(da) * rad * px_per_mm / 2))
            pts = []
            for k in range(steps + 1):
                ang = a0 + da * (k / steps)
                pts.append(to_px(cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
            draw.line(pts, fill=col, width=w_px)

        elif kind == "flash":
            _, _, ap_code, x, y = op
            ap_kind, params = gerber.apertures.get(ap_code, ("C", (0.2,)))
            px, py = to_px(x, y)
            if ap_kind == "C":
                r = params[0] * 0.5 * px_per_mm
                draw.ellipse([px - r, py - r, px + r, py + r], fill=col)
            elif ap_kind == "R":
                hw = params[0] * 0.5 * px_per_mm
                hh = params[1] * 0.5 * px_per_mm
                draw.rectangle([px - hw, py - hh, px + hw, py + hh], fill=col)
            elif ap_kind == "O":
                hw = params[0] * 0.5 * px_per_mm
                hh = params[1] * 0.5 * px_per_mm
                draw.rounded_rectangle([px - hw, py - hh, px + hw, py + hh], radius=min(hw, hh), fill=col)
            elif ap_kind == "RoundRect":
                # params: d, x1, y1, x2, y2
                r = params[0] * 0.5
                hx = (max(abs(params[1]), abs(params[3])) + r) * px_per_mm
                hy = (max(abs(params[2]), abs(params[4])) + r) * px_per_mm
                draw.rounded_rectangle([px - hx, py - hy, px + hx, py + hy], radius=max(1, r * px_per_mm), fill=col)

    img.alpha_composite(layer)


def draw_panel_guides(
    img: Image.Image,
    px_per_mm: float,
    margin_px: int,
    title: str,
    flip_x: bool = False,
) -> None:
    """Draw outer router-cut outline, dashed V-Cut lines, and edge labels."""
    draw = ImageDraw.Draw(img)
    w_mm = PANEL_W / SCALE
    h_mm = PANEL_H / SCALE

    def to_px(x_mm: float, y_mm: float) -> Tuple[float, float]:
        xx = (w_mm - x_mm) if flip_x else x_mm
        yy = h_mm - y_mm
        return (margin_px + xx * px_per_mm, margin_px + yy * px_per_mm)

    # Outer router-cut border (bright cyan)
    p_tl = to_px(0, h_mm)
    p_br = to_px(w_mm, 0)
    x0, x1 = min(p_tl[0], p_br[0]), max(p_tl[0], p_br[0])
    y0, y1 = min(p_tl[1], p_br[1]), max(p_tl[1], p_br[1])
    draw.rectangle([x0, y0, x1, y1], outline=(0, 220, 255, 255), width=3)

    # Dashed V-Cut lines (bright red-orange)
    vcut_col = (255, 70, 70, 230)
    dash = 14
    gap = 10

    def dashed_line(ax: float, ay: float, bx: float, by: float) -> None:
        dist = math.hypot(bx - ax, by - ay)
        n = int(dist / (dash + gap)) + 1
        ux, uy = (bx - ax) / dist, (by - ay) / dist
        for k in range(n):
            s = k * (dash + gap)
            e = min(dist, s + dash)
            if s >= dist:
                break
            draw.line([(ax + ux * s, ay + uy * s), (ax + ux * e, ay + uy * e)], fill=vcut_col, width=2)

    for col in range(1, COLS):
        vx = col * (BOARD_W / SCALE)
        pa = to_px(vx, 0)
        pb = to_px(vx, h_mm)
        dashed_line(pa[0], pa[1], pb[0], pb[1])

    pa = to_px(0, BOARD_H / SCALE)
    pb = to_px(w_mm, BOARD_H / SCALE)
    dashed_line(pa[0], pa[1], pb[0], pb[1])

    # Labels
    draw.text((x0, 12), title, fill=(240, 240, 240, 255))
    draw.text((x0 + 10, y0 - 22), "TOP EDGE: ROUTER CUT (Row 1 USB-A Tips @ Y=96mm, 0 deg)", fill=(0, 220, 255, 255))
    draw.text((x0 + 10, y1 + 8), "BOTTOM EDGE: ROUTER CUT (Row 0 USB-A Tips @ Y=0mm, 180 deg)", fill=(0, 220, 255, 255))
    draw.text((x1 + 8, (y0 + y1) / 2 - 8), "V-CUT\nY=48mm", fill=(255, 100, 100, 255))


def verify_panel(holes_mm: List[Tuple[float, float]]) -> None:
    """Run strict mathematical & DFM checks on the generated panelized Gerbers."""
    gko = SimpleGerber(PANEL_DIR / "Gerber_BoardOutlineLayer.GKO")
    gtl = SimpleGerber(PANEL_DIR / "Gerber_TopLayer.GTL")
    gbl = SimpleGerber(PANEL_DIR / "Gerber_BottomLayer.GBL")
    gtp = SimpleGerber(PANEL_DIR / "Gerber_TopPasteMaskLayer.GTP")
    gbo = SimpleGerber(PANEL_DIR / "Gerber_BottomSilkscreenLayer.GBO")

    # 1. GKO exact bounding box
    gko_xs, gko_ys = [], []
    for op in gko.ops:
        if op[0] == "line":
            gko_xs.extend([op[3], op[5]])
            gko_ys.extend([op[4], op[6]])
    assert abs(min(gko_xs) - 0.0) < 1e-5 and abs(max(gko_xs) - 96.0) < 1e-5, f"GKO X mismatch: {min(gko_xs)}..{max(gko_xs)}"
    assert abs(min(gko_ys) - 0.0) < 1e-5 and abs(max(gko_ys) - 96.0) < 1e-5, f"GKO Y mismatch: {min(gko_ys)}..{max(gko_ys)}"
    print(f"[PASS] GKO exact bounding box: X=[{min(gko_xs):.3f}, {max(gko_xs):.3f}] mm, Y=[{min(gko_ys):.3f}, {max(gko_ys):.3f}] mm (12 lines = 4 outer + 8 V-cuts: {len(gko.ops)})")
    assert len(gko.ops) == 12, f"Expected 12 lines on GKO, got {len(gko.ops)}"

    # 2. All 96 drill holes align with GTL & GBL via pads within 0.001 mm
    assert len(holes_mm) == 96, f"Expected 96 drill holes, got {len(holes_mm)}"
    gtl_vias = [(op[3], op[4]) for op in gtl.ops if op[0] == "flash" and gtl.apertures[op[2]][0] == "C" and abs(gtl.apertures[op[2]][1][0] - 0.6096) < 0.01]
    gbl_vias = [(op[3], op[4]) for op in gbl.ops if op[0] == "flash" and gbl.apertures[op[2]][0] == "C" and abs(gbl.apertures[op[2]][1][0] - 0.6096) < 0.01]
    assert len(gtl_vias) == 96 and len(gbl_vias) == 96, f"Via flash count mismatch: GTL={len(gtl_vias)}, GBL={len(gbl_vias)}"
    max_err = 0.0
    for hx, hy in holes_mm:
        d_top = min(math.hypot(hx - vx, hy - vy) for vx, vy in gtl_vias)
        d_bot = min(math.hypot(hx - vx, hy - vy) for vx, vy in gbl_vias)
        max_err = max(max_err, d_top, d_bot)
    assert max_err < 0.001, f"Drill-to-via alignment error too large: {max_err} mm"
    print(f"[PASS] All 96 PTH drill holes align with GTL & GBL via pads (max error: {max_err*1000:.2f} um)")

    # 3. USB-A edge fingers location (D10/D11 on GTL): Row 0 near Y=4.75mm, Row 1 near Y=91.25mm
    usb_flashes = [(op[3], op[4]) for op in gtl.ops if op[0] == "flash" and op[2] in ("D10", "D11")]
    assert len(usb_flashes) == 64, f"Expected 64 USB pads (4x16), got {len(usb_flashes)}"
    row0_usb = [y for _, y in usb_flashes if y < 12.0]
    row1_usb = [y for _, y in usb_flashes if y > 84.0]
    assert len(row0_usb) == 32 and len(row1_usb) == 32, f"USB pad row split wrong: R0={len(row0_usb)}, R1={len(row1_usb)}"
    print(f"[PASS] 64 USB-A edge fingers verified: 32 at bottom outer edge (Y~{min(row0_usb):.2f}..{max(row0_usb):.2f}mm), 32 at top outer edge (Y~{min(row1_usb):.2f}..{max(row1_usb):.2f}mm)")

    # 4. Bottom copper (GBL) keepout on all 16 USB tongue undersides & V-Cut clearance
    gbl_pts = []
    for op in gbl.ops:
        if op[0] == "poly":
            gbl_pts.extend(op[2])
        elif op[0] == "flash":
            gbl_pts.append((op[3], op[4]))
        elif op[0] == "line":
            gbl_pts.extend([(op[3], op[4]), (op[5], op[6])])
    assert all(12.0 <= y <= 84.0 for _, y in gbl_pts), "Bottom copper intrudes into USB tongue underside!"
    min_gbl_vx = min(min(abs(x - col * 12.0) for col in range(COLS + 1)) for x, _ in gbl_pts)
    min_gbl_vy = min(abs(y - 48.0) for _, y in gbl_pts)
    assert min_gbl_vx >= 0.50 and min_gbl_vy >= 0.50, f"GBL V-Cut clearance too tight: vx={min_gbl_vx}, vy={min_gbl_vy}"
    print(f"[PASS] Bottom GND pour strictly clear of all 16 USB tongues (Y in [12, 84]mm) & V-Cuts (min X clr={min_gbl_vx:.2f}mm, min center-Y clr={min_gbl_vy:.2f}mm)")

    # 5. Top Paste Mask (GTP) has ZERO openings in USB tongue zones
    gtp_ys = []
    for op in gtp.ops:
        if op[0] == "poly":
            gtp_ys.extend(y for _, y in op[2])
        elif op[0] == "flash":
            gtp_ys.append(op[4])
    assert all(12.0 <= y <= 84.0 for y in gtp_ys), f"TopPaste has openings in USB zone! Y range: {min(gtp_ys)}..{max(gtp_ys)}"
    print(f"[PASS] TopPasteMask has ZERO openings on USB fingers (all paste in Y=[{min(gtp_ys):.2f}, {max(gtp_ys):.2f}]mm)")

    # 6. Bottom Silkscreen (GBO) stays safely inside body away from all V-Cuts
    gbo_pts = [pt for op in gbo.ops if op[0] == "poly" for pt in op[2]]
    min_gbo_vx = min(min(abs(x - col * 12.0) for col in range(COLS + 1)) for x, _ in gbo_pts)
    min_gbo_vy = min(abs(y - 48.0) for _, y in gbo_pts)
    assert min_gbo_vx >= 1.5 and min_gbo_vy >= 1.5, f"GBO silkscreen too close to V-Cut: vx={min_gbo_vx}, vy={min_gbo_vy}"
    print(f"[PASS] Bottom Silkscreen safely inside body (min V-Cut X clr={min_gbo_vx:.2f}mm, center-Y clr={min_gbo_vy:.2f}mm)")


def render_previews(holes_mm: List[Tuple[float, float]]) -> None:
    """Render high-res PNG previews of Top, Bottom (as viewed from bottom), and TopPaste."""
    px_per_mm = 18.0
    margin_px = 90
    w_px = int(round((PANEL_W / SCALE) * px_per_mm)) + margin_px * 2
    h_px = int(round((PANEL_H / SCALE) * px_per_mm)) + margin_px * 2

    gtl = SimpleGerber(PANEL_DIR / "Gerber_TopLayer.GTL")
    gbl = SimpleGerber(PANEL_DIR / "Gerber_BottomLayer.GBL")
    gts = SimpleGerber(PANEL_DIR / "Gerber_TopSolderMaskLayer.GTS")
    gto = SimpleGerber(PANEL_DIR / "Gerber_TopSilkscreenLayer.GTO")
    gbo = SimpleGerber(PANEL_DIR / "Gerber_BottomSilkscreenLayer.GBO")
    gtp = SimpleGerber(PANEL_DIR / "Gerber_TopPasteMaskLayer.GTP")

    # --- 1. Top Preview ---
    img_top = Image.new("RGBA", (w_px, h_px), (20, 24, 28, 255))
    d_bg = ImageDraw.Draw(img_top)
    d_bg.rectangle(
        [margin_px, margin_px, margin_px + int(96 * px_per_mm), margin_px + int(96 * px_per_mm)],
        fill=(18, 72, 42, 255),  # PCB green mask
    )
    draw_gerber_layer(img_top, gtl, (60, 165, 95, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_gerber_layer(img_top, gts, (220, 195, 110, 210), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_gerber_layer(img_top, gto, (245, 245, 245, 235), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    # Draw drill holes
    d_top = ImageDraw.Draw(img_top)
    r_hole = max(2.0, 0.1524 * px_per_mm)
    for hx, hy in holes_mm:
        px = margin_px + hx * px_per_mm
        py = margin_px + (96.0 - hy) * px_per_mm
        d_top.ellipse([px - r_hole, py - r_hole, px + r_hole, py + r_hole], fill=(15, 15, 18, 255))
    draw_panel_guides(
        img_top, px_per_mm, margin_px,
        "1% Key Stick — TOP VIEW (8x2 = 16 pcs, 96x96mm, Butt-to-Butt V-Cut)",
        flip_x=False,
    )
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    img_top.convert("RGB").save(PREVIEW_DIR / "preview_panel_top.png")

    # --- 2. Bottom Preview (viewed from Bottom -> horizontally mirrored X) ---
    img_bot = Image.new("RGBA", (w_px, h_px), (20, 24, 28, 255))
    d_bg2 = ImageDraw.Draw(img_bot)
    d_bg2.rectangle(
        [margin_px, margin_px, margin_px + int(96 * px_per_mm), margin_px + int(96 * px_per_mm)],
        fill=(18, 72, 42, 255),
    )
    draw_gerber_layer(img_bot, gbl, (42, 130, 74, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=True)
    draw_gerber_layer(img_bot, gbo, (248, 248, 248, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=True)
    draw_panel_guides(
        img_bot, px_per_mm, margin_px,
        "1% Key Stick — BOTTOM VIEW (mirrored X as seen from Bottom, 96x96mm)",
        flip_x=True,
    )
    img_bot.convert("RGB").save(PREVIEW_DIR / "preview_panel_bottom.png")

    # --- 3. Top Paste Mask Preview (for 0.2mm nozzle 3D-printed stencil) ---
    img_paste = Image.new("RGBA", (w_px, h_px), (22, 24, 30, 255))
    d_bg3 = ImageDraw.Draw(img_paste)
    d_bg3.rectangle(
        [margin_px, margin_px, margin_px + int(96 * px_per_mm), margin_px + int(96 * px_per_mm)],
        fill=(45, 50, 58, 255),
    )
    draw_gerber_layer(img_paste, gtp, (255, 200, 60, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_panel_guides(
        img_paste, px_per_mm, margin_px,
        "1% Key Stick — TOP PASTE MASK (GTP, 16x8 mounted SMD components only)",
        flip_x=False,
    )
    img_paste.convert("RGB").save(PREVIEW_DIR / "preview_panel_paste.png")
    print("[PASS] Rendered PNG previews: preview_panel_top.png, preview_panel_bottom.png, preview_panel_paste.png")


def package_zip() -> None:
    """Package clean JLCPCB-ready Gerber + Drill ZIP."""
    files_to_zip = (
        ["Gerber_BoardOutlineLayer.GKO"]
        + LAYER_FILES
        + ["Drill_PTH_Through.DRL", "README_VCUT.txt"]
    )
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in files_to_zip:
            p = PANEL_DIR / fn
            assert p.exists(), f"Missing output file: {p}"
            zf.write(p, arcname=fn)
    print(f"[PASS] Packaged JLCPCB ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size:,} bytes, {len(files_to_zip)} files)")


def main() -> None:
    PANEL_DIR.mkdir(parents=True, exist_ok=True)
    for fn in LAYER_FILES:
        panelize_gerber(SINGLE_DIR / fn, PANEL_DIR / fn)
    generate_board_outline_gko(PANEL_DIR / "Gerber_BoardOutlineLayer.GKO")
    holes_mm = panelize_drill(SINGLE_DIR / "Drill_PTH_Through.DRL", PANEL_DIR / "Drill_PTH_Through.DRL")
    write_readme(PANEL_DIR / "README_VCUT.txt")
    verify_panel(holes_mm)
    render_previews(holes_mm)
    package_zip()


if __name__ == "__main__":
    main()
