"""
Portrait contact sheets rendered in the real client (I-490).

The static scan (lib/portrait_camera.py) measures the bind pose; the client frames the Stand animation, which
retail meshes hold differently. This module renders every portrait the way oUF/ElvUI does
(PlayerModel:SetModel + SetCamera(0)) in an F-219 slot and classifies each tile from its pixels.

Layout the probe draws (UI units, FULLSCREEN_DIALOG strata, parentless: ElvUI's AFK screen hides UIParent):
  - a COLS x ROWS grid of TILE-sized PlayerModel frames, each on a flat BG-coloured backdrop and framed by a
    BORDER-coloured 3-unit ring (the analyser finds tiles by that ring);
  - a page barcode at the top left: a MARK square, then BITS squares, white = 1, black = 0, least significant
    bit first. The analyser reads the page number from it, so a screenshot maps to its page whatever the timing.
Pages advance every PAGE_SECONDS on GetTime(); shoot every ~2 s and keep the last shot of each page (models
load during the first seconds of a page).

Tile classes (pixels inside the ring that differ from BG = model):
  EMPTY     coverage < 2%: the camera looks past the model, or it did not load
  CLOSEUP   coverage >= 92%: the frame is filled edge to edge (the HD murloc's eye)
  BODY      the model does not reach the tile's bottom edge (feet and floor margin visible): a full-body shot
  OK        anything else (a head-and-shoulders portrait reaches the bottom and leaves background above)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

COLS, ROWS = 6, 4
PER_PAGE = COLS * ROWS
TILE = 120          # UI units
GAP = 14
PAGE_SECONDS = 9.0          # untextured
PAGE_SECONDS_TEXTURED = 15.0  # 24 spawn commands at 4/s, then two draws
BITS = 10
BG = (0.10, 0.12, 0.30)      # deep blue backdrop
BORDER = (1.0, 0.0, 1.0)     # magenta ring
MARK = (1.0, 0.0, 0.0)       # barcode start


def lua_string(s: str) -> str:
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def build_addon(models: List[str], entries: List[int], start_delay: float = 12.0, textured: bool = True,
                page_seconds: float = PAGE_SECONDS) -> Tuple[str, str]:
    """(toc, lua) of the ZepPortraitSheet probe.

    models: client model paths (backslash form, .m2); entries: a spawn-safe creature entry per model (0 = none).
    textured: each page first `.npc add temp`s its entries next to the GM (fills the client's creature cache:
    PlayerModel:SetCreature never queries the server), then draws them with SetCreature, so the tile shows the
    creature's own display - skins, textures, geosets. Tiles without an entry, and every tile when not
    textured, draw the bare mesh with SetModel (no skins: white).
    """
    toc = ('## Interface: 30300\n## Title: ZepPortraitSheet\n'
           '## Notes: I-490 portrait contact sheet probe (F-219 only)\nZepPortraitSheet.lua\n')
    rows = ',\n'.join(f'  {{{lua_string(m)}, {int(e) if textured else 0}}}' for m, e in zip(models, entries))
    lua = f'''-- I-490 portrait contact sheet probe: never ship (F-219 overlay only).
local MODELS = {{
{rows}
}}
local COLS, ROWS, TILE, GAP, PAGE, BITS = {COLS}, {ROWS}, {TILE}, {GAP}, {page_seconds}, {BITS}
local TEXTURED = {'true' if textured else 'false'}
-- no parent: ElvUI's AFK screen (5 min idle) hides UIParent and everything under it
local host = CreateFrame("Frame", "ZPSHost", nil)
host:SetFrameStrata("FULLSCREEN_DIALOG"); host:SetAllPoints(WorldFrame); host:SetScale(UIParent:GetEffectiveScale())
local function solid(parent, layer, r, g, b)
  local t = parent:CreateTexture(nil, layer); t:SetTexture(r, g, b, 1); return t
end
local black = solid(host, "BACKGROUND", 0, 0, 0); black:SetAllPoints(host)
local tiles, bits = {{}}, {{}}
local w = COLS * TILE + (COLS - 1) * GAP
local h = ROWS * TILE + (ROWS - 1) * GAP
for i = 1, COLS * ROWS do
  local c, r = (i - 1) % COLS, math.floor((i - 1) / COLS)
  local f = CreateFrame("Frame", nil, host)
  f:SetSize(TILE, TILE)
  f:SetPoint("TOPLEFT", host, "CENTER", -w / 2 + c * (TILE + GAP), h / 2 - r * (TILE + GAP) - 20)
  local ring = solid(f, "BACKGROUND", {BORDER[0]}, {BORDER[1]}, {BORDER[2]})
  ring:SetPoint("TOPLEFT", -3, 3); ring:SetPoint("BOTTOMRIGHT", 3, -3)
  local bg = solid(f, "BORDER", {BG[0]}, {BG[1]}, {BG[2]}); bg:SetAllPoints(f)
  local pm = CreateFrame("PlayerModel", nil, f); pm:SetAllPoints(f)
  tiles[i] = pm
end
local mark = solid(host, "ARTWORK", {MARK[0]}, {MARK[1]}, {MARK[2]})
mark:SetSize(14, 14); mark:SetPoint("TOPLEFT", host, "TOPLEFT", 20, -20)
mark:Hide()   -- shown with the first page: an all-black barcode before it would read as page 0
for b = 1, BITS do
  local t = solid(host, "ARTWORK", 0, 0, 0)
  t:SetSize(14, 14); t:SetPoint("TOPLEFT", host, "TOPLEFT", 20 + b * 18, -20)
  bits[b] = t
end
local queue, nextCmd = {{}}, 0
local function cmd(s) table.insert(queue, s) end
local function barcode(page)
  mark:Show()
  for b = 1, BITS do
    local on = math.floor(page / 2 ^ (b - 1)) % 2 == 1
    bits[b]:SetTexture(on and 1 or 0, on and 1 or 0, on and 1 or 0, 1)
  end
end
local function each(page, fn)
  for i = 1, COLS * ROWS do fn(i, MODELS[page * COLS * ROWS + i], tiles[i]) end
end
local function prime(page)      -- page start: clear the tiles, spawn this page's creatures (cache fill)
  each(page, function(i, m, pm)
    pm:ClearModel(); pm:Hide()
    if m and m[2] > 0 then cmd(".npc add temp " .. m[2]) end
  end)
end
local function draw(page)
  each(page, function(i, m, pm)
    if not m then pm:Hide(); return end
    pm:Show()
    if m[2] > 0 then pm:SetCreature(m[2]) else pm:SetModel(m[1]) end
    pm:SetCamera(0)
  end)
end
local t0, page, stage, last = nil, -1, 0, math.ceil(#MODELS / (COLS * ROWS)) - 1
host:RegisterEvent("PLAYER_ENTERING_WORLD")
host:SetScript("OnEvent", function()
  if t0 then return end
  t0 = GetTime()
  if TEXTURED then cmd(".gm on"); cmd(".tele GMIsland") end
end)
host:SetScript("OnUpdate", function()
  if not t0 then return end
  local now = GetTime()
  if #queue > 0 and now >= nextCmd then
    SendChatMessage(table.remove(queue, 1), "SAY"); nextCmd = now + 0.25
  end
  local x = (now - t0 - {start_delay}) / PAGE
  local p = math.floor(x)
  if p < 0 or p > last + 1 then return end
  if p ~= page then
    page, stage = p, 0
    if p > last then print("ZPS done"); return end
    barcode(p)
    if TEXTURED then prime(p) else draw(p); stage = 2 end
  end
  local frac = x - p
  if stage == 0 and frac >= 0.55 then draw(p); stage = 1
  elseif stage == 1 and frac >= 0.75 then draw(p); stage = 2 end   -- again: late cache answers
end)
'''
    return toc, lua


@dataclass
class Tile:
    page: int
    slot: int
    rect: Tuple[int, int, int, int]
    coverage: float
    reaches_bottom: bool
    top_margin: float
    bottom_margin: float
    cls: str


def _mask(arr, rgb, tol):
    import numpy as np
    return (np.abs(arr[..., :3].astype(int) - np.array(rgb)) <= tol).all(axis=-1)


def read_page(img) -> Optional[int]:
    """The barcode's page number, or None when the probe's mark is not on the shot."""
    import numpy as np
    arr = np.asarray(img.convert('RGB'))
    red = _mask(arr[:200, :200], tuple(int(c * 255) for c in MARK), 30)
    ys, xs = np.nonzero(red)
    if len(xs) < 9:
        return None
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    size = x1 - x0 + 1
    pitch = size * 18.0 / 14.0
    cy = (y0 + y1) // 2
    page = 0
    for b in range(1, BITS + 1):
        cx = int(x0 + b * pitch + size / 2)
        if cx >= arr.shape[1]:
            return None
        if int(arr[cy, cx, :3].astype(int).sum()) > 3 * 128:
            page |= 1 << (b - 1)
    return page


def find_tiles(img) -> List[Tuple[int, int, int, int]]:
    """Inner rectangles of the magenta rings, in reading order."""
    import numpy as np
    arr = np.asarray(img.convert('RGB'))
    mask = _mask(arr, tuple(int(c * 255) for c in BORDER), 50)
    pts = set(map(tuple, np.argwhere(mask)))
    rects = []
    while pts:
        seed = pts.pop()
        stack, comp = [seed], [seed]
        while stack:
            y, x = stack.pop()
            for n in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if n in pts:
                    pts.remove(n)
                    stack.append(n)
                    comp.append(n)
        ys = [c[0] for c in comp]
        xs = [c[1] for c in comp]
        by0, by1, bx0, bx1 = min(ys), max(ys), min(xs), max(xs)
        if bx1 - bx0 < 30 or by1 - by0 < 30:
            continue
        my = (by0 + by1) // 2
        tk = 0
        while bx0 + tk < bx1 and mask[my, bx0 + tk]:
            tk += 1
        rects.append((bx0 + tk, by0 + tk, bx1 - tk, by1 - tk))
    rects.sort(key=lambda r: (round(r[1] / 20), r[0]))
    return _grid(rects)


def _grid(rects: List[Tuple[int, int, int, int]]) -> List[Tuple[int, int, int, int]]:
    """The full COLS x ROWS grid from the rings found: a model drawing over a ring (an ear, a horn, a glow)
    breaks it, and one missed ring used to shift every later tile onto its neighbour's model."""
    if len(rects) < 2:
        return rects
    import statistics
    w = statistics.median(r[2] - r[0] for r in rects)
    h = statistics.median(r[3] - r[1] for r in rects)
    xs = sorted(r[0] for r in rects)
    ys = sorted(r[1] for r in rects)
    steps = [b - a for a, b in zip(xs, xs[1:]) if b - a > w / 2] + [b - a for a, b in zip(ys, ys[1:]) if b - a > h / 2]
    if not steps:
        return rects
    approx = min(steps)                                 # one tile + gap, to the pixel below
    x0 = min(xs)
    y0 = min(ys)

    def fit(vals, v0):
        ks = [(v - v0) / round((v - v0) / approx) for v in vals if round((v - v0) / approx) >= 1]
        return statistics.median(ks) if ks else approx
    px, py = fit(xs, x0), fit(ys, y0)
    # every ring found must sit on the grid, else keep what was found
    if any(abs((r[0] - x0) / px - round((r[0] - x0) / px)) > 0.15 or
           abs((r[1] - y0) / py - round((r[1] - y0) / py)) > 0.15 for r in rects):
        return rects
    return [(int(round(x0 + c * px)), int(round(y0 + rw * py)), int(round(x0 + c * px + w)),
             int(round(y0 + rw * py + h))) for rw in range(ROWS) for c in range(COLS)]


