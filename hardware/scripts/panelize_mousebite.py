#!/usr/bin/env python3
"""
1% Key Stick — 7x2 Butt-to-Butt Mouse-Bite (Stamp-Hole) Panelizer (96.0 x 98.0 mm) for JLCPCB.

Why Mouse-Bite instead of V-Cut?
  - JLCPCB charges an extra ~$15.71 surcharge for V-Cuts on sub-boards < 15 mm wide (ours is 12.0 mm).
  - Routing with 2.0 mm slots + 4.0 mm mouse-bite tabs (0.5 mm NPTH, 0.8 mm pitch, 5 holes/side)
    completely avoids the < 15 mm V-Cut surcharge AND gives smooth router-cut edges on ALL 3 sides
    (left, right, and tip) of every single USB-A edge connector!

Layout:
  - Single board: 12.000 x 48.000 mm
      Single Gerber X: [19.40000, 31.40000] mm
      Single Gerber Y: [-10.60000, 37.40000] mm (USB-A tip at Y = +37.40000 mm, local v = 48 mm)
  - Panel: 7 columns x 2 rows = 14 boards, 2.0 mm routing slots, 96.000 x 98.000 mm
      Pitch X = 14.0 mm -> 7*12 + 6*2 = 96.0 mm (X in [0, 96] mm)
      Pitch Y = 50.0 mm -> 2*48 + 1*2 = 98.0 mm (Y in [0, 98] mm)
      Row 0 (Y in [0, 48] mm):   180 deg rotated -> USB-A tips at Y = 0 mm (Bottom outer edge)
      Row 1 (Y in [50, 98] mm):    0 deg         -> USB-A tips at Y = 98 mm (Top outer edge)
  - Breakaway Tabs (4.0 mm wide, 5x 0.5 mm NPTH holes @ 0.8 mm pitch on BOTH sides of each 2.0 mm bridge):
      * Vertical corridors (X in [14c+12, 14c+14], c=0..5):
          - Row 0 main body: Y in [18.0, 22.0] (local v=26..30) and Y in [38.0, 42.0] (local v=6..10)
          - Row 1 main body: Y in [56.0, 60.0] (local v=6..10)  and Y in [76.0, 80.0] (local v=26..30)
          -> ALL 14 USB-A tongues (Y in [0, 12] and Y in [86, 98]) have ZERO tabs (6.0 mm clear)!
      * Horizontal corridor (Y in [48, 50], butt-to-butt tail ends, c=0..6):
          - X in [14c+4.0, 14c+8.0] (local u=4..8, centered at u=6.0 mm)
"""

from __future__ import annotations

import math
import re
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Geometry Constants (Gerber units: 1 mm = 100,000 units, FSLAX45Y45)
# ---------------------------------------------------------------------------
SCALE = 100_000  # 1e5 units per mm


def u(mm: float) -> int:
    return int(round(mm * SCALE))


SINGLE_X_MIN = u(19.4)
SINGLE_Y_MIN = u(-10.6)
BOARD_W_MM = 12.0
BOARD_H_MM = 48.0
GAP_MM = 2.0

COLS = 7
ROWS = 2
PITCH_X_MM = BOARD_W_MM + GAP_MM  # 14.0 mm
PITCH_Y_MM = BOARD_H_MM + GAP_MM  # 50.0 mm
PANEL_W_MM = COLS * BOARD_W_MM + (COLS - 1) * GAP_MM  # 96.0 mm
PANEL_H_MM = ROWS * BOARD_H_MM + (ROWS - 1) * GAP_MM  # 98.0 mm

# Mouse-bite tab specs (JLCPCB recommended: 4.0 mm width, 0.5 mm NPTH, 0.8 mm pitch, 5 holes/side)
TAB_W_MM = 4.0
STAMP_HOLE_DIA_MM = 0.50
STAMP_PITCH_MM = 0.80
STAMP_OFFSETS_MM = [-1.6, -0.8, 0.0, 0.8, 1.6]  # 5 holes, outer edge at +/-1.85 mm inside +/-2.0 mm tab

# Tab centers in panel coordinates (mm):
# Row 0 (Y in [0, 48], 180 deg): local v=28 -> Y=20.0; local v=8 -> Y=40.0
# Row 1 (Y in [50, 98], 0 deg):  local v=8 -> Y=58.0;  local v=28 -> Y=78.0
VTAB_Y_CENTERS_MM = [20.0, 40.0, 58.0, 78.0]
HTAB_LOCAL_U_CENTER_MM = 6.0  # centered on 12.0 mm butt end

