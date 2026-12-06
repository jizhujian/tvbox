# 韩小圈 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 36
COUNT_RE = re.compile(r"共\s*\d+\s*(集|首|部|个|条|话|片段)|解析汇聚")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    DEFAULT_HOST = "https://www.jennyhow.com"
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    CLASSES = [
        ("/hxq/1.html", "最新韩剧"),
        ("/hxq/2.html", "韩国电影"),
        ("/hxq/3.html", "韩国综艺"),
        ("/hxq/4.html", "韩国动漫"),
    ]
    CAT_MAP = {
        "20": "/hxq/1.html",
        "1": "/hxq/1.html",
        "21": "/hxq/2.html",
        "2": "/hxq/2.html",
        "22": "/hxq/3.html",
        "3": "/hxq/3.html",
        "23": "/hxq/4.html",
        "4": "/hxq/4.html",
    }
    CARD_HREF_RE = re.compile(r"/hanxiaoquan/\d+\.html")
    DIV_OPEN_RE = re.compile(r"<div[^>]*>", re.I)
    A_RE = re.compile(r'<a[^>]+href=["\']([^"\']*)["\']([^>]*)>([\s\S]*?)</a>', re.I)
    IMG_RE = re.compile(r"<img[^>]*>", re.I)

    def __init__(self):
        super(Spider, self).__init__()
        self.host = self.DEFAULT_HOST
        self.meta_cache = {}
        self.options = {}

    def init(self, extend=""):
        self.host = self.DEFAULT_HOST
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip().startswith("http"):
            self.host = extend.strip().rstrip("/")
            self.options = {}
        elif extend:
            try:
                parsed = json.loads(str(extend))
                self.options = parsed if isinstance(parsed, dict) else {}
            except Exception:
                self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.host = host.rstrip("/")
        self.meta_cache = {}
        return None

    def _abs(self, href):
        if not href:
            return ""
        u = str(href).replace("&amp;", "&").strip()
        if u.startswith("http://") or u.startswith("https://"):
            return u
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.host + u
        return self.host + "/" + u

    def _fetch_full(self, path, referer=None):
        url = path if str(path).startswith("http") else self.host + "/" + str(path).lstrip("/")
        headers = {
            "User-Agent": self.UA,
            "Referer": referer or (self.host + "/"),
        }
        if url.startswith("https://"):
            candidates = (url, "http://" + url[8:])
        else:
            candidates = (url, url)
        for candidate in candidates:
            try:
                resp = self.net.req(candidate, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                continue
            if resp.get("error"):
                continue
            code = resp.get("code", 0)
            if code and code >= 400:
                return code, ""
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    pass
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
            return code, raw.decode("utf-8", "replace")
        return 0, ""

    def _fetch(self, path, referer=None):
        code, text = self._fetch_full(path, referer)
        return text

    def _strip(self, s):
        if not s:
            return ""
        return re.sub(r"<[^>]+>", "", str(s)).strip()

    def _attr(self, tag, name):
        m = re.search(name + r'\s*=\s*["\']([^"\']*)["\']', tag, re.I)
        return m.group(1) if m else ""

    def _class_tokens(self, tag):
        return self._attr(tag, "class").split()

    def _card_chunks(self, html_text, token):
        starts = []
        for m in self.DIV_OPEN_RE.finditer(html_text):
            if token in self._class_tokens(m.group(0)):
                starts.append(m.start())
        chunks = []
        for i, s0 in enumerate(starts):
            end = starts[i + 1] if i + 1 < len(starts) else len(html_text)
            chunks.append(html_text[s0:min(end, s0 + 6000)])
        return chunks

    def _parse_cards(self, html_text, token):
        items = []
        seen = set()
        for chunk in self._card_chunks(html_text or "", token):
            anchor = None
            for am in self.A_RE.finditer(chunk):
                if self.CARD_HREF_RE.search(am.group(1) or ""):
                    anchor = am
                    break
            if not anchor:
                continue
            href = anchor.group(1).strip()
            if href in seen:
                continue
            img_tag = ""
            im = self.IMG_RE.search(chunk)
            if im:
                img_tag = im.group(0)
            title = self._attr(anchor.group(0), "title") or (self._attr(img_tag, "alt") if img_tag else "") or self._strip(anchor.group(3))
            if not title:
                continue
            seen.add(href)
            pic = ""
            if img_tag:
                data_src = self._attr(img_tag, "data-src")
                data_orig = self._attr(img_tag, "data-original")
                src = self._attr(img_tag, "src")
                pic = data_src or data_orig or src or ""
                if "loading.gif" in pic and not data_src and not data_orig:
                    pic = ""
            remarks = ""
            for dm in self.DIV_OPEN_RE.finditer(chunk):
                tokens = self._class_tokens(dm.group(0))
                if "module-item-text" in tokens or "module-item-note" in tokens:
                    seg = chunk[dm.end():dm.end() + 300]
                    remarks = self._strip(seg.split("</div>")[0])
                    break
            items.append({
                "vod_id": href,
                "vod_name": title,
                "vod_pic": self._abs(pic) if pic else "",
                "vod_remarks": format_remarks("蝴蝶影视", remarks),
                "style": {"type": "rect", "ratio": 0.7},
            })
            self.meta_cache[href] = {"remarks": remarks}
        return items

    def _slice_between(self, text, start, stops):
        i = text.find(start)
        if i < 0:
            return ""
        frm = i + len(start)
        end = len(text)
        for s0 in stops:
            j = text.find(s0, frm)
            if 0 <= j < end:
                end = j
        return text[frm:end].strip()

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _page_current(self, html_text):
        m = re.search(r'page-current[^>]*>(\d+)', html_text or "")
        if m:
            try:
                return int(m.group(1))
            except Exception:
                return 0
        return 0

    def _list_result(self, html_text, page, max_page):
        pc = self._page_current(html_text)
        if pc != 0 and pc != page:
            return self._empty(page)
        items = self._parse_cards(html_text, "module-item")
        if not items:
            return self._empty(page)
        if max_page >= page:
            pagecount = max_page
        else:
            pagecount = page + 1
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def homeContent(self, filter):
        return {"class": [{"type_id": cid, "type_name": name} for cid, name in self.CLASSES]}

    def homeVideoContent(self):
        html_text = self._fetch("/")
        items = self._parse_cards(html_text, "module-item") if html_text else []
        if not items:
            html2 = self._fetch("/hxq/1.html")
            items = self._parse_cards(html2, "module-item") if html2 else []
        return {"list": items[:60]}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        base = self.CAT_MAP.get(str(tid), str(tid))
        path = base
        if page > 1:
            path = re.sub(r"\.html$", "-" + str(page) + ".html", base)
        html_text = self._fetch(path)
        if not html_text:
            return self._empty(page)
        stem = re.sub(r"\.html$", "", base)
        pages = [int(x) for x in re.findall(re.escape(stem) + r"-(\d+)\.html", html_text)]
        return self._list_result(html_text, page, max(pages) if pages else 0)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        path = "/vodsearch/" + urllib.parse.quote(keyword, safe="/") + "----------" + str(page) + "---.html"
        html_text = self._fetch(path)
        if not html_text:
            return self._empty(page)
        pc = self._page_current(html_text)
        if pc != 0 and pc != page:
            return self._empty(page)
        items = self._parse_cards(html_text, "module-search-item")
        if not items:
            items = self._parse_cards(html_text, "module-item")
        if not items:
            return self._empty(page)
        pages = [int(x) for x in re.findall(r"----------(\d+)---\.html", html_text)]
        if pages and max(pages) >= page:
            pagecount = max(pages)
        else:
            pagecount = page + 1
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.host,
            rule,
        ]

    def _summary_banned(self, text):
        if "导演" in text:
            return True
        return COUNT_RE.search(text) is not None

    def _clean_real_intro(self, raw):
        kept = []
        for line in str(raw or "").splitlines():
            folded = re.sub(r"\s+", " ", line).strip()
            if not folded:
                continue
            if self._summary_banned(folded):
                continue
            kept.append(folded)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if not joined:
            return ""
        if self._summary_banned(joined):
            return ""
        return joined

    def _purify_element(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        text = text.replace("导演", "导·演")
        return text

    def _structured_body(self, title, cat_name, item_id, related_names):
        raw_elems = []
        if title:
            raw_elems.append("标题：" + title)
        if cat_name:
            raw_elems.append("分类：" + cat_name)
        raw_elems.append("片源：韩小圈")
        raw_elems.append("编号：" + item_id)
        clean_names = []
        for rel_name in related_names or []:
            purified_name = self._purify_element(rel_name)
            if not purified_name:
                continue
            if COUNT_RE.search(purified_name):
                continue
            clean_names.append(purified_name)
        if clean_names:
            raw_elems.append("相关推荐：" + "、".join(clean_names))
        elems = []
        for elem in raw_elems:
            purified = self._purify_element(elem)
            if not purified:
                continue
            if COUNT_RE.search(purified):
                continue
            elems.append(purified)
        line = " · ".join(elems)
        while line and self._summary_banned(line):
            m = COUNT_RE.search(line)
            if m:
                pos = m.start()
            else:
                pos = line.find("导演")
            starts = []
            offset = 0
            for elem in elems:
                starts.append(offset)
                offset += len(elem) + 3
            drop = 0
            for idx, start in enumerate(starts):
                if start <= pos:
                    drop = idx
            elems.pop(drop)
            line = " · ".join(elems)
        return line

    def _related_names(self, html_text, item_id):
        idx = html_text.find("猜你喜欢")
        if idx < 0:
            return []
        seg = html_text[idx:idx + 30000]
        nxt = seg.find('<div class="module">', 10)
        if nxt > 0:
            seg = seg[:nxt]
        names = []
        for card in self._parse_cards(seg, "module-item"):
            if card.get("vod_id") == item_id:
                continue
            name = self._purify_element(card.get("vod_name") or "")
            if not name:
                continue
            if COUNT_RE.search(name):
                continue
            if name in names:
                continue
            names.append(name)
            if len(names) >= 6:
                break
        return names

    def _detail(self, video_id):
        item_id = str(video_id or "").strip()
        if not item_id:
            raise ValueError("empty video id")
        code, html_text = self._fetch_full(item_id)
        if code == 404:
            raise ValueError("未找到该视频")
        if not html_text:
            raise RuntimeError("详情请求失败")
        h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_text, re.I)
        title = self._strip(h1.group(1)) if h1 else ""
        cat_name = ""
        tm = re.search(r"<title>([\s\S]*?)</title>", html_text, re.I)
        raw_t = self._strip(tm.group(1)) if tm else ""
        if not title:
            mm = re.search(r"《([^》]+)》", raw_t)
            title = mm.group(1) if mm else raw_t.split("在线观看")[0].strip()
        if raw_t:
            segments = [seg.strip() for seg in raw_t.split("-")]
            if len(segments) >= 3 and "韩小圈" in segments[-1]:
                candidate = segments[-2]
                known_names = [name for _, name in self.CLASSES]
                if candidate in known_names:
                    cat_name = candidate
        if not title:
            raise ValueError("未找到该视频")
        poster = ""
        lazy_tag = ""
        for im in self.IMG_RE.finditer(html_text):
            tokens = self._class_tokens(im.group(0))
            if "lazyload" in tokens or "lazy" in tokens:
                lazy_tag = im.group(0)
                break
        if lazy_tag:
            poster = self._attr(lazy_tag, "data-src") or self._attr(lazy_tag, "data-original") or self._attr(lazy_tag, "src") or ""
        else:
            for im in self.IMG_RE.finditer(html_text):
                s0 = self._attr(im.group(0), "data-src") or self._attr(im.group(0), "src") or ""
                if "/upload/vod/" in s0:
                    poster = s0
                    break
        body_text = re.sub(r"<[^>]+>", "", html_text)
        year = ""
        ym = re.search(r"上映[：:]\s*(\d{4})", body_text)
        if ym:
            year = ym.group(1)
        summary = self._slice_between(body_text, "剧情：", ["简介：", "猜你喜欢", "分享到", "立即播放", "播放列表", "云播资源", "快播资源", "第01集", "线路"])
        if len(summary) > 600:
            summary = summary[:600]
        if not summary:
            im2 = re.search(r'<div[^>]*class="[^"]*module-info-introduction-content[^"]*"[^>]*>([\s\S]*?)</div>', html_text, re.I)
            if im2:
                summary = self._strip(im2.group(1))[:600]
        if not summary:
            summary = self._slice_between(body_text, "简介：", ["猜你喜欢", "分享到"])[:600]
        tabs = []
        for am in self.A_RE.finditer(html_text):
            href = am.group(1) or ""
            if href.startswith("#playlist"):
                name = re.sub(r"\s*\(\d+\)\s*$", "", self._strip(am.group(3)))
                target = href[1:]
                if name and target:
                    tabs.append((name, target))
        froms = []
        play_urls = []

        def collect(segment):
            eps = []
            for am in self.A_RE.finditer(segment):
                href = (am.group(1) or "").strip()
                name = self._attr(am.group(0), "title") or self._strip(am.group(3))
                if href and name:
                    clean_name = name.replace("$", "").replace("#", "").strip() or ("第" + str(len(eps) + 1) + "集")
                    eps.append(clean_name + "$" + json.dumps({"playUrl": href}, ensure_ascii=False))
            return eps

        if tabs:
            for idx, (tname, target) in enumerate(tabs):
                pos = html_text.find('id="' + target + '"')
                if pos < 0:
                    continue
                nxt = html_text.find('id="playlist', pos + 10)
                segment = html_text[pos:nxt if nxt > pos else len(html_text)]
                eps = collect(segment)
                if eps:
                    froms.append(tname)
                    play_urls.append("#".join(eps))
        if not froms:
            positions = [m.start() for m in re.finditer(r'<div[^>]+id=["\']playlist', html_text, re.I)]
            made = 0
            for idx, pos in enumerate(positions):
                end = positions[idx + 1] if idx + 1 < len(positions) else len(html_text)
                eps = collect(html_text[pos:end])
                if eps:
                    made += 1
                    froms.append("线路" + str(made))
                    play_urls.append("#".join(eps))
        if not froms:
            raise RuntimeError("该视频暂无可播放线路")
        pic = self._abs(poster) if poster else ""
        cached = self.meta_cache.get(item_id) or {}
        remarks = cached.get("remarks") or ""
        related_names = self._related_names(html_text, item_id)
        body = self._clean_real_intro(summary)
        if not body:
            body = self._structured_body(title, cat_name, item_id, related_names)
        lines = self._brand_block()
        if body:
            lines.append(body)
        vod = {
            "vod_id": item_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": format_remarks("蝴蝶影视", remarks),
            "vod_year": year,
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": "\n".join(lines),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": 0.7},
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {"list": [], "msg": str(e)}
        merged = []
        for response in responses:
            merged.extend(response.get("list", []))
        result = dict(responses[0])
        result["list"] = merged
        return result

    def _direct_result(self, url):
        path = urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "playUrl": "", "url": url, "header": {"User-Agent": self.UA}}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_path = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_path = str(data.get("playUrl") or "").strip()
        except Exception:
            pass
        if not play_path:
            play_path = str(id or "").strip()
        play_url = play_path if play_path.startswith("http") else self.host + "/" + play_path.lstrip("/")
        html_text = self._fetch(play_path)
        if html_text:
            now = re.search(r"var\s+now\s*=\s*['\"]([^'\"]+)['\"]", html_text)
            if now and now.group(1):
                return self._direct_result(now.group(1))
            pa = re.search(r"player_aaaa\s*=\s*(\{[^}]+\})", html_text)
            if pa:
                pj = None
                try:
                    pj = json.loads(pa.group(1))
                except Exception:
                    pj = None
                if pj and pj.get("url"):
                    u = str(pj["url"])
                    path = urlsplit(u).path.lower()
                    if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
                        return self._direct_result(u)
                    if u.startswith("http") and not path.endswith((".html", ".htm")):
                        return self._direct_result(u)
        return {"parse": 1, "playUrl": "", "url": play_url, "header": {"User-Agent": self.UA, "Referer": self.host + "/"}}

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".ts"))

    def manualVideoCheck(self):
        return False

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

    def destroy(self):
        self.meta_cache = {}
        self.options = {}
        return None

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
