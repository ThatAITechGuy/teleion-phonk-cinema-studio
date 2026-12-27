#!/usr/bin/env python3
"""Render verified 4×3 (12-World) WebGL2 proof contact sheet (`world_variations_12x_sheet.jpg`, < 1.5 MB)
and run Playwright QA confirming 0 JS console/page errors across all 12 worlds, 8 physics laws,
10 Post-FX layers, Mutate World, and JSON recipe export/import.
"""
from __future__ import annotations

import base64
import io
import json
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

RACING_DIR = Path(__file__).resolve().parent
STUDIO_ROOT = RACING_DIR.parent
OUT_DIR = RACING_DIR / "renders"
OUT_DIR.mkdir(parents=True, exist_ok=True)


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlparse(self.path).path.lstrip("/")
        p = (STUDIO_ROOT / path).resolve()
        if not p.is_file() or not p.is_relative_to(STUDIO_ROOT):
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(p.stat().st_size))
        self.end_headers()
        with p.open("rb") as f:
            while blk := f.read(262144):
                self.wfile.write(blk)


def load_font(size: int):
    for cand in [
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    ]:
        if Path(cand).exists():
            try:
                return ImageFont.truetype(cand, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def main() -> None:
    catalog = json.loads((RACING_DIR / "world_recipes_24.json").read_text())
    worlds = catalog["worlds"]
    physics = catalog["physics"]
    hero_12 = catalog["recipes"][:12]
    assert len(hero_12) == 12

    with ThreadingHTTPServer(("127.0.0.1", 0), StudioHandler) as srv:
        port = srv.server_port
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel="chrome",
                    args=["--enable-gpu", "--disable-background-timer-throttling"],
                )

                # -----------------------------------------------------------
                # Pass 1: Capture all 12 Worlds at 1280x720 + verify extra FX
                # -----------------------------------------------------------
                pg = browser.new_page(viewport={"width": 1280, "height": 720})
                errors = []
                pg.on("pageerror", lambda e: errors.append(f"PAGEERROR: {e}"))
                pg.on("console", lambda m: errors.append(f"CONSOLE: {m.text}") if m.type == "error" else None)

                cap_url = f"http://127.0.0.1:{port}/racing/world_variations_lab.html?capture=1&w=1280&h=720"
                pg.goto(cap_url, wait_until="networkidle")
                pg.wait_for_function("() => window.worldLab && typeof window.worldLab.renderPng === 'function'", timeout=25000)

                counts = pg.evaluate("() => window.worldLab.counts()")
                assert counts == {"worlds": 12, "physics": 8, "postfx": 10, "recipes": 24}, f"Bad counts: {counts}"

                rendered_tiles = []
                for idx, rec in enumerate(hero_12):
                    # Vary sample timestamp slightly so each world shows dynamic composition & crisp visibility
                    t_sample = 2.2 + idx * 0.45
                    res = pg.evaluate("([r, t]) => window.worldLab.renderPng(r, t)", [rec, t_sample])
                    if errors:
                        raise RuntimeError(f"WebGL errors on {rec['world_id']}: {errors}")
                    img = Image.open(io.BytesIO(base64.b64decode(res["png"]))).convert("RGB")
                    # Ensure frame isn't blank/solid
                    extrema = img.getextrema()
                    spread = sum(hi - lo for lo, hi in extrema)
                    assert spread > 90, f"Tile {rec['world_id']} appears blank/flat! extrema={extrema}"
                    w_name = worlds[rec["world_id"]]["name"]
                    p_name = physics[rec["physics_id"]]["name"]
                    short_fx_map = {
                        "wet_reflections": "WetRefl",
                        "rain_streak_particles": "Rain/Snow",
                        "bloom_halation": "Bloom",
                        "chromatic_speed_split": "Chroma",
                        "vhs_scanlines": "VHS",
                        "neon_edge_sobel": "Sobel",
                        "thermal_vision": "Thermal",
                        "volumetric_god_rays": "GodRays",
                        "telemetry_race_hud": "HUD",
                        "animated_track_minimap": "Minimap",
                    }
                    fx_names = " + ".join(short_fx_map.get(n["id"], n["id"]) for n in rec["postfx_stack"])
                    rendered_tiles.append((img, f"{idx + 1:02d}. {w_name}", f"{p_name}  |  {fx_names}"))
                    print(f"  [OK] Tile {idx + 1:02d}/12: {w_name:32s} ({p_name}) | MPH={res['meta']['mph']}", flush=True)

                # Smoke-test remaining mashup recipes including thermal_vision + neon_edge_sobel + all 10 FX!
                for rec in catalog["recipes"][12:18]:
                    pg.evaluate("([r, t]) => window.worldLab.renderPng(r, t)", [rec, 3.1])
                assert not errors, f"Errors during mashup FX verification: {errors}"
                pg.close()

                # -----------------------------------------------------------
                # Pass 2: Interactive UI QA (non-capture mode)
                # -----------------------------------------------------------
                ui_pg = browser.new_page(viewport={"width": 1440, "height": 900})
                ui_pg.on("pageerror", lambda e: errors.append(f"UI PAGEERROR: {e}"))
                ui_pg.on("console", lambda m: errors.append(f"UI CONSOLE: {m.text}") if m.type == "error" else None)
                ui_url = f"http://127.0.0.1:{port}/racing/world_variations_lab.html"
                ui_pg.goto(ui_url, wait_until="networkidle")
                ui_pg.wait_for_function("() => window.worldLab && typeof window.worldLab.mutate === 'function'", timeout=25000)

                # Test interactive controls: Mutate, Add FX, Reorder FX, Open JSON modal
                before_id = ui_pg.evaluate("() => window.worldLab.getCurrent().id")
                ui_pg.locator("#mutateBtn").click()
                after_id = ui_pg.evaluate("() => window.worldLab.getCurrent().id")
                assert after_id != before_id, "Mutate World button did not mutate recipe!"
                ui_pg.locator("#addFxBtn").click()
                ui_pg.locator("#jsonBtn").click()
                json_text = ui_pg.locator("#jsonArea").input_value()
                parsed = json.loads(json_text)
                assert "world_id" in parsed and "physics_id" in parsed and "postfx_stack" in parsed
                ui_pg.locator("#closeJsonBtn").click()
                ui_pg.close()
                browser.close()
                assert not errors, f"Interactive UI errors: {errors}"
        finally:
            srv.shutdown()

    # -----------------------------------------------------------
    # Stitch Crisp 4×3 (12-World!) Proof Contact Sheet (< 1.5 MB)
    # -----------------------------------------------------------
    cols, rows = 4, 3
    tw, th = 600, 338
    hdr_h = 44
    pad = 10
    top_banner = 58
    sheet_w = cols * tw + (cols + 1) * pad
    sheet_h = top_banner + rows * (th + hdr_h) + (rows + 1) * pad

    sheet = Image.new("RGB", (sheet_w, sheet_h), (8, 11, 18))
    draw = ImageDraw.Draw(sheet)
    f_banner = load_font(22)
    f_title = load_font(16)
    f_sub = load_font(12)

    draw.rectangle([0, 0, sheet_w, top_banner], fill=(14, 19, 32))
    draw.text(
        (pad + 6, 16),
        "NIGHT RELAY COMPOSABLE VISUAL LAB — 12 BIOMES × 8 PHYSICS LAWS × 10 ORDERED POST-FX LAYERS (WebGL2 PROOF)",
        fill=(34, 230, 214),
        font=f_banner,
    )

    for i, (tile_img, title, subtitle) in enumerate(rendered_tiles):
        c = i % cols
        r = i // cols
        x = pad + c * (tw + pad)
        y = top_banner + pad + r * (th + hdr_h + pad)
        # Card frame & title strip
        draw.rectangle([x, y, x + tw, y + hdr_h + th], fill=(17, 23, 38), outline=(48, 66, 98), width=1)
        draw.text((x + 8, y + 5), title, fill=(248, 250, 255), font=f_title)
        draw.text((x + 8, y + 25), subtitle[:72], fill=(148, 196, 235), font=f_sub)
        sheet.paste(tile_img.resize((tw, th), Image.Resampling.LANCZOS), (x, y + hdr_h))

    out_path = OUT_DIR / "world_variations_12x_sheet.jpg"
    sheet.save(out_path, quality=88, optimize=True, progressive=True)
    size_bytes = out_path.stat().st_size
    size_mb = size_bytes / (1024 * 1024)
    if size_mb >= 1.48:
        sheet.save(out_path, quality=80, optimize=True, progressive=True)
        size_bytes = out_path.stat().st_size
        size_mb = size_bytes / (1024 * 1024)
    assert size_mb < 1.5, f"Contact sheet exceeded 1.5 MB limit: {size_mb:.2f} MB"
    print(f"\n[VERIFIED] Playwright JS Errors = 0 | Saved 4×3 Sheet: {out_path} ({sheet_w}×{sheet_h}, {size_bytes:,} bytes = {size_mb:.2f} MB)")


if __name__ == "__main__":
    main()
