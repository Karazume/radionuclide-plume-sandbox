"""Capture the README screenshots and demo GIF from the running application.

Start the app first (uvicorn app.main:app), then:
    pip install -r requirements-demo.txt
    python scripts/capture_demo.py --channel chrome      # or --channel msedge

Writes docs/img/app.png (page), docs/img/scene3d.png (the app's own PNG export) and
docs/img/demo.gif. Every frame is a screenshot of the real application after a real UI
interaction; nothing is drawn or edited afterwards except the caption strip on GIF frames.
"""

import argparse
import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "img"
UP_TO_DATE = "document.getElementById('statusbar').textContent.startsWith('Up to date')"


def font(size):
    for name in ("arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def settle(page):
    page.wait_for_function(UP_TO_DATE, timeout=20_000)
    page.wait_for_timeout(400)  # let WebGL and Plotly finish drawing


def frame(page, caption, clip):
    png = page.screenshot(clip=clip)
    img = Image.open(io.BytesIO(png)).convert("RGB")
    strip = Image.new("RGB", (img.width, 44), "#1b2430")
    ImageDraw.Draw(strip).text((14, 11), caption, fill="#ffffff", font=font(20))
    out = Image.new("RGB", (img.width, img.height + strip.height), "#ffffff")
    out.paste(strip, (0, 0))
    out.paste(img, (0, strip.height))
    out = out.resize((out.width * 2 // 3, out.height * 2 // 3), Image.LANCZOS)
    # Adaptive palette per frame keeps the colour bar faithful (GIF allows 256 colours).
    return out.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8000/")
    ap.add_argument("--channel", default="chrome")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel, headless=True,
                                    args=["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(args.url)
        settle(page)
        if not page.evaluate("!!document.querySelector('#scene canvas').getContext('webgl2')"):
            print("warning: WebGL2 context check failed; 3D frames may be blank")

        page.screenshot(path=str(OUT / "app.png"), full_page=True)
        data_url = page.evaluate(
            "(async () => (await import('/js/export_png.js'))"
            ".composePng().toDataURL('image/png'))()")
        (OUT / "scene3d.png").write_bytes(base64.b64decode(data_url.split(",", 1)[1]))

        box = page.locator(".scene-panel").bounding_box()
        charts = page.locator(".charts").bounding_box()
        clip = {"x": box["x"], "y": box["y"], "width": box["width"],
                "height": charts["y"] + charts["height"] - box["y"]}
        page.set_viewport_size({"width": 1440, "height": int(clip["y"] + clip["height"] + 20)})
        first = "Default synthetic scenario: I-131, 50 m stack, wind from W, class D rural"
        frames = [frame(page, first, clip)]

        def step(caption, action):
            action()
            settle(page)
            frames.append(frame(page, caption, clip))

        canvas = page.locator("#scene canvas").bounding_box()

        def add_receptor():
            page.click("[data-mode='receptor']")
            page.mouse.click(canvas["x"] + canvas["width"] * 0.62,
                             canvas["y"] + canvas["height"] * 0.55)
            page.click("[data-mode='orbit']")

        step("Click on the ground to add a receptor (R4)", add_receptor)
        step("Stability class B: faster spreading", lambda: page.select_option("#stability", "B"))
        step("Urban dispersion (Briggs urban, McElroy-Pooler basis)",
             lambda: page.select_option("#setting", "urban"))
        step("Cs-137: different coefficient and half-life",
             lambda: page.select_option("#nuclide", "Cs-137"))
        step("Exposure duration 6 h: dose scales with T",
             lambda: page.evaluate("""(() => { const s = document.getElementById('duration');
                 s.value = String(1000 * Math.log(21600 / 60) / Math.log(1440));
                 s.dispatchEvent(new Event('input', { bubbles: true })); })()"""))
        step("Wind from 300 deg: plume turns, all views follow",
             lambda: page.fill("[data-field='wind_from_deg']", "300"))
        step("Wind from 330 deg", lambda: page.fill("[data-field='wind_from_deg']", "330"))

        def orbit():
            cx, cy = canvas["x"] + canvas["width"] * 0.3, canvas["y"] + canvas["height"] * 0.8
            page.mouse.move(cx, cy)
            page.mouse.down()
            page.mouse.move(cx + 220, cy - 60, steps=12)
            page.mouse.up()

        step("Rotate the view (fields are unchanged; only the camera moves)", orbit)
        frames[0].save(OUT / "demo.gif", save_all=True, append_images=frames[1:], duration=1600,
                       loop=0, optimize=False)
        browser.close()
    for name in ("app.png", "scene3d.png", "demo.gif"):
        print(f"{name}: {(OUT / name).stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
