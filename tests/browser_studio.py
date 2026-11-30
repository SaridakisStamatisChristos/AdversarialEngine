"""Actual Chromium smoke test. Playwright is a CI-only dependency."""
from pathlib import Path
import sys
import tempfile
from threading import Thread
from playwright.sync_api import sync_playwright,expect
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from adversarial_engine.studio.http import LocalServer
from adversarial_engine.studio.jobs import Jobs
from adversarial_engine.studio.records import Records
from adversarial_engine.studio.service import Service


def main():
    with tempfile.TemporaryDirectory() as root:
        records=Records(root)
        with Jobs(Service(),records) as jobs, LocalServer(0,jobs,False,records) as server:
            thread=Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with sync_playwright() as pw:
                    browser=pw.chromium.launch(headless=True)
                    page=browser.new_page(viewport={"width":390,"height":844})
                    errors=[]
                    external=[]
                    page.on("pageerror",lambda e: errors.append(str(e)))
                    def route(r):
                        if r.request.url.startswith(server.origin+"/"):
                            r.continue_()
                        else:
                            external.append(r.request.url)
                            r.abort()
                    page.route("**/*",route)
                    page.goto(server.origin+"/")
                    expect(page.get_by_role("heading",name="Research Studio")).to_be_visible()
                    page.get_by_role("button",name="measurement_summary",exact=True).click()
                    expect(page.locator("#operation")).to_have_value("measurement_summary")
                    page.get_by_role("button",name="Run experiment").click()
                    expect(page.locator("#result")).to_contain_text('"measurement_schema":1',timeout=20000)
                    expect(page.locator("#records").get_by_role("button",name="Rerun")).to_have_count(1)
                    page.locator("#records").get_by_role("button",name="Rerun").click()
                    expect(page.locator("#records").get_by_role("button",name="Rerun")).to_have_count(2,timeout=20000)
                    page.locator("#compare-left").select_option(index=0)
                    page.locator("#compare-right").select_option(index=1)
                    page.get_by_role("button",name="Compare",exact=True).click()
                    expect(page.locator("#compare-status")).to_contain_text("Identical exact report bytes")
                    expect(page.locator("#left-result")).to_contain_text('"measurement_schema":1')
                    page.get_by_role("button",name="Native benchmarks",exact=True).click()
                    page.get_by_role("button",name="Load verified benchmark ledger").click()
                    expect(page.locator("#benchmark-rows tr")).to_have_count(6)
                    page.reload()
                    page.get_by_role("button",name="Experiments",exact=True).click()
                    expect(page.locator("#records").get_by_role("button",name="Open")).to_have_count(2)
                    page.locator("#records").get_by_role("button",name="Open").first.click()
                    expect(page.locator("#result")).to_contain_text('"measurement_schema":1')
                    page.get_by_role("button",name="Evidence",exact=True).click()
                    with page.expect_download() as downloaded:
                        page.get_by_role("link",name="E5 package",exact=True).click()
                    original=Path(root)/"downloaded.json"
                    downloaded.value.save_as(original)
                    page.locator("#evidence-file").set_input_files(original)
                    page.get_by_role("button",name="Import evidence",exact=True).click()
                    expect(page.locator("#evidence-inspection")).to_contain_text("structural_only")
                    expect(page.locator("#evidence-items").get_by_role("button",name="Inspect")).to_have_count(1)
                    page.reload()
                    page.get_by_role("button",name="Evidence",exact=True).click()
                    page.locator("#evidence-items").get_by_role("button",name="Inspect").click()
                    expect(page.locator("#evidence-inspection")).to_contain_text("structural_only")
                    with page.expect_download() as reexported:
                        page.get_by_role("link",name="Download original package",exact=True).click()
                    copy=Path(root)/"reexported.json"
                    reexported.value.save_as(copy)
                    assert original.read_bytes()==copy.read_bytes()
                    assert len(records.list())==2
                    assert not errors,errors
                    assert not external,external
                    browser.close()
            finally:
                server.shutdown()
                thread.join(5)


if __name__=="__main__":
    main()
