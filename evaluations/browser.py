"""Run against the initialized local workbench with public adapters available."""

import argparse
import json
from pathlib import Path

from playwright.sync_api import expect, sync_playwright


def check(url, capture):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            channel="msedge" if __import__("os").name == "nt" else None
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1400})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        expect(page.locator(".card")).to_have_count(4)

        def submit():
            with page.expect_response(lambda r: r.url.endswith("/api/run")) as event:
                page.locator("#run").click()
            data = event.value.json()
            expect(page.locator("#download")).to_be_visible()
            return data

        thermal = submit()
        assert thermal["status"] == "ok" and thermal["tool"] == "cooling"
        expect(page.locator("#output table tr")).to_have_count(4)
        page.locator("#series").select_option("2")
        page.locator("#sample").fill("4")
        expect(page.locator("#readout")).to_contain_text(
            "Lower" if page.locator("#series").input_value() == "1" else "Upper"
        )
        if capture:
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path="career/cooling.png")
        page.locator(".card").filter(has_text="H2PipeBench").click()
        page.locator("#question").fill(
            "Calculate the hydrogen pipeline pressure drop for 50 km and 500 mm."
        )
        partial = submit()
        assert partial["status"] == "missing"
        for field, value in {
            "inlet_mpa": "8",
            "temperature_k": "313.15",
            "mass_flow": "6",
            "roughness_um": "20",
            "compare_mm": "550",
        }.items():
            page.locator(f'[data-field="{field}"]').fill(value)
        pipe = submit()
        assert pipe["status"] == "ok" and len(pipe["result"]["series"]) == 2
        if capture:
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path="career/pipeline.png")
        with page.expect_download() as downloaded:
            page.locator("#download").click()
        assert (
            json.loads(Path(downloaded.value.path()).read_text(encoding="utf-8"))
            == pipe
        )
        page.locator(".card").filter(has_text="MicroStructAI").click()
        assert submit()["result"]["details"]["paired_images"] == 20
        page.locator(".card").filter(has_text="Engineering AI Copilot").click()
        assert "20 kWh" in submit()["message"]
        page.set_viewport_size({"width": 390, "height": 844})
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        )
        assert not errors, errors
        browser.close()
        print(
            "Browser passed four applications, missing inputs, comparison, chart inspection, downloaded report, mobile overflow and JS error checks."
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--url", default="http://127.0.0.1:8789")
    p.add_argument("--capture", action="store_true")
    args = p.parse_args()
    check(args.url, args.capture)
