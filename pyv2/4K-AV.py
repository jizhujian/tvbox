# 4K-AV FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
import html as html_lib
import json
import re
import gzip
import zlib
import urllib.parse

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    DEFAULT_HOST = "https://4k-av.com"
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    CLASSES = [
        ("home", "4K精选"),
        ("tv", "电视剧"),
        ("movie", "电影"),
        ("tag_guocanju", "国产剧"),
        ("tag_hanju", "韩剧"),
        ("tag_dongzuo", "动作"),
        ("tag_juqing", "剧情"),
        ("tag_kehuan", "科幻"),
        ("tag_xiju", "喜剧"),
        ("tag_kongbu", "恐怖"),
        ("tag_zhanzheng", "战争"),
        ("tag_maoxian", "冒险"),
        ("tag_donghua", "动画"),
        ("tag_fanzui", "犯罪"),
        ("tag_jilupian", "纪录片"),
    ]
    TAG_MAP = {
        "home": "/",
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
        "tv": "/tv/",
        "movie": "/movie/",
        "tag_guocanju": "/tag/%E5%89%A7%E6%83%85/",
        "tag_hanju": "/tag/%E9%9F%A9%E5%89%A7/",
        "tag_dongzuo": "/tag/%E5%8A%A8%E4%BD%9C/",
        "tag_juqing": "/tag/%E5%89%A7%E6%83%85/",
        "tag_kehuan": "/tag/%E7%A7%91%E5%B9%BB/",
        "tag_xiju": "/tag/%E5%96%9C%E5%89%A7/",
        "tag_kongbu": "/tag/%E6%81%90%E6%80%96/",
        "tag_zhanzheng": "/tag/%E6%88%98%E4%BA%89/",
        "tag_maoxian": "/tag/%E5%86%92%E9%99%A9/",
        "tag_donghua": "/tag/%E5%8A%A8%E7%94%BB/",
        "tag_fanzui": "/tag/%E7%8A%AF%E7%BD%AA/",
        "tag_jilupian": "/tag/%E7%BA%AA%E5%BD%95%E7%89%87/",
    }
    LINK_RE = re.compile(r'<a[^>]*href=["\']((?:/tv/|/movie/)[^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)
    A_TAG_RE = re.compile(r'<a[^>]*href=["\']((?:/tv/|/movie/)[^"\']+)["\'][^>]*>', re.I)
    SCREENSHOT_RE = re.compile(r'<div[^>]*class=["\'][^"\']*screenshot[^"\']*["\'][^>]*>([\s\S]*?)</div>', re.I)
    ALL_LINK_RE = re.compile(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)
    IMG_PATTERNS = [
        re.compile(r'data-src=["\']([^"\']+)["\']', re.I),
        re.compile(r'data-original=["\']([^"\']+)["\']', re.I),
        re.compile(r'data-lazy=["\']([^"\']+)["\']', re.I),
        re.compile(r'<img[^>]*src=["\']([^"\']+)["\']', re.I),
        re.compile(r'background(?:-image)?:\s*url\(["\']?([^"\'()]+)["\']?\)', re.I),
    ]

    def __init__(self):
        super(Spider, self).__init__()
        self.host = self.DEFAULT_HOST
        self.siteUrl = self.DEFAULT_HOST
        self.pageSize = 20
        self.options = {}

    def init(self, extend=""):
        self.host = self.DEFAULT_HOST
        if isinstance(extend, dict):
            self.options = extend
        elif isinstance(extend, str) and extend.strip():
            text = extend.strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.host = host.rstrip("/")
        self.siteUrl = self.host
        return None

    def _fetch(self, url):
        if not url.startswith("http"):
            url = self.host + ("" if url.startswith("/") else "/") + url
        headers = {
            "User-Agent": self.UA,
            "Referer": self.host + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
        }
        for _ in range(2):
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                continue
            if resp.get("error"):
                continue
            if not 200 <= resp.get("code", 0) < 300:
                continue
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
            return raw.decode("utf-8", "replace") if raw else ""
        return ""
    def _clean(self, text):
        if not text:
            return ""
        t = re.sub(r"<[^>]+>", "", str(text))
        t = html_lib.unescape(t)
        return re.sub(r"[\r\n\t]+", " ", t).strip()

    def _extract_image(self, block_html, href):
        for pat in self.IMG_PATTERNS:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            m = pat.search(block_html or "")
            if m:
                img = m.group(1).strip()
                if img and not img.startswith("data:image"):
                    if img.startswith("//"):
                        return "https:" + img
                    if img.startswith("/"):
                        return self.host + img
                    return img
        if href and (href.startswith("/tv/") or href.startswith("/movie/")):
            return self.host + href.rstrip("/") + "/poster_nail.jpg"
        return ""

    def _slug_name(self, href):
        slug = href.rstrip("/").split("/")[-1]
        parts = slug.split("-")
        return "-".join(parts[1:]) if len(parts) > 1 else slug

    def _parse_cards(self, html_text):
        cards = {}
        order = []
        idx = html_text.find('id="recomm"')
        scope = html_text[idx:] if idx >= 0 else html_text
        for m in self.LINK_RE.finditer(scope):
            full = m.group(0)
            href, inner = m.group(1), m.group(2)
            if href in ("/tv/", "/movie/", "/av/") or re.search(r"page-\d+\.html", href):
                continue
            if href not in cards:
                cards[href] = {"vod_id": href, "vod_name": "", "vod_pic": "", "vod_remarks": "蝴蝶影视 | 4K超清"}
                order.append(href)
            card = cards[href]
            pic = self._extract_image(inner, href)
            if pic and not card["vod_pic"]:
                card["vod_pic"] = pic
            tm = re.search(r'<img[^>]*alt=["\']([^"\']+)["\']', inner, re.I)
            if not tm:
                tm = self.A_TAG_RE.search(full)
                tm = re.search(r'title=["\']([^"\']+)["\']', full, re.I) if tm else None
            if tm and not card["vod_name"]:
                cand = self._clean(tm.group(1))
                cand = re.sub(r"\s*(?:电影海报|电视剧海报|海报)$", "", cand).strip()
                if cand:
                    card["vod_name"] = cand
            if not card["vod_name"]:
                h2 = re.search(r"<h2[^>]*>([\s\S]*?)</h2>", inner, re.I)
                if h2:
                    card["vod_name"] = self._clean(h2.group(1))
        items = []
        for href in order:
            card = cards[href]
            if not card["vod_name"]:
                card["vod_name"] = self._slug_name(href)
            if not card["vod_pic"]:
                card["vod_pic"] = self.host + href.rstrip("/") + "/poster_nail.jpg"
            items.append(card)
        return items

    def _core_slug(self, vod_id):
        slug = vod_id.rstrip("/").split("/")[-1]
        raw = re.sub(r"^\d+-", "", slug)
        core = re.sub(r"-(?:s\d+)?(?:e\d+|ep\d+|p\d+).*$", "", raw, flags=re.I)
        return core.strip("-")

    def _extract_episodes(self, html_text, vod_id):
        core = self._core_slug(vod_id)
        eps = {}
        order = []
        for block in self.SCREENSHOT_RE.findall(html_text):
            hm = re.search(r'href=["\']([^"\']+)["\']', block, re.I)
            if not hm:
                continue
            href = hm.group(1).strip()
            if not href.startswith("/tv/"):
                continue
            target_slug = href.rstrip("/").split("/")[-1]
            if core and core not in target_slug:
                continue
            tm = re.search(r'title=["\']([^"\']+)["\']', block, re.I) or re.search(r'alt=["\']([^"\']+)["\']', block, re.I)
            raw_title = self._clean(tm.group(1)) if tm else ""
            em = re.search(r'<span[^>]*class=["\'][^"\']*stitle["\'][^>]*>([\s\S]*?)</span>', block, re.I) or re.search(r"<span[^>]*>([\s\S]*?)</span>", block, re.I)
            raw_tag = self._clean(em.group(1)) if em else ""
            ep_num = 0
            mm = re.search(r"ep(\d+)", target_slug, re.I)
            if mm:
                ep_num = int(mm.group(1))
            else:
                mt = re.search(r"(\d+)", raw_tag)
                if mt:
                    ep_num = int(mt.group(1))
            sub_title = ""
            if raw_title:
                sub_clean = re.sub(r"^.*?第\s*\d+\s*集\s*", "", raw_title).strip()
                if sub_clean and sub_clean != raw_title:
                    sub_title = sub_clean
            label = ("第" + str(ep_num).zfill(2) + "集") if ep_num > 0 else (raw_tag or "正片")
            if sub_title:
                label += " · " + sub_title
            label = label.replace("$", "").replace("#", "")
            if href not in eps:
                eps[href] = {"order": ep_num, "label": label, "href": href}
                order.append(href)
        if not eps:
            for m in self.ALL_LINK_RE.finditer(html_text):
                href = m.group(1).strip()
                if not href.startswith("/tv/") or href in ("/tv/", "/tv/page-1.html") or "page-" in href:
                    continue
                target_slug = href.rstrip("/").split("/")[-1]
                if core and core in target_slug:
                    ep_num = 0
                    mm = re.search(r"ep(\d+)", target_slug, re.I)
                    if mm:
                        ep_num = int(mm.group(1))
                    label = ("第" + str(ep_num).zfill(2) + "集") if ep_num > 0 else "正片"
                    if href not in eps:
                        eps[href] = {"order": ep_num, "label": label, "href": href}
                        order.append(href)
        if vod_id not in eps:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            slug = vod_id.rstrip("/").split("/")[-1]
            ms = re.search(r"(?:s(\d+))?e(?:p)?(\d+)", slug, re.I)
            self_order = int(ms.group(2)) if ms else 1
            eps[vod_id] = {"order": self_order, "label": "第" + str(self_order).zfill(2) + "集", "href": vod_id}
            order.insert(0, vod_id)
        return sorted(eps.values(), key=lambda x: x["order"])

    def _extract_recommendations(self, html_text, vod_id):
        recs = []
        seen = {vod_id, vod_id.rstrip("/")}
        scope = ""
        sb = re.search(r'<div[^>]+id=["\']MainContent_sidebar["\'][^>]*>([\s\S]*?)(?:<div id="copyright"|</div>\s*</div>\s*</div>)', html_text, re.I)
        if sb:
            scope = sb.group(1)
        else:
            ul = re.search(r'<ul[^>]+id=["\']recommlist["\'][^>]*>([\s\S]*?)</ul>', html_text, re.I)
            if ul:
                scope = ul.group(1)
        if not scope:
            return recs
        blocks = re.findall(r'<div[^>]+class=["\']RTMitem["\'][^>]*>([\s\S]*?)</div>\s*</li>', scope, re.I)
        if not blocks:
            blocks = re.findall(r'<div[^>]+class=["\']RTMitem["\'][^>]*>([\s\S]*?)</div>\s*</div>', scope, re.I)
        idx = 1
        for block in blocks:
            tm = re.search(r'<div[^>]+class=["\']title["\'][^>]*>[\s\S]*?<a[^>]+href=["\']([^"\']+)["\'][^>]*>[\s\S]*?<h2[^>]*>([\s\S]*?)</h2>', block, re.I)
            if not tm:
                tm = re.search(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*title=["\']([^"\']+)["\']', block, re.I)
            if not tm:
                continue
            href = tm.group(1).strip()
            raw_title = self._clean(tm.group(2))
            if href in seen or not raw_title:
                continue
            tag_m = re.search(r'<div[^>]+class=["\']poster["\'][^>]*>[\s\S]*?<span[^>]*>([\s\S]*?)</span>', block, re.I)
            raw_tag = self._clean(tag_m.group(1)) if tag_m else ""
            clean_title = raw_title.replace("$", "_").replace("#", "_")
            if raw_tag:
                clean_title += " (" + raw_tag + ")"
            clean_title = clean_title[:24]
            recs.append({"name": "▶推荐" + str(idx).zfill(2) + " · " + clean_title, "href": href})
            seen.add(href)
            idx += 1
            if idx > 24:
                break
        return recs

    def homeContent(self, filter=False):
        return {"class": [{"type_id": cid, "type_name": name} for cid, name in self.CLASSES]}

    def homeVideoContent(self):
        html_text = self._fetch("/")
        return {"list": self._parse_cards(html_text)[:20]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        base_path = self.TAG_MAP.get(str(tid or "home"), "/tv/")
        if base_path == "/":
            url = self.host if page <= 1 else self.host + "/page-" + str(page) + ".html"
        else:
            clean_base = base_path.rstrip("/")
            url = (self.host + base_path) if page <= 1 else (self.host + clean_base + "/page-" + str(page) + ".html")
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return {"list": items, "page": page, "pagecount": page + 1 if items else 1, "limit": self.pageSize, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return {"list": [], "page": page, "pagecount": 1, "limit": self.pageSize, "total": 0}
        html_text = self._fetch(self.host + "/s?y=" + urllib.parse.quote(keyword, safe=""))
        items = self._parse_cards(html_text)
        return {"list": items, "page": page, "pagecount": 1, "limit": self.pageSize, "total": 0}

    def _banned(self, text):
        if "导演" in text:
            return True
        if "已为您解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个片段)", text):
            return True
        return False

    def _clean_desc(self, value):
        raw = str(value if value is not None else "")
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._clean(line)
            if text and not self._banned(text):
                kept.append(text)
        text = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if text == "暂无剧情介绍":
            return ""
        if self._banned(text):
            return ""
        return text

    def _summary_field(self, value):
        text = self._clean(value)
        text = text.replace("导演", "导·演")
        return re.sub(r"\s+", " ", text).strip()

    def _structured_body(self, parts):
        clean_parts = []
        for part in parts:
            text = self._summary_field(part)
            if text:
                clean_parts.append(text)
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            clean_parts = clean_parts[:-1]
        return ""

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.host,
            rule
        ]

    def _detail(self, video_id):
        vod_id = str(video_id or "").split("@@@")[0].strip()
        if not vod_id:
            raise ValueError("empty video id")
        url = vod_id if vod_id.startswith("http") else self.host + ("" if vod_id.startswith("/") else "/") + vod_id
        html_text = self._fetch(url)
        if not html_text:
            raise RuntimeError("详情请求失败")
        h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_text, re.I)
        vod_name = self._clean(h1.group(1)) if h1 else self._slug_name(vod_id)
        dm = re.search(r'<div[^>]*id=["\'](?:poster|cover|pic)["\'][^>]*>([\s\S]*?)</div>', html_text, re.I)
        vod_pic = self._extract_image(dm.group(1) if dm else html_text[:3000], vod_id)
        if not vod_pic:
            vod_pic = self.host + vod_id.rstrip("/") + "/poster_nail.jpg"
        desc_m = re.search(r'<meta[^>]*name=["\']description["\'][^>]*content=["\']([^"\']+)["\']', html_text, re.I)
        desc = self._clean_desc(desc_m.group(1) if desc_m else "")
        episodes = self._extract_episodes(html_text, vod_id)
        recs = self._extract_recommendations(html_text, vod_id)
        froms = []
        play_urls = []
        if episodes:
            froms.append("4K专线")
            play_urls.append("#".join(ep["label"] + "$" + json.dumps({"playPath": ep["href"]}, ensure_ascii=False) for ep in episodes))
        if recs:
            froms.append("相关推荐")
            play_urls.append("#".join(rec["name"] + "$" + json.dumps({"playPath": rec["href"]}, ensure_ascii=False) for rec in recs))
        lines = self._brand_block()
        if desc:
            lines.append(desc)
        else:
            parts = ["标题：%s" % vod_name]
            parts.append("分类：超清4K")
            parts.append("片源：4K专线")
            parts.append("编号：%s" % vod_id)
            rec_names = []
            for rec in recs[:6]:
                name = re.sub(r"^▶推荐\d+\s*·\s*", "", rec["name"])
                name = re.sub(r"\s*\([^)]*\)$", "", name).strip()
                if name:
                    rec_names.append(name)
            if rec_names:
                parts.append("相关推荐：%s" % "、".join(rec_names))
            body = self._structured_body(parts)
            if body:
                lines.append(body)
        remark_meta = ("全" + str(len(episodes)) + "集") if len(episodes) > 1 else "4K超清"
        vod = {
            "vod_id": vod_id,
            "vod_name": vod_name,
            "vod_pic": vod_pic,
            "vod_bg": vod_pic,
            "vod_background": vod_pic,
            "vod_banner": vod_pic,
            "vod_remarks": format_remarks("蝴蝶影视", remark_meta),
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": "\n".join(lines),
            "vod_class": "超清4K",
        }
        if froms:
            vod["vod_play_from"] = "$$$".join(froms)
            vod["vod_play_url"] = "$$$".join(play_urls)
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

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if "@@@" in raw:
            raw = raw.split("@@@")[0].strip()
        play_path = raw
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                play_path = str(data.get("playPath") or "").strip()
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
        except Exception:
            pass
        target = play_path if play_path.startswith("http") else self.host + ("" if play_path.startswith("/") else "/") + play_path
        headers = {"User-Agent": self.UA, "Referer": target}
        html_text = self._fetch(target)
        play_url = ""
        sm = re.search(r'<source[^>]*src=["\']([^"\']+\.m3u8)["\']', html_text, re.I)
        if sm:
            play_url = sm.group(1).strip()
        else:
            mm = re.search(r'["\'](https?://[^"\']+\.m3u8)["\']', html_text, re.I)
            if mm:
                play_url = mm.group(1).strip()
        if play_url.startswith("/"):
            play_url = self.host + play_url
        if not play_url:
            play_url = target
        result = {"parse": 0, "playUrl": "", "url": play_url, "header": headers}
        low = play_url.lower()
        if ".m3u8" not in low and ".mp4" not in low and ".flv" not in low and ".ts" not in low:
            result["format"] = "hls"
        return result

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