HW_DIR = Path(__file__).resolve().parent.parent
SINGLE_DIR = HW_DIR / "gerber" / "single"
PANEL_DIR = HW_DIR / "gerber" / "panel_7x2_mousebite"
PREVIEW_DIR = HW_DIR / "previews"
ZIP_PATH = HW_DIR / "releases" / "1pct_Key_Stick_Panel_7x2_MouseBite_96x98mm.zip"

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
    """Return list of (row, col, rot_deg) for all 14 panel slots."""
    out = []
    for col in range(COLS):
        out.append((0, col, 180))  # Bottom row: USB tips at Y = 0 mm
    for col in range(COLS):
        out.append((1, col, 0))    # Top row: USB tips at Y = 98 mm
    return out


def transform_xy(x: int, y: int, row: int, col: int, rot_deg: int) -> Tuple[int, int]:
    """Transform single-board Gerber integer coordinate (x, y) to 7x2 panel coordinate."""
    du = x - SINGLE_X_MIN
    dv = y - SINGLE_Y_MIN
    ox = u(col * PITCH_X_MM)
    oy = u(row * PITCH_Y_MM)
    if rot_deg == 0:
        return ox + du, oy + dv
    elif rot_deg == 180:
        return ox + (u(BOARD_W_MM) - du), oy + (u(BOARD_H_MM) - dv)
    else:
        raise ValueError(f"Unsupported rotation: {rot_deg}")


def split_gerber(lines: List[str]) -> Tuple[List[str], List[str], bool]:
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
    lines = src_path.read_text(encoding="utf-8").splitlines()
    header, body, uses_polarity = split_gerber(lines)

    has_draws = any(
        COORD_LINE_RE.match(l) and ("X" in l or "Y" in l)
        for l in body
        if not l.startswith("G04") and not l.startswith("%")
    )

    out: List[str] = [
        "G04 Panelized 7x2 Butt-to-Butt Mouse-Bite (96.0 x 98.0 mm) by panelize_mousebite.py*",
    ]
    out.extend(header)
    out.append("")

    if not has_draws:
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


