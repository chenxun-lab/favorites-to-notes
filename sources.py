"""Optional online sources. Never import a daily browser profile."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.parse as url
import urllib.request as http

COLLECTION = "https://www.douyin.com/user/self?showTab=collection"
BILI = "https://api.bilibili.com"
PATTERNS = {
    "douyin": (r"(?:www\.)?douyin\.com/(?:video|note)/(\d{10,24})", "www.douyin.com/video/"),
    "bilibili": (r"(?:www\.)?bilibili\.com/video/(BV[A-Za-z0-9]{10})/?", "www.bilibili.com/video/"),
    "youtube": (r"(?:(?:www\.|m\.)?youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)([\w-]{11})", "www.youtube.com/watch?v="),
}


def canonical(link):
    import hashlib
    u = url.urlsplit(link.strip())
    if u.scheme != "https" or u.username or u.password or u.port:
        raise ValueError("请用不含凭据的 https 原视频链接")
    target = u.netloc.lower() + u.path
    if u.path == "/watch":
        target += "?v=" + url.parse_qs(u.query).get("v", [""])[0]
    for platform, (pattern, prefix) in PATTERNS.items():
        match = re.fullmatch(pattern, target, re.ASCII)
        if match:
            vid = match.group(1)
            if platform == "bilibili" and url.parse_qs(u.query).get("p", ["1"]) != ["1"]:
                raise ValueError("暂只支持 B 站第一分 P")
            if platform == "douyin" and "/note/" in target:
                prefix = "www.douyin.com/note/"
            return platform + "-" + vid, "https://" + prefix + vid
    if (u.netloc.lower().endswith((".youtube.com", ".douyin.com", ".bilibili.com"))
            or u.hostname in ("youtube.com", "douyin.com", "bilibili.com", "youtu.be", "b23.tv")):
        raise ValueError("请用完整作品链接，短链先在浏览器展开")
    if not re.fullmatch(r"[A-Za-z0-9.-]+/[-A-Za-z0-9_./%~]+", target) or u.query or u.fragment:
        raise ValueError("其他网站只支持无参数的 https 地址")
    return "web-" + hashlib.sha256(target.encode()).hexdigest()[:20], "https://" + target


def fetch(link, referer="", limit=10_000_000):
    headers = {"User-Agent": "Mozilla/5.0"}
    if referer:
        headers["Referer"] = referer
    with http.urlopen(http.Request(link, headers=headers), timeout=30) as r:
        data = r.read(limit + 1)
        if len(data) > limit:
            raise ValueError("响应体超过限制")
        return data


def bili_api(path):
    result = json.loads(fetch(BILI + path, "https://www.bilibili.com/"))
    if result.get("code") != 0:
        raise RuntimeError("B站返回 " + str(result.get("code")))
    return result["data"]


def bili_list(fid):
    rows = []
    for n in range(1, 101):
        data = bili_api(f"/x/v3/fav/resource/list?media_id={fid}&pn={n}&ps=20&platform=web")
        info = data["info"]
        if str(info["id"]) != fid:
            raise ValueError("收藏夹 ID 不匹配")
        page = data["medias"]
        if page is None and info["media_count"] == 0:
            page = []
        rows.extend(page)
        if data["has_more"] is False:
            break
        if not page or data["has_more"] is not True:
            raise ValueError("B站分页异常")
    else:
        raise ValueError("B站分页超限")
    videos = [x for x in rows if x.get("type") == 2]
    if len(rows) != info["media_count"] or len({x["bvid"] for x in videos}) != len(videos):
        raise ValueError("B站收藏夹数量不符或重复")
    print("B站作品", len(videos), "非视频", len(rows)-len(videos))
    return [{"url": "https://www.bilibili.com/video/" + x["bvid"], "title": x["title"]} for x in videos]


def bili_sub(vid):
    info = bili_api("/x/web-interface/view?bvid=" + vid)
    if info["bvid"] != vid:
        raise ValueError("B站片号不符")
    data = bili_api(f"/x/player/v2?bvid={vid}&cid={info['pages'][0]['cid']}")
    for track in data.get("subtitle", {}).get("subtitles", []):
        link = url.urljoin("https://www.bilibili.com", track["subtitle_url"])
        u = url.urlsplit(link)
        if u.scheme != "https" or not u.hostname.endswith((".hdslb.com", ".bilibili.com", ".bilivideo.com")):
            continue
        body = json.loads(fetch(link, "https://www.bilibili.com/"))["body"]
        if body:
            return "\n".join(f"[{float(x['from']):.2f}s] {x['content']}" for x in body if x["content"].strip())
    return ""


def ytdlp(*args):
    cmd = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--no-cache-dir", "--no-plugin-dirs",
           "--socket-timeout", "15", "--retries", "1", "--extractor-retries", "1", "--encoding", "utf-8"]
    result = subprocess.run(cmd + list(args), capture_output=True, timeout=180)
    if result.returncode:
        err = result.stderr.decode("utf-8", "replace")
        if "No module named" in err:
            raise RuntimeError("请先安装 yt-dlp")
        if "Sign in" in err or "login" in err.lower():
            raise RuntimeError("站点要求登录或验证")
        raise RuntimeError("yt-dlp 无法获取该资源")
    return result.stdout


def youtube_list(pid):
    data = json.loads(ytdlp("--flat-playlist", "--dump-single-json", "--abort-on-error",
                            "https://www.youtube.com/playlist?list=" + pid))
    entries = data["entries"]
    ids = [x["id"] for x in entries]
    if (data["id"] != pid or not ids or len(ids) != len(set(ids))
            or data.get("playlist_count") not in (None, len(ids))):
        raise ValueError("无法确认播放列表或数量不符")
    print("YouTube 公开可见条目", len(ids))
    return [{"url": "https://www.youtube.com/watch?v=" + x["id"], "title": x.get("title") or x["id"]}
            for x in entries]


def browser(playwright, visible):
    profile = Path("private-chrome").resolve()
    if not visible and not profile.is_dir():
        raise ValueError("请先运行 login，用自己的专用窗口登录抖音")
    return playwright.chromium.launch_persistent_context(
        str(profile), channel="chrome", headless=not visible, locale="zh-CN",
        viewport={"width": 1600, "height": 900}, args=["--mute-audio"])


def login():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        ctx = browser(p, True)
        try:
            page = ctx.pages[0]
            page.goto(COLLECTION, wait_until="domcontentloaded")
            input("在专用 Chrome 中登录，确认可以看到个人收藏，再回终端按回车保存。")
            page.locator("#semiTabfavorite_collection").wait_for(timeout=10000)
        finally:
            ctx.close()
    return 0


def check_snapshot(data, expected):
    items = {}
    for page in data:
        if page.get("status_code") != 0 or page.get("has_more") not in (True, False, 0, 1):
            raise ValueError("抖音响应异常，请核实登录")
        for item in page.get("aweme_list") or []:
            vid = str(item["aweme_id"])
            if not vid.isdecimal():
                raise ValueError("作品 ID 无效")
            kind = "note" if item.get("images") else "video"
            items[vid] = {"url": f"https://www.douyin.com/{kind}/{vid}", "title": item.get("desc") or vid,
                          "media": ((item.get("video") or {}).get("play_addr") or {}).get("url_list") or []}
    if not data or data[-1]["has_more"] or len(items) != expected:
        raise ValueError("抖音分页未完或数量不符")
    return items


def douyin_list(page, name):
    page.goto(COLLECTION, wait_until="domcontentloaded", timeout=30000)
    for tab in ("collection", "folder"):
        element = page.locator("#semiTabfavorite_" + tab)
        element.wait_for(timeout=12000)
        if element.get_attribute("aria-selected") != "true":
            element.click(timeout=5000)
    responses = []
    def capture(response):
        u = url.urlsplit(response.url)
        if (response.ok and u.hostname == "www.douyin.com"
                and u.path == "/aweme/v1/web/collects/video/list/"):
            responses.append(response)
    page.on("response", capture)
    page.get_by_text(name, exact=True).first.click(timeout=8000)
    active = page.locator("#collection-navigation .rsXcs5vD")
    active.get_by_text(name, exact=True).wait_for(timeout=8000)
    expected = int(active.inner_text().strip().splitlines()[-1])
    cards = page.locator('li a[href^="/video/"], li a[href^="/note/"]')
    for _ in range(100):
        page.wait_for_timeout(1100)
        ids = set(cards.evaluate_all("links => links.map(a=>new URL(a.href).pathname.split('/').pop())"))
        if len(ids) >= expected and responses:
            break
        page.keyboard.press("End")
        page.mouse.wheel(0, 1500)
    folder_ids = {url.parse_qs(url.urlsplit(r.url).query)["collects_id"][0] for r in responses}
    items = check_snapshot([r.json() for r in responses], expected)
    if len(folder_ids) != 1 or items.keys() != ids:
        raise ValueError("收藏夹卡片与响应不一致")
    print("抖音作品", len(items))
    return list(items.values())


def native(ctx, row):
    page = ctx.new_page()
    try:
        page.goto(row["url"], wait_until="domcontentloaded")
        page.locator(".ai-douyin-entry:visible").first.click(timeout=8000)
        tab = page.locator("#semiTabai_card:visible").first
        if tab.is_visible() and tab.get_attribute("aria-selected") == "false":
            tab.click(timeout=5000)
        last = ""
        repeats = 0
        for _ in range(10):
            page.wait_for_timeout(2200)
            bodies = page.locator(".flow-markdown-body:visible").all_inner_texts()
            body = bodies[-1].strip() if bodies else ""
            repeats = repeats + 1 if body == last and len(body) >= 30 else 0
            last = body
            if repeats >= 3 and canonical(page.url)[0] == canonical(row["url"])[0]:
                if not re.search("生成失败|暂不支持|未获取|请先登录|网络异常|没有收到", body):
                    return body
        raise ValueError("未读到稳定的原生总结")
    finally:
        page.close()


def discover(args):
    config = json.loads(args.config.read_text(encoding="utf-8-sig"))
    if not config or set(config) - {"douyin", "bilibili", "youtube"}:
        raise ValueError("请配置要读取的平台")
    for platform, names in config.items():
        if not isinstance(names, list) or not names:
            raise ValueError("每个平台至少配置一个收藏夹")
        for name in names:
            if not isinstance(name, str) or not name.strip():
                raise ValueError("请填写非空字符串")
            if platform == "douyin":
                from playwright.sync_api import sync_playwright
                with sync_playwright() as p:
                    ctx = browser(p, False)
                    try:
                        rows = douyin_list(ctx.new_page(), name)
                        for row in rows:
                            if args.native and not args.list_only:
                                row["reader"] = lambda r=row: native(ctx, r)
                            yield row
                    finally:
                        ctx.close()
            elif platform == "bilibili" and re.fullmatch("[0-9]+", name):
                yield from bili_list(name)
            elif platform == "youtube" and re.fullmatch("[A-Za-z0-9_-]+", name):
                yield from youtube_list(name)
            else:
                raise ValueError("需要收藏夹或列表 ID，不要填写整条链接")


def transcribe(path, model_dir):
    from faster_whisper import WhisperModel
    if not model_dir.is_dir():
        raise ValueError("请指定完整的本地模型目录")
    model = WhisperModel(str(model_dir.resolve()), device="cpu", compute_type="int8", local_files_only=True)
    segments, _ = model.transcribe(str(path), beam_size=3)
    return "\n".join(f"[{s.start:.1f}s] {s.text.strip()}" for s in segments if s.text.strip())


def transcript(row, args):
    key, link = canonical(row["url"])
    platform, vid = key.split("-", 1)
    with tempfile.TemporaryDirectory() as tmp:
        output = str(Path(tmp) / "clip.%(ext)s")
        if platform == "bilibili":
            text = bili_sub(vid)
            if text:
                return text, "B站字幕（P1）"
        if platform == "youtube":
            ytdlp("--no-playlist", "--skip-download", "--write-subs", "--write-auto-subs",
                  "--sub-langs", "zh-Hans,zh-CN,zh-Hant,zh,en", "--sub-format", "vtt",
                  "-o", output, link)
            for path in sorted(Path(tmp).glob("*.vtt"), key=lambda p: ".en." in p.name):
                return path.read_text(encoding="utf-8-sig"), "YouTube 字幕（可能为自动字幕）"
        if not args.asr:
            raise ValueError("未取得字幕，可手动补稿或按需启用 --asr")
        if platform == "douyin":
            media = Path(tmp) / "clip.mp4"
            for src in row["media"]:
                u = url.urlsplit(src)
                if u.scheme == "https" and u.hostname.endswith((".douyinvod.com", ".douyin.com", ".amemv.com")):
                    media.write_bytes(fetch(src, "https://www.douyin.com/", 128_000_000))
                    break
            else:
                raise ValueError("无可用的抖音媒体地址")
        else:
            ytdlp("--no-playlist", "-f", "bestaudio/best", "--max-filesize", "128M",
                  "-o", output, link + ("?p=1" if platform == "bilibili" else ""))
            media = next(Path(tmp).glob("clip.*"))
        return transcribe(media, args.asr), "本机 Whisper 转写（未校对）"
