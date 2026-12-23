import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import notes
import sources


class Notebook(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "lib"
        self.config = self.root / "in.json"
        self.record = {"url": "https://example.org/test", "title": "片名", "file": "sample.txt"}
        self.config.write_text(json.dumps([self.record]), encoding="utf8")
        (self.root / "sample.txt").write_text("第一行\n第二行", encoding="utf8")

    def cli(self, *cmd):
        argv = ["notes.py", "--out", str(self.out), *map(str, cmd)]
        buf = io.StringIO()
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(buf):
            rc = notes.main()
        return rc, buf.getvalue()

    def test_example(self):
        self.assertEqual(self.cli("import", "example/input.json")[0], 0)
        path, = self.out.glob("*.md")
        self.assertEqual(path.read_text("utf8"), Path("example/expected.md").read_text("utf8"))
        self.assertIn("跳过=1", self.cli("import", "example/input.json")[1])
        self.assertIn("命中 1", self.cli("search", "海浪声")[1])
        self.assertIn("命中 0", self.cli("search", "无此关键词")[1])

    def test_keep_personal_edits(self):
        self.cli("import", self.config)
        path, = self.out.glob("*.md")
        path.write_text("我的修改", encoding="utf8")
        self.assertEqual(self.cli("import", self.config)[0], 2)
        self.assertEqual(path.read_text("utf8"), "我的修改")

    def test_guide(self):
        self.cli("import", self.config)
        path, = self.out.glob("*.md")
        rev = self.cli("read", path.stem)[1].splitlines()[1]
        answer = self.root / "answer.txt"
        answer.write_text("这是解读正文〔稿3〕", encoding="utf8")
        with self.assertRaises(ValueError):
            self.cli("apply", path.stem, rev, answer)
        answer.write_text("这是解读正文〔稿2〕", encoding="utf8")
        with self.assertRaises(ValueError):
            self.cli("apply", path.stem, "stale", answer)
        self.cli("apply", path.stem, rev, answer)
        self.assertIn("命中 1", self.cli("search", "这是解读")[1])
        with self.assertRaises(ValueError):
            self.cli("apply", path.stem, rev, answer)

    def test_model_protocol_only(self):
        payload = {"choices": [{"finish_reason": "stop", "message": {"content": "模型模拟回答〔稿1〕"}}]}
        with patch.dict(os.environ, VN_MODEL="test", VN_ENDPOINT="http://localhost/chat"), \
                patch("notes.http.build_opener") as opener:
            opener.return_value.open.return_value = io.BytesIO(json.dumps(payload).encode())
            self.assertEqual(self.cli("import", self.config, "--ai")[0], 0)
            self.cli("import", self.config, "--ai")
            self.assertEqual(opener.return_value.open.call_count, 1)
            req = opener.return_value.open.call_args.args[0]
            self.assertIn("第二行", json.loads(req.data)["messages"][1]["content"])

    def test_failed_ai_keeps_text(self):
        with patch("notes.analyze", side_effect=TimeoutError) as ai:
            self.assertEqual(self.cli("import", self.config, "--ai")[0], 2)
            self.assertIn("命中 1", self.cli("search", "第二行")[1])
            self.cli("import", self.config, "--ai")
            self.assertEqual(ai.call_count, 1)

    def test_summary_then_transcript(self):
        row = {"url": self.record["url"], "summary": "这是平台总结"}
        self.config.write_text(json.dumps([row, self.record]), encoding="utf8")
        with patch("notes.analyze", return_value="这是测试文本〔稿1〕") as ai:
            self.cli("import", self.config, "--ai")
            self.assertEqual(ai.call_count, 1)
        path, = self.out.glob("*.md")
        self.assertIn("这是平台总结", path.read_text("utf8"))

    def test_failed_page(self):
        with patch("sources.bili_api", return_value={
                "info": {"id": "1", "media_count": 2}, "medias": [], "has_more": True}):
            with self.assertRaises(ValueError):
                sources.bili_list("1")
        for pages in ([], [{"status_code": 0, "has_more": 1}], [{"status_code": 0, "has_more": 0}]):
            with self.assertRaises(ValueError):
                sources.check_snapshot(pages, 1)

    def test_progress_across_runs(self):
        rows = [{"url": f"https://example.org/{i}", "title": str(i)} for i in range(2)]
        with patch("notes.discover", return_value=rows), patch("notes.transcript",
                side_effect=[ValueError(), ("下一条成功", "字幕"), ("第一条重试", "字幕")]) as t:
            self.assertEqual(self.cli("sync", self.config, "--limit", 1)[0], 2)
            self.assertIn("待补稿=1", self.cli("sync", self.config, "--limit", 1)[1])
            self.assertEqual(self.cli("sync", self.config, "--retry")[0], 0)
            self.assertEqual(t.call_count, 3)

    def test_links(self):
        for link in ("https://www.douyin.com/video/1234567890123456789",
                     "https://www.bilibili.com/video/BV1234567890"):
            self.assertEqual(sources.canonical(link + "?tracking=no")[1], link)
        self.assertEqual(sources.canonical("https://youtu.be/ABCDEFGHIJK"),
                         sources.canonical("https://www.youtube.com/watch?list=abc&v=ABCDEFGHIJK"))
        for link in ("javascript:alert(1)", "https://user:pass@example.org/x", "https://v.douyin.com/abc"):
            with self.assertRaises(ValueError):
                sources.canonical(link)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            notes.local_file(self.config, "../anything.txt")
        for raw in ("", "WEBVTT\n", "00:00:00.000 --> 00:00:03.000\n"):
            with self.assertRaises(ValueError):
                notes.parse(raw)

    def test_inert_markdown(self):
        self.assertNotIn("![", notes.safe("![m](https://example.org/m)"))
        self.assertNotIn("<img", notes.safe("<img src='x'>"))


@unittest.skipUnless(os.getenv("TEST_CHROME") == "1", "optional isolated Chrome replay")
class BrowserReplay(unittest.TestCase):
    def test_browse(self):
        from playwright.sync_api import sync_playwright
        with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
            for args in (["import","example/input.json"], ["browse"]):
                with patch.object(sys,"argv",["notes.py","--out",tmp,*args]):
                    self.assertEqual(notes.main(), 0)
            browser = pw.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page()
            page.goto((Path(tmp)/"index.html").as_uri())
            page.locator("input").fill("海浪声")
            self.assertTrue(page.locator("details p").is_visible())
            self.assertEqual(page.locator("a").get_attribute("href"), "https://example.org/lesson/audio")
            page.locator("input").fill("未命中")
            self.assertFalse(page.locator("article").is_visible())
            browser.close()

    def test_folder(self):
        from playwright.sync_api import sync_playwright
        vid = "1234567890123456789"
        html = f"""
        <button id="semiTabfavorite_collection">收藏</button>
        <button id="semiTabfavorite_folder">收藏夹</button>
        <button onclick="load()">测试</button>
        <div id="collection-navigation"></div>
        <script>
        async function load() {{
          await fetch('/aweme/v1/web/collects/video/list/?collects_id=1');
          document.querySelector('#collection-navigation').innerHTML =
          '<div class="rsXcs5vD"><span>测试</span><div>1</div></div><li><a href="/video/{vid}">内容</a></li>';
        }}
        </script>"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page()
            def serve(route):
                if route.request.url == sources.COLLECTION:
                    route.fulfill(content_type="text/html; charset=utf-8", body=html)
                elif "collects_id=1" in route.request.url:
                    route.fulfill(json={"status_code": 0, "has_more": 0, "aweme_list": [{"aweme_id": vid}]})
                else:
                    route.abort()
            page.route("**/*", serve)
            self.assertEqual(sources.douyin_list(page, "测试")[0]["url"], "https://www.douyin.com/video/" + vid)
            browser.close()


if __name__ == "__main__":
    unittest.main()
