"""静态版（docs/index.html）无头浏览器冒烟测试。

运行：pytest tests/test_static_smoke.py
依赖：playwright + 已安装的 chromium（pip install playwright && playwright install chromium）。
未安装 playwright 时自动 skip，不影响其余测试。
"""
import os
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")

ROOT = Path(__file__).resolve().parents[1]
URL = (ROOT / "docs" / "index.html").as_uri()


@pytest.fixture(scope="module")
def page():
    if Path("/tmp/pw-libs/usr/lib/x86_64-linux-gnu").exists():
        os.environ["LD_LIBRARY_PATH"] = "/tmp/pw-libs/usr/lib/x86_64-linux-gnu"
    with pw.sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        pg = browser.new_page(viewport={"width": 1600, "height": 1000})
        pg.goto(URL)
        yield pg
        browser.close()


def upload(pg, path):
    pg.locator("#file").set_input_files(str(path))
    pg.wait_for_selector("#chart canvas", timeout=30000)
    pg.wait_for_timeout(300)


def make_csv(tmp_path, name, text, encoding):
    p = tmp_path / name
    p.write_bytes(text.encode(encoding))
    return p


def test_utf8_upload_hover_and_series(page, tmp_path):
    csv = make_csv(tmp_path, "a.csv", "time,a,b\n" + "".join(f"2026-01-01 00:{i//60:02d}:{i%60:02d},{i*2},{i*3}\n" for i in range(500)), "utf-8")
    upload(page, csv)
    assert "500 行" in page.inner_text("#meta")
    assert page.evaluate("()=>chart.getOption().series.length") == 2
    box = page.locator("#chart").bounding_box()
    page.mouse.move(box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5, steps=3)
    page.wait_for_timeout(400)
    tip = page.evaluate("()=>[...document.querySelectorAll('div')].some(d=>d.style.position==='absolute'&&d.innerText.includes('a'))")
    assert tip, "悬停应出现含序列名的 tooltip"


def test_gbk_chinese_headers(page, tmp_path):
    csv = make_csv(tmp_path, "gbk.csv", "时间,温度,压力\n1,20,30\n2,21,31\n", "gbk")
    upload(page, csv)
    assert "gb18030" in page.inner_text("#meta")
    assert "温度" in page.inner_text("#cols")


def test_utf16_bom_autodetect(page, tmp_path):
    csv = make_csv(tmp_path, "u16.csv", "t,v\n1,2\n2,4\n", "utf-16")
    upload(page, csv)
    assert "utf-16" in page.inner_text("#meta")


def test_column_toggle_and_x_axis(page, tmp_path):
    csv = make_csv(tmp_path, "b.csv", "t,a,b,c\n1,1,2,3\n2,2,4,6\n", "utf-8")
    upload(page, csv)
    assert page.evaluate("()=>chart.getOption().series.length") == 3
    page.locator('#cols input[value="2"]').uncheck()
    assert page.evaluate("()=>chart.getOption().series.length") == 2
    page.select_option("#xsel", "t")
    assert page.evaluate("()=>chart.getOption().xAxis[0].name") == "t"


def test_preview_load_more(page, tmp_path):
    csv = make_csv(tmp_path, "big.csv", "t,v\n" + "".join(f"{i},{i}\n" for i in range(250)), "utf-8")
    upload(page, csv)
    page.locator("#previewBox summary").click()
    assert page.locator("#preview tbody tr").count() == 100
    page.locator("#more").click()
    assert page.locator("#preview tbody tr").count() == 200


def test_datazoom(page, tmp_path):
    csv = make_csv(tmp_path, "z.csv", "t,v\n" + "".join(f"{i},{i}\n" for i in range(300)), "utf-8")
    upload(page, csv)
    page.evaluate("()=>chart.dispatchAction({type:'dataZoom',start:30,end:60})")
    dz = page.evaluate("()=>chart.getOption().dataZoom[0]")
    assert dz["start"] == 30 and dz["end"] == 60


def test_empty_and_header_only(page, tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_bytes(b"")
    page.locator("#file").set_input_files(str(empty))
    page.wait_for_timeout(300)
    assert "文件为空" in page.inner_text("#err")
    head = make_csv(tmp_path, "head.csv", "t,v\n", "utf-8")
    page.locator("#file").set_input_files(str(head))
    page.wait_for_timeout(300)
    assert "只有表头" in page.inner_text("#err")