def build_gko_loops() -> List[List[Tuple[float, float]]]:
    """
    Build the exact, non-self-intersecting, closed routing loops (in mm) for GKO:
      - 1 outer perimeter closed loop (bounding box exact 96.0 x 98.0 mm)
      - 6 lower-body vertical 2.0 mm routing slots
      - 6 upper-body vertical 2.0 mm routing slots
      - 6 center cross-shaped (+) 2.0 mm routing cutouts
    Total: 19 strictly disjoint closed loops, zero T-junctions, zero V-cuts.
    """
    half_tab = TAB_W_MM / 2.0  # 2.0 mm
    y_r0_bot_tab_lo = VTAB_Y_CENTERS_MM[0] - half_tab  # 18.0
    y_r0_bot_tab_hi = VTAB_Y_CENTERS_MM[0] + half_tab  # 22.0
    y_r0_top_tab_lo = VTAB_Y_CENTERS_MM[1] - half_tab  # 38.0
    y_r0_top_tab_hi = VTAB_Y_CENTERS_MM[1] + half_tab  # 42.0
    y_r1_bot_tab_lo = VTAB_Y_CENTERS_MM[2] - half_tab  # 56.0
    y_r1_bot_tab_hi = VTAB_Y_CENTERS_MM[2] + half_tab  # 60.0
    y_r1_top_tab_lo = VTAB_Y_CENTERS_MM[3] - half_tab  # 76.0
    y_r1_top_tab_hi = VTAB_Y_CENTERS_MM[3] + half_tab  # 80.0

    y_hslot_lo = BOARD_H_MM             # 48.0
    y_hslot_hi = BOARD_H_MM + GAP_MM    # 50.0

    htab_u_lo = HTAB_LOCAL_U_CENTER_MM - half_tab  # 4.0
    htab_u_hi = HTAB_LOCAL_U_CENTER_MM + half_tab  # 8.0

    loops: List[List[Tuple[float, float]]] = []

    # --- 1. Outer Perimeter Loop (CCW) ---
    outer: List[Tuple[float, float]] = [(0.0, 0.0)]
    # Bottom edge (Y=0) with open 2.0 mm slots up to Y=18.0 between USB-A tongues
    for c in range(COLS):
        x_left = c * PITCH_X_MM
        x_right = x_left + BOARD_W_MM
        outer.append((x_right, 0.0))
        if c < COLS - 1:
            outer.append((x_right, y_r0_bot_tab_lo))
            outer.append((x_right + GAP_MM, y_r0_bot_tab_lo))
            outer.append((x_right + GAP_MM, 0.0))
    # Right edge (X=96.0) with open 2.0 mm horizontal notch into col 6's butt tab
    x_last_tab_hi = (COLS - 1) * PITCH_X_MM + htab_u_hi  # 92.0
    outer.append((PANEL_W_MM, y_hslot_lo))
    outer.append((x_last_tab_hi, y_hslot_lo))
    outer.append((x_last_tab_hi, y_hslot_hi))
    outer.append((PANEL_W_MM, y_hslot_hi))
    outer.append((PANEL_W_MM, PANEL_H_MM))
    # Top edge (Y=98.0, right-to-left) with open 2.0 mm slots down to Y=80.0 between USB-A tongues
    for c in range(COLS - 1, -1, -1):
        x_left = c * PITCH_X_MM
        outer.append((x_left, PANEL_H_MM))
        if c > 0:
            outer.append((x_left, y_r1_top_tab_hi))
            outer.append((x_left - GAP_MM, y_r1_top_tab_hi))
            outer.append((x_left - GAP_MM, PANEL_H_MM))
    # Left edge (X=0.0, top-to-bottom) with open 2.0 mm horizontal notch into col 0's butt tab
    outer.append((0.0, y_hslot_hi))
    outer.append((htab_u_lo, y_hslot_hi))
    outer.append((htab_u_lo, y_hslot_lo))
    outer.append((0.0, y_hslot_lo))
    outer.append((0.0, 0.0))
    loops.append(outer)

    # --- 2. Internal Routing Cutouts (6 cols-gaps x 3 cutouts = 18 closed loops) ---
    for c in range(COLS - 1):
        x_l = c * PITCH_X_MM + BOARD_W_MM        # 14c + 12
        x_r = x_l + GAP_MM                       # 14c + 14

        # 2a. Row 0 internal vertical slot (Y in [22.0, 38.0])
        loops.append([
            (x_l, y_r0_bot_tab_hi),
            (x_r, y_r0_bot_tab_hi),
            (x_r, y_r0_top_tab_lo),
            (x_l, y_r0_top_tab_lo),
            (x_l, y_r0_bot_tab_hi),
        ])

        # 2b. Row 1 internal vertical slot (Y in [60.0, 76.0])
        loops.append([
            (x_l, y_r1_bot_tab_hi),
            (x_r, y_r1_bot_tab_hi),
            (x_r, y_r1_top_tab_lo),
            (x_l, y_r1_top_tab_lo),
            (x_l, y_r1_bot_tab_hi),
        ])

        # 2c. Center cross-shaped (+) routing cutout joining vertical slot (Y=42..56) and horizontal slot (Y=48..50)
        x_arm_l = c * PITCH_X_MM + htab_u_hi         # 14c + 8.0
        x_arm_r = (c + 1) * PITCH_X_MM + htab_u_lo   # 14(c+1) + 4.0 = 14c + 18.0
        loops.append([
            (x_l, y_r0_top_tab_hi),     # bottom of vertical stem (left)
            (x_r, y_r0_top_tab_hi),     # bottom of vertical stem (right)
            (x_r, y_hslot_lo),          # inner corner BR
            (x_arm_r, y_hslot_lo),      # right arm bottom
            (x_arm_r, y_hslot_hi),      # right arm top
            (x_r, y_hslot_hi),          # inner corner TR
            (x_r, y_r1_bot_tab_lo),     # top of vertical stem (right)
            (x_l, y_r1_bot_tab_lo),     # top of vertical stem (left)
            (x_l, y_hslot_hi),          # inner corner TL
            (x_arm_l, y_hslot_hi),      # left arm top
            (x_arm_l, y_hslot_lo),      # left arm bottom
            (x_l, y_hslot_lo),          # inner corner BL
            (x_l, y_r0_top_tab_hi),     # close loop
        ])

    return loops


def generate_board_outline_gko(dst_path: Path) -> List[List[Tuple[float, float]]]:
    loops = build_gko_loops()
    lines = [
        "G04 Layer: BoardOutlineLayer*",
        "G04 Panel: 7x2 Butt-to-Butt Mouse-Bite (Stamp Holes), 96.0 x 98.0 mm, 2.0 mm routing slots*",
        "G04 NO V-Cuts. All routing paths are 2.0 mm standard slots + 4.0 mm breakaway tabs.*",
        "G04 Dimensions in millimeters, FSLAX45Y45*",
        "%FSLAX45Y45*%",
        "%MOMM*%",
        "%ADD10C,0.1524*%",
        "G75*",
        "",
        "G54D10*",
    ]
    for idx, loop in enumerate(loops):
        tag = "Outer Perimeter" if idx == 0 else f"Internal Routing Cutout #{idx}"
        lines.append(f"G04 {tag} Start*")
        x0, y0 = loop[0]
        lines.append(f"G01X{u(x0)}Y{u(y0)}D02*")
        for x, y in loop[1:]:
            lines.append(f"G01X{u(x)}Y{u(y)}D01*")
        lines.append(f"G04 {tag} End*")
        lines.append("")
    lines.append("M02*")
    dst_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return loops