WHITE_SHARE = 0.35     # share of model pixels that are bright and grey: an unskinned (white) model


def classify(img, rect) -> Tuple[float, bool, float, float, float, str]:
    """(coverage, reaches_bottom, top margin, bottom margin, white share, class) of one tile; WHITE is decided
    by the caller (it only means something for textured tiles)."""
    import numpy as np
    x0, y0, x1, y1 = rect
    arr = np.asarray(img.convert('RGB'))[y0:y1 + 1, x0:x1 + 1].astype(int)
    model = ~_mask(arr, tuple(int(c * 255) for c in BG), 22)
    hh, ww = model.shape
    coverage = float(model.mean())
    lo, hi = arr.min(axis=-1), arr.max(axis=-1)
    whiteish = (lo >= 170) & (hi - lo <= 30) & model
    white = float(whiteish.sum()) / max(1, int(model.sum()))
    rows = model.sum(axis=1) > max(2, ww * 0.03)
    idx = np.nonzero(rows)[0]
    top = int(idx[0]) if len(idx) else hh
    bottom = int(hh - 1 - idx[-1]) if len(idx) else hh
    reaches_bottom = bottom <= max(2, hh * 0.04)
    if coverage < 0.02:
        cls = 'EMPTY'
    elif coverage >= 0.92:
        cls = 'CLOSEUP'
    elif not reaches_bottom:
        cls = 'BODY'
    else:
        cls = 'OK'
    return coverage, reaches_bottom, top / hh, bottom / hh, white, cls
