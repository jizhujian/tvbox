# 魔法影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import gzip
import zlib
import time
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 20
COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)|解析汇聚")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "魔法影视"
        self.siteUrl = "http://l98.cn"
        self.cmsApi = "https://api.wsyzy.net/api.php/provide/vod"
        self.mfSalt = "mfys-api-guard-v1"
        self.mfClient = "web"
        self.referer = "http://l98.cn/"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        self.options = {}
        self.classes = [
            ("6,7,8,9,10,11,12", "电影"),
            ("13,14,15,16,17,18,23", "电视剧"),
            ("25,26,27,28", "综艺"),
            ("29,30,31,44,45", "动漫"),
            ("39", "动画片"),
            ("54,64,65,66,67,68,69,73", "短剧"),
            ("62", "4K电影"),
            ("70", "邵氏电影"),
            ("71", "Netflix电影"),
            ("72", "Netflix剧集")
        ]
        self.searchSources = [
            "tvbox-py://source-616fbcbf9e",
            "tvbox-py://wencai",
            "tvbox-py://source-4eb17c91b4",
            "tvbox-py://source-0ad659640c",
            "tvbox-py://source-cb4888cc81",
            "tvbox-py://source-90e25e2716"
        ]
        self.adRe = re.compile(r"(访问新站|请访问|新站|广告|公告)")

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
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
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _decode_body(self, resp):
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
        return raw

    def _fetch(self, url, headers=None, data=None):
        h = {"User-Agent": self._ua, "Accept-Encoding": "gzip, deflate"}
        if headers:
            h.update(headers)
        options = {"headers": h, "timeout": TIMEOUT_MS, "buffer": 3, "cookie": True}
        if data is not None:
            options["method"] = "POST"
            options["body"] = list(data)
        try:
            resp = self.net.req(url, options)
        except Exception:
            return ""
        if resp.get("error"):
            return ""
        if int(resp.get("code") or 0) != 200:
            return ""
        return self._decode_body(resp).decode("utf-8", errors="ignore")

    def _fetch_json(self, url, headers=None, data=None):
        for attempt in range(2):
            text = self._fetch(url, headers=headers, data=data)
            if not text:
                continue
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    return parsed
            except Exception:
                pass
        return {}

    def _mf_sign(self, method, path, ts):
        s = self.mfSalt + "|" + str(method).upper() + "|" + path + "|" + str(ts)
        h = 2166136261
        for ch in s:
            h ^= ord(ch)
            h = (h * 16777619) & 0xFFFFFFFF
        if h == 0:
            return "0"
        digits = "0123456789abcdefghijklmnopqrstuvwxyz"
        out = ""
        n = h
        while n > 0:
            out = digits[n % 36] + out
            n //= 36
        return out

    def _api_signed(self, method, path_qs, body_obj=None):
        qpos = path_qs.find("?")
        pathname = path_qs[:qpos] if qpos >= 0 else path_qs
        ts = int(time.time() * 1000)
        headers = {
            "User-Agent": self._ua,
            "Referer": self.referer,
            "Accept": "application/json, text/plain, */*",
            "X-MF-TS": str(ts),
            "X-MF-Sign": self._mf_sign(method, pathname, ts),
            "X-MF-Client": self.mfClient
        }
        if method == "GET":
            return self._fetch_json(self.siteUrl + path_qs, headers=headers)
        headers["Content-Type"] = "application/json"
        data = json.dumps(body_obj or {}).encode("utf-8")
        return self._fetch_json(self.siteUrl + path_qs, headers=headers, data=data)

    def _cms_query(self, params):
        qs = urllib.parse.urlencode(params, quote_via=quote)
        return self._fetch_json(self.cmsApi + "/?" + qs, headers={"Referer": self.referer})

    def _pic_fix(self, u):
        s = str(u or "")
        if s.startswith("//"):
            return "https:" + s
        return s

    def _card(self, v, api, ratio):
        if not isinstance(v, dict):
            return None
        vid = str(v.get("vod_id")) if v.get("vod_id") is not None else ""
        title = str(v.get("vod_name") or "")
        if not vid or not title:
            return None
        return {
            "vod_id": (api + "|" + vid) if api else vid,
            "vod_name": title,
            "vod_pic": self._pic_fix(v.get("vod_pic") or ""),
            "vod_remarks": format_remarks(self.brandName, v.get("vod_remarks") or ""),
            "style": {"type": "rect", "ratio": ratio}
        }

    def _cards(self, data, api, ratio):
        out = []
        if isinstance(data, dict) and isinstance(data.get("list"), list):
            for row in data["list"]:
                card = self._card(row, api, ratio)
                if card:
                    out.append(card)
        return out

    def homeContent(self, filter):
        classes = []
        for cid, name in self.classes:
            classes.append({"type_id": cid, "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        data = self._cms_query({"ac": "detail", "pg": 1})
        return {"list": self._cards(data, "", 0.7)}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _listing(self, data, page, api, ratio):
        cards = self._cards(data, api, ratio)
        if not cards:
            return self._empty(page)
        try:
            pagecount = int(data.get("pagecount") or 0)
        except Exception:
            pagecount = 0
        try:
            total = int(data.get("total") or 0)
        except Exception:
            total = 0
        if pagecount < page:
            pagecount = page
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        data = self._cms_query({"ac": "detail", "t": str(tid or ""), "pg": page})
        return self._listing(data, page, "", 0.7)

    def _search_one(self, api, kw, page):
        for attempt in range(2):
            j = self._api_signed("POST", "/api/search", {"api": api, "keyword": kw, "page": page})
            data = j.get("data") if isinstance(j, dict) else None
            if isinstance(data, list) and data:
                return data
        return []

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        kw = str(key or "").strip()
        if not kw:
            return self._empty(page)
        seen = set()
        merged = []
        for api in self.searchSources:
            data = self._search_one(api, kw, page)
            for v in data:
                if not isinstance(v, dict):
                    continue
                name = str(v.get("vod_name") or "").strip()
                raw_vid = str(v.get("vod_id")) if v.get("vod_id") is not None else ""
                if not raw_vid or not name:
                    continue
                if kw not in name:
                    continue
                if self.adRe.search(name):
                    continue
                dedupe = name + "|" + raw_vid.split("|")[-1]
                if dedupe in seen:
                    continue
                seen.add(dedupe)
                merged.append((0 if name == kw else 1, v, api))
        merged.sort(key=lambda x: x[0])
        items = []
        for _, v, api in merged:
            card = self._card(v, api, 0.71)
            if card:
                items.append(card)
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _strip_html(self, text):
        t = str(text or "")
        t = re.sub(r"<[^>]+>", "", t)
        t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
        return t.strip()

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _clean_intro(self, raw):
        lines = []
        for line in str(raw or "").splitlines():
            t = re.sub(r"\s+", " ", line).strip()
            if not t:
                continue
            if "导演" in t:
                continue
            if COUNT_RE.search(t):
                continue
            lines.append(t)
        body = re.sub(r"\s+", " ", " ".join(lines)).strip()
        if not body:
            return ""
        if "导演" in body or COUNT_RE.search(body):
            return ""
        return body

    def _structured_body(self, parts):
        clean = []
        for p in parts:
            t = self._summary_field(p)
            if t:
                clean.append(t)
        body = " · ".join(clean)
        while body and ("导演" in body or COUNT_RE.search(body)):
            segs = body.split(" · ")
            kept = [s for s in segs if "导演" not in s and not COUNT_RE.search(s)]
            if len(kept) == len(segs):
                break
            body = " · ".join(kept)
        if "导演" in body or COUNT_RE.search(body):
            return ""
        return body

    def _content(self, intro_raw, parts):
        lines = self._brand_block()
        body = self._clean_intro(intro_raw)
        if not body:
            body = self._structured_body(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail(self, video_id):
        raw = str(video_id or "").strip()
        if not raw:
            raise ValueError("未找到该视频")
        api = ""
        vid = raw
        cut = raw.find("|")
        if cut >= 0:
            api = raw[:cut]
            vid = raw[cut + 1:]
        v = None
        if api:
            last_msg = ""
            for attempt in range(2):
                if v:
                    break
                j = self._api_signed("POST", "/api/detail", {"api": api, "ids": vid})
                d = j.get("data") if isinstance(j, dict) else None
                if isinstance(d, dict) and d.get("vod_name"):
                    v = d
                elif isinstance(j, dict) and j.get("message"):
                    last_msg = str(j.get("message"))
            if not v:
                raise RuntimeError("魔法影视签名详情接口异常：%s" % (last_msg[:120] if last_msg else "无数据"))
        else:
            data = self._cms_query({"ac": "detail", "ids": vid})
            lst = data.get("list") if isinstance(data, dict) else None
            if not isinstance(lst, list):
                raise RuntimeError("魔法影视 CMS 详情接口异常")
            if not lst:
                raise ValueError("未找到该视频")
            v = lst[0]
        if not str(v.get("vod_name") or ""):
            raise RuntimeError("魔法影视详情无标题，接口异常")
        is4k = (not api) and v.get("type_id") is not None and str(v.get("type_id")) == "62"
        froms = str(v.get("vod_play_from") or "").split("$$$")
        groups = str(v.get("vod_play_url") or "").split("$$$")
        play_from = []
        play_url = []
        for si, group in enumerate(groups):
            if not group:
                continue
            sname = froms[si] if si < len(froms) and froms[si] else ("线路%s" % (si + 1))
            parts = []
            for ei, seg in enumerate(group.split("#")):
                if not seg:
                    continue
                di = seg.find("$")
                if di >= 0:
                    ename = seg[:di]
                    eurl = seg[di + 1:]
                else:
                    ename = str(ei + 1)
                    eurl = seg
                if not eurl:
                    continue
                ename = ename.replace("$", "").replace("#", "").strip() or str(ei + 1)
                value = json.dumps({"u": eurl, "k4": 1 if is4k else 0}, separators=(",", ":"))
                parts.append("%s$%s" % (ename, value))
            if parts:
                play_from.append(sname)
                play_url.append("#".join(parts))
        if not play_from:
            raise RuntimeError("魔法影视详情无播放线路，接口异常")
        syn = self._strip_html(v.get("vod_blurb") or v.get("vod_content") or "")
        cls = str(v.get("type_name") or v.get("vod_class") or "")
        parts = ["标题：%s" % str(v.get("vod_name") or "")]
        if cls:
            parts.append("分类：%s" % cls)
        froms_clean = [f for f in froms if f]
        if froms_clean:
            parts.append("片源：%s" % " / ".join(froms_clean))
        parts.append("编号：%s" % vid)
        poster = self._pic_fix(v.get("vod_pic") or "")
        vod = {
            "vod_id": raw,
            "vod_name": str(v.get("vod_name") or ""),
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_year": str(v.get("vod_year") or ""),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, v.get("vod_remarks") or ""),
            "vod_content": self._content(syn, parts),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": cls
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

    def _probe_head(self, url):
        headers = {
            "User-Agent": self._ua,
            "Referer": self.referer,
            "Accept-Encoding": "identity",
            "Range": "bytes=0-65535"
        }
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3, "cookie": True})
        except Exception:
            return b""
        if resp.get("error"):
            return b""
        if int(resp.get("code") or 0) not in (200, 206):
            return b""
        return self._decode_body(resp)[:65536]

    def _play_result(self, url, headers, proven_mp4=False):
        path = urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "url": url, "header": headers}
        if not proven_mp4 and not path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".avi", ".mov", ".m4v", ".mpd")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        url = text
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    url = str(parsed.get("u") or "")
            except Exception:
                url = text
        else:
            di = url.find("$")
            if di >= 0 and "://" not in url[:di]:
                url = url[di + 1:]
        full = url
        if full.startswith("/"):
            full = self.siteUrl + full
        headers = {"User-Agent": self._ua, "Referer": self.referer}
        if not full.startswith("http"):
            return {"parse": 0, "url": full, "header": headers, "msg": "播放地址无效"}
        path = urlsplit(full).path.lower()
        if path.endswith(".m3u8"):
            return self._play_result(full, headers)
        if re.search(r"\.(mp4|flv|mkv|avi|ts|mov|m4v)$", path):
            return self._play_result(full, headers)
        head = self._probe_head(full)
        if head:
            text_head = head.decode("utf-8", errors="ignore")
            stripped = text_head.lstrip()
            if stripped.startswith("#EXTM3U"):
                for line in stripped.split("\n"):
                    t = line.strip()
                    if t and not t.startswith("#"):
                        if t.startswith("http") or t.startswith("/"):
                            return self._play_result(full, headers)
                        return {"parse": 0, "url": "", "header": headers, "msg": "播放列表分片为相对地址，无法直连"}
                return {"parse": 0, "url": "", "header": headers, "msg": "播放列表为空"}
            if b"ftyp" in head[:32]:
                token = full.rstrip("/").split("/")[-1]
                j = self._api_signed("GET", "/api/tvbox/resolve/" + token, None)
                real = str(j.get("url") or "") if isinstance(j, dict) else ""
                if real:
                    if real.startswith("/"):
                        real = self.siteUrl + real
                    return self._play_result(real, headers)
                return self._play_result(full, headers, proven_mp4=True)
        return self._play_result(full, headers)

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