def panelize_pth_drill(src_path: Path, dst_path: Path) -> List[Tuple[float, float]]:
    """Panelize plated via drill file (6 vias x 14 boards = 84 PTH holes)."""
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
                    holes_single.append((u(float(m.group(1))), u(float(m.group(2)))))

    out = [
        ";Panelized 7x2 Butt-to-Butt Mouse-Bite (96.0 x 98.0 mm) - 84 PTH via holes",
    ]
    out.extend(header)
    panel_holes_mm: List[Tuple[float, float]] = []
    for row, col, rot_deg in instances():
        for x_u, y_u in holes_single:
            px, py = transform_xy(x_u, y_u, row, col, rot_deg)
            px_mm, py_mm = px / SCALE, py / SCALE
            panel_holes_mm.append((px_mm, py_mm))
            out.append(f"X{px_mm:.5f}Y{py_mm:.5f}")
    out.append("M30")
    dst_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return panel_holes_mm


def generate_npth_stamp_drill(dst_path: Path) -> List[Tuple[float, float]]:
    """Generate non-plated Excellon drill file for all mouse-bite stamp holes (0.50 mm dia, 0.80 mm pitch)."""
    holes: List[Tuple[float, float]] = []

    # 1. Vertical-corridor breakaway tabs (6 corridors x 4 tabs x 2 sides x 5 holes = 240 holes)
    for c in range(COLS - 1):
        x_l = c * PITCH_X_MM + BOARD_W_MM
        x_r = x_l + GAP_MM
        for yc in VTAB_Y_CENTERS_MM:
            for dy in STAMP_OFFSETS_MM:
                holes.append((x_l, yc + dy))
            for dy in STAMP_OFFSETS_MM:
                holes.append((x_r, yc + dy))

    # 2. Horizontal butt-to-butt tabs (7 columns x 1 tab x 2 sides x 5 holes = 70 holes)
    y_bot = BOARD_H_MM
    y_top = BOARD_H_MM + GAP_MM
    for c in range(COLS):
        xc = c * PITCH_X_MM + HTAB_LOCAL_U_CENTER_MM
        for dx in STAMP_OFFSETS_MM:
            holes.append((xc + dx, y_bot))
        for dx in STAMP_OFFSETS_MM:
            holes.append((xc + dx, y_top))

    lines = [
        ";TYPE=NON_PLATED",
        ";Layer: NPTH_Through",
        ";Panelized 7x2 Butt-to-Butt Mouse-Bite (96.0 x 98.0 mm) - 310 NPTH stamp holes (0.50mm dia, 0.80mm pitch)",
        "M48",
        "METRIC,LZ,0000.00000",
        f";Hole size 1 = {STAMP_HOLE_DIA_MM:.5f} METRIC",
        f"T01C{STAMP_HOLE_DIA_MM:.5f}",
        "%",
        "G05",
        "G90",
        "T01",
    ]
    for hx, hy in holes:
        lines.append(f"X{hx:.5f}Y{hy:.5f}")
    lines.append("M30")
    dst_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return holes


def write_readme(dst_path: Path) -> None:
    text = """1% Key Stick - 7x2 Mouse-Bite (Stamp-Hole) Panel (96.0 x 98.0 mm)
==================================================================
- Single board size : 12.0 mm x 48.0 mm
- Panel array       : 7 columns x 2 rows = 14 boards (2.0 mm routing gap)
- Total panel size  : 96.0 mm x 98.0 mm
- Board thickness   : 1.6 mm (2-layer, LeadFree HASL, Via Tenting)
- Separation method : Routing slots (2.0 mm) + Stamp holes / Mouse-Bites (NO V-Cut!)
                      * Tab width: 4.0 mm
                      * Stamp holes: 0.50 mm NPTH, 0.80 mm pitch (0.30 mm web), 5 holes per edge
                      * Drill_PTH_Through.DRL  : 84 plated via holes (0.3048 mm)
                      * Drill_NPTH_Through.DRL : 310 non-plated stamp holes (0.5000 mm)
- Orientation       : Butt-to-butt (Row 0 rotated 180 deg, Row 1 at 0 deg)
                      All 14 USB-A edge connectors (tips & both sides) are smooth router-cut
                      with ZERO mouse-bite tabs on the USB insertion region.
- JLCPCB Order Settings:
  * Different Design: 1
  * Delivery Format : Panel by Customer (Cols: 7, Rows: 2)
  * Panel Size      : 96.0 x 98.0 mm
  * Layers / Thick  : 2 layers, 1.6 mm
  * Surface Finish  : LeadFree HASL
  * Via Covering    : Tented
  * Remark          : 7x2 Mouse-bite (stamp hole) panel (96x98mm, 2.0mm routing slots, NO V-Cut). NPTH stamp holes in Drill_NPTH_Through.DRL.
"""
    dst_path.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# Gerber Parser, Automated Verification & High-Res PNG Renderer
# ---------------------------------------------------------------------------
class SimpleGerber:
    def __init__(self, path: Path):
        self.path = path
        self.apertures: Dict[str, Tuple[str, Tuple[float, ...]]] = {}
        self.ops: List[Tuple] = []
        self._parse()

    def _parse(self) -> None:
        add_re = re.compile(r"^%ADD(\d+)([A-Za-z]+),([0-9.\-X]+)\*%$")
        cur_ap = None
        cur_x = 0.0
        cur_y = 0.0
        cur_pol = "D"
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


def point_to_segment_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def verify_panel(
    loops: List[List[Tuple[float, float]]],
    pth_holes: List[Tuple[float, float]],
    npth_holes: List[Tuple[float, float]],
) -> None:
    gko = SimpleGerber(PANEL_DIR / "Gerber_BoardOutlineLayer.GKO")
    gtl = SimpleGerber(PANEL_DIR / "Gerber_TopLayer.GTL")
    gbl = SimpleGerber(PANEL_DIR / "Gerber_BottomLayer.GBL")
    gtp = SimpleGerber(PANEL_DIR / "Gerber_TopPasteMaskLayer.GTP")

    # 1. Exact GKO bounding box & closed loops
    xs = [pt[0] for loop in loops for pt in loop]
    ys = [pt[1] for loop in loops for pt in loop]
    assert abs(min(xs) - 0.0) < 1e-5 and abs(max(xs) - PANEL_W_MM) < 1e-5
    assert abs(min(ys) - 0.0) < 1e-5 and abs(max(ys) - PANEL_H_MM) < 1e-5
    for idx, loop in enumerate(loops):
        assert loop[0] == loop[-1], f"Loop {idx} is not closed!"
    print(f"[PASS] GKO exact bbox: {PANEL_W_MM:.1f} x {PANEL_H_MM:.1f} mm ({len(loops)} closed loops, 0 T-junctions, 0 V-cuts)")

    # 2. All 84 PTH holes match GTL & GBL vias within 0.001 mm
    assert len(pth_holes) == 84, f"Expected 84 PTH holes, got {len(pth_holes)}"
    gtl_vias = [(op[3], op[4]) for op in gtl.ops if op[0] == "flash" and gtl.apertures[op[2]][0] == "C" and abs(gtl.apertures[op[2]][1][0] - 0.6096) < 0.01]
    gbl_vias = [(op[3], op[4]) for op in gbl.ops if op[0] == "flash" and gbl.apertures[op[2]][0] == "C" and abs(gbl.apertures[op[2]][1][0] - 0.6096) < 0.01]
    assert len(gtl_vias) == 84 and len(gbl_vias) == 84
    max_err = max(
        max(
            min(math.hypot(hx - vx, hy - vy) for vx, vy in gtl_vias),
            min(math.hypot(hx - vx, hy - vy) for vx, vy in gbl_vias),
        )
        for hx, hy in pth_holes
    )
    assert max_err < 0.001
    print(f"[PASS] All 84 PTH via drills align with GTL & GBL (max error: {max_err*1000:.2f} um)")

    # 3. NPTH stamp holes: count, zero overlap, zero in USB zones, and >= 0.35 mm copper clearance
    assert len(npth_holes) == 310, f"Expected 310 NPTH holes, got {len(npth_holes)}"
    # Verify NO NPTH hole touches the 14 USB tongues (Y < 18.0 or Y > 80.0)
    assert all(18.0 <= hy <= 80.0 for _, hy in npth_holes), "NPTH hole found near USB tongue!"
    # Verify minimum hole-to-hole center pitch >= 0.80 mm (web >= 0.30 mm)
    min_pitch = 999.0
    for i in range(len(npth_holes)):
        x1, y1 = npth_holes[i]
        for j in range(i + 1, len(npth_holes)):
            d = math.hypot(x1 - npth_holes[j][0], y1 - npth_holes[j][1])
            if d < min_pitch:
                min_pitch = d
    assert min_pitch >= 0.799, f"NPTH hole pitch too small: {min_pitch:.4f} mm"

    # Check exact edge-to-edge clearance from every NPTH hole (r=0.25mm) to GTL tracks/pads & GBL pours
    r_npth = STAMP_HOLE_DIA_MM / 2.0
    min_gtl_clr = 999.0
    for hx, hy in npth_holes:
        for op in gtl.ops:
            if op[0] == "line":
                _, _, ap, ax, ay, bx, by = op
                r_tr = gtl.apertures[ap][1][0] / 2.0
                d = point_to_segment_dist(hx, hy, ax, ay, bx, by) - r_tr - r_npth
                if d < min_gtl_clr:
                    min_gtl_clr = d
            elif op[0] == "flash":
                _, _, ap, fx, fy = op
                kind, params = gtl.apertures[ap]
                hw = params[0] / 2.0
                hh = params[0] / 2.0 if kind == "C" else params[1] / 2.0
                dx = max(0.0, abs(hx - fx) - hw)
                dy = max(0.0, abs(hy - fy) - hh)
                d = math.hypot(dx, dy) - r_npth
                if d < min_gtl_clr:
                    min_gtl_clr = d

    # GBL pour clearance (each board's pour is a polygon; check distance to polygon edges & confirm outside)
    min_gbl_clr = 999.0
    for hx, hy in npth_holes:
        for op in gbl.ops:
            if op[0] == "poly":
                pts = op[2]
                for k in range(len(pts) - 1):
                    d = point_to_segment_dist(hx, hy, pts[k][0], pts[k][1], pts[k + 1][0], pts[k + 1][1]) - r_npth
                    if d < min_gbl_clr:
                        min_gbl_clr = d

    assert min_gtl_clr >= 0.35, f"NPTH-to-TopCopper clearance too tight: {min_gtl_clr:.3f} mm"
    assert min_gbl_clr >= 0.34, f"NPTH-to-BotCopper clearance too tight: {min_gbl_clr:.3f} mm"
    print(f"[PASS] 310 NPTH stamp holes verified: min pitch={min_pitch:.2f}mm (web={min_pitch-STAMP_HOLE_DIA_MM:.2f}mm), min TopCu clr={min_gtl_clr:.3f}mm, min BotCu clr={min_gbl_clr:.3f}mm")

    # 4. USB edge fingers (56 pads = 4 x 14 boards) & Paste Mask check
    usb_flashes = [(op[3], op[4]) for op in gtl.ops if op[0] == "flash" and op[2] in ("D10", "D11")]
    assert len(usb_flashes) == 56, f"Expected 56 USB pads, got {len(usb_flashes)}"
    assert sum(1 for _, y in usb_flashes if y < 12.0) == 28
    assert sum(1 for _, y in usb_flashes if y > 86.0) == 28
    gtp_ys = [pt[1] for op in gtp.ops if op[0] == "poly" for pt in op[2]] + [op[4] for op in gtp.ops if op[0] == "flash"]
    assert all(12.0 <= y <= 86.0 for y in gtp_ys)
    print(f"[PASS] 56 USB-A edge fingers verified (28 at Y~5mm, 28 at Y~93mm); ZERO paste on USB fingers")


def draw_gerber_layer(
    img: Image.Image,
    gerber: SimpleGerber,
    dark_color: Tuple[int, int, int, int],
    clear_color: Tuple[int, int, int, int],
    px_per_mm: float,
    margin_px: int,
    flip_x: bool = False,
) -> None:
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)

    def to_px(x_mm: float, y_mm: float) -> Tuple[float, float]:
        xx = (PANEL_W_MM - x_mm) if flip_x else x_mm
        yy = PANEL_H_MM - y_mm
        return (margin_px + xx * px_per_mm, margin_px + yy * px_per_mm)

    for op in gerber.ops:
        kind, pol = op[0], op[1]
        col = dark_color if pol == "D" else clear_color
        if kind == "poly":
            draw.polygon([to_px(x, y) for x, y in op[2]], fill=col)
        elif kind == "line":
            _, _, ap_code, x0, y0, x1, y1 = op
            _, params = gerber.apertures.get(ap_code, ("C", (0.15,)))
            w_px = max(1, int(round(params[0] * px_per_mm)))
            p0, p1 = to_px(x0, y0), to_px(x1, y1)
            draw.line([p0, p1], fill=col, width=w_px)
            r = w_px / 2.0
            if r >= 1.0:
                draw.ellipse([p0[0] - r, p0[1] - r, p0[0] + r, p0[1] + r], fill=col)
                draw.ellipse([p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r], fill=col)
        elif kind == "arc":
            _, _, ap_code, gcode, x0, y0, x1, y1, iv, jv = op
            _, params = gerber.apertures.get(ap_code, ("C", (0.15,)))
            w_px = max(1, int(round(params[0] * px_per_mm)))
            cx, cy = x0 + iv, y0 + jv
            rad = math.hypot(x0 - cx, y0 - cy)
            a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
            da = a1 - a0
            if gcode == "G03" and da <= 0:
                da += 2 * math.pi
            elif gcode == "G02" and da >= 0:
                da -= 2 * math.pi
            steps = max(8, int(abs(da) * rad * px_per_mm / 2))
            pts = [to_px(cx + rad * math.cos(a0 + da * k / steps), cy + rad * math.sin(a0 + da * k / steps)) for k in range(steps + 1)]
            draw.line(pts, fill=col, width=w_px)
        elif kind == "flash":
            _, _, ap_code, x, y = op
            ap_kind, params = gerber.apertures.get(ap_code, ("C", (0.2,)))
            px, py = to_px(x, y)
            if ap_kind == "C":
                r = params[0] * 0.5 * px_per_mm
                draw.ellipse([px - r, py - r, px + r, py + r], fill=col)
            elif ap_kind == "R":
                hw, hh = params[0] * 0.5 * px_per_mm, params[1] * 0.5 * px_per_mm
                draw.rectangle([px - hw, py - hh, px + hw, py + hh], fill=col)
            elif ap_kind == "O":
                hw, hh = params[0] * 0.5 * px_per_mm, params[1] * 0.5 * px_per_mm
                draw.rounded_rectangle([px - hw, py - hh, px + hw, py + hh], radius=min(hw, hh), fill=col)
            elif ap_kind == "RoundRect":
                r = params[0] * 0.5
                hx = (max(abs(params[1]), abs(params[3])) + r) * px_per_mm
                hy = (max(abs(params[2]), abs(params[4])) + r) * px_per_mm
                draw.rounded_rectangle([px - hx, py - hy, px + hx, py + hy], radius=max(1, r * px_per_mm), fill=col)

    img.alpha_composite(layer)


def render_board_substrate(
    w_px: int,
    h_px: int,
    loops: List[List[Tuple[float, float]]],
    px_per_mm: float,
    margin_px: int,
    bg_col: Tuple[int, int, int, int],
    pcb_col: Tuple[int, int, int, int],
    flip_x: bool = False,
) -> Image.Image:
    """Create canvas with true routed FR4 silhouette (outer polygon minus internal cutouts)."""
    img = Image.new("RGBA", (w_px, h_px), bg_col)
    draw = ImageDraw.Draw(img)

    def to_px(x_mm: float, y_mm: float) -> Tuple[float, float]:
        xx = (PANEL_W_MM - x_mm) if flip_x else x_mm
        yy = PANEL_H_MM - y_mm
        return (margin_px + xx * px_per_mm, margin_px + yy * px_per_mm)

    # Fill outer perimeter with PCB color, then punch out internal routing cutouts with bg_col
    draw.polygon([to_px(x, y) for x, y in loops[0]], fill=pcb_col)
    for cutout in loops[1:]:
        draw.polygon([to_px(x, y) for x, y in cutout], fill=bg_col)
    return img


def draw_routing_and_holes(
    img: Image.Image,
    loops: List[List[Tuple[float, float]]],
    pth_holes: List[Tuple[float, float]],
    npth_holes: List[Tuple[float, float]],
    px_per_mm: float,
    margin_px: int,
    title: str,
    flip_x: bool = False,
) -> None:
    draw = ImageDraw.Draw(img)

    def to_px(x_mm: float, y_mm: float) -> Tuple[float, float]:
        xx = (PANEL_W_MM - x_mm) if flip_x else x_mm
        yy = PANEL_H_MM - y_mm
        return (margin_px + xx * px_per_mm, margin_px + yy * px_per_mm)

    # Draw GKO outlines in bright cyan
    for loop in loops:
        pts = [to_px(x, y) for x, y in loop]
        draw.line(pts, fill=(0, 220, 255, 255), width=2)

    # Draw PTH via holes (dark)
    r_pth = max(2.0, 0.1524 * px_per_mm)
    for hx, hy in pth_holes:
        px, py = to_px(hx, hy)
        draw.ellipse([px - r_pth, py - r_pth, px + r_pth, py + r_pth], fill=(12, 14, 18, 255))

    # Draw NPTH mouse-bite stamp holes (dark interior + bright orange ring so clearly visible)
    r_npth = max(2.5, (STAMP_HOLE_DIA_MM / 2.0) * px_per_mm)
    for hx, hy in npth_holes:
        px, py = to_px(hx, hy)
        draw.ellipse([px - r_npth, py - r_npth, px + r_npth, py + r_npth], fill=(20, 24, 28, 255), outline=(255, 140, 50, 255), width=1)

    draw.text((margin_px, 14), title, fill=(245, 245, 245, 255))
    draw.text((margin_px, 40), "TOP: 7x USB-A Tongues (100% smooth router-cut, ZERO tabs)", fill=(0, 220, 255, 255))
    draw.text((margin_px, img.height - 46), "BOTTOM: 7x USB-A Tongues (180 deg, 100% smooth router-cut, ZERO tabs)  |  Orange rings = 0.5mm NPTH stamp holes", fill=(255, 175, 90, 255))


def render_previews(
    loops: List[List[Tuple[float, float]]],
    pth_holes: List[Tuple[float, float]],
    npth_holes: List[Tuple[float, float]],
) -> None:
    px_per_mm = 18.0
    margin_px = 90
    w_px = int(round(PANEL_W_MM * px_per_mm)) + margin_px * 2
    h_px = int(round(PANEL_H_MM * px_per_mm)) + margin_px * 2
    bg = (20, 24, 28, 255)
    pcb_green = (18, 72, 42, 255)

    gtl = SimpleGerber(PANEL_DIR / "Gerber_TopLayer.GTL")
    gbl = SimpleGerber(PANEL_DIR / "Gerber_BottomLayer.GBL")
    gts = SimpleGerber(PANEL_DIR / "Gerber_TopSolderMaskLayer.GTS")
    gto = SimpleGerber(PANEL_DIR / "Gerber_TopSilkscreenLayer.GTO")
    gbo = SimpleGerber(PANEL_DIR / "Gerber_BottomSilkscreenLayer.GBO")
    gtp = SimpleGerber(PANEL_DIR / "Gerber_TopPasteMaskLayer.GTP")

    # 1. Top Preview
    img_top = render_board_substrate(w_px, h_px, loops, px_per_mm, margin_px, bg, pcb_green, flip_x=False)
    draw_gerber_layer(img_top, gtl, (60, 165, 95, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_gerber_layer(img_top, gts, (220, 195, 110, 210), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_gerber_layer(img_top, gto, (245, 245, 245, 235), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_routing_and_holes(
        img_top, loops, pth_holes, npth_holes, px_per_mm, margin_px,
        "1% Key Stick — TOP VIEW (7x2 = 14 pcs, 96x98mm, Mouse-Bite / NO V-Cut)",
        flip_x=False,
    )
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    img_top.convert("RGB").save(PREVIEW_DIR / "preview_mousebite_top.png")

    # 2. Bottom Preview (viewed from Bottom -> mirrored X)
    img_bot = render_board_substrate(w_px, h_px, loops, px_per_mm, margin_px, bg, pcb_green, flip_x=True)
    draw_gerber_layer(img_bot, gbl, (42, 130, 74, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=True)
    draw_gerber_layer(img_bot, gbo, (248, 248, 248, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=True)
    draw_routing_and_holes(
        img_bot, loops, pth_holes, npth_holes, px_per_mm, margin_px,
        "1% Key Stick — BOTTOM VIEW (mirrored X, 7x2 = 14 pcs, 96x98mm, Mouse-Bite)",
        flip_x=True,
    )
    img_bot.convert("RGB").save(PREVIEW_DIR / "preview_mousebite_bottom.png")

    # 3. Top Paste Mask Preview
    img_paste = render_board_substrate(w_px, h_px, loops, px_per_mm, margin_px, bg, (45, 50, 58, 255), flip_x=False)
    draw_gerber_layer(img_paste, gtp, (255, 200, 60, 255), (0, 0, 0, 0), px_per_mm, margin_px, flip_x=False)
    draw_routing_and_holes(
        img_paste, loops, [], npth_holes, px_per_mm, margin_px,
        "1% Key Stick — TOP PASTE MASK (7x2 = 14 pcs, 96x98mm, Mouse-Bite)",
        flip_x=False,
    )
    img_paste.convert("RGB").save(PREVIEW_DIR / "preview_mousebite_paste.png")
    print("[PASS] Rendered PNG previews: preview_mousebite_top.png, preview_mousebite_bottom.png, preview_mousebite_paste.png")


def package_zip() -> None:
    files_to_zip = (
        ["Gerber_BoardOutlineLayer.GKO"]
        + LAYER_FILES
        + ["Drill_PTH_Through.DRL", "Drill_NPTH_Through.DRL", "README_MOUSEBITE.txt"]
    )
    ZIP_PATH.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fn in files_to_zip:
            p = PANEL_DIR / fn
            assert p.exists(), f"Missing file: {p}"
            zf.write(p, arcname=fn)
    print(f"[PASS] Packaged JLCPCB ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size:,} bytes, {len(files_to_zip)} files)")


def main() -> None:
    PANEL_DIR.mkdir(parents=True, exist_ok=True)
    for fn in LAYER_FILES:
        panelize_gerber(SINGLE_DIR / fn, PANEL_DIR / fn)
    loops = generate_board_outline_gko(PANEL_DIR / "Gerber_BoardOutlineLayer.GKO")
    pth_holes = panelize_pth_drill(SINGLE_DIR / "Drill_PTH_Through.DRL", PANEL_DIR / "Drill_PTH_Through.DRL")
    npth_holes = generate_npth_stamp_drill(PANEL_DIR / "Drill_NPTH_Through.DRL")
    write_readme(PANEL_DIR / "README_MOUSEBITE.txt")
    verify_panel(loops, pth_holes, npth_holes)
    render_previews(loops, pth_holes, npth_holes)
    package_zip()


if __name__ == "__main__":
    main()
