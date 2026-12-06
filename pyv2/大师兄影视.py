# 大师兄影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import base64
import gzip
import zlib
import urllib.parse
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 24


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "大师兄影视"
        self.siteUrl = "http://www.dsxys8.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        self.posterRatio = 1.78
        self.cfSigns = [
            "just a moment",
            "checking your browser",
            "attention required! | cloudflare"
        ]
        self.mediaExts = [
            ".m3u8",
            ".mp4",
            ".mkv",
            ".flv",
            ".ts",
            ".webm"
        ]
        self.classes = [
            ("1", "电影", [
                ("1", "全部"),
                ("5", "动作片"),
                ("6", "喜剧片"),
                ("7", "爱情片"),
                ("8", "科幻片"),
                ("9", "恐怖片"),
                ("10", "剧情片"),
                ("11", "战争片"),
                ("22", "纪录片"),
                ("33", "动画片")
            ]),
            ("2", "连续剧", [
                ("2", "全部"),
                ("12", "国产剧"),
                ("13", "香港剧"),
                ("14", "台湾剧"),
                ("15", "日本剧"),
                ("16", "韩国剧"),
                ("17", "欧美剧"),
                ("18", "海外剧"),
                ("19", "泰国剧")
            ]),
            ("3", "综艺", [
                ("3", "全部"),
                ("23", "内地综艺"),
                ("24", "港台综艺"),
                ("25", "日韩综艺"),
                ("26", "欧美综艺")
            ]),
            ("4", "动漫", [
                ("4", "全部"),
                ("28", "国产动漫"),
                ("29", "港台动漫"),
                ("30", "日韩动漫"),
                ("31", "欧美动漫"),
                ("32", "海外动漫")
            ]),
            ("27", "短剧", None),
            ("20", "理论片", None)
        ]
        self.listRe = re.compile(r'<a\b([^>]*href=["\']([^"\']*/detail[-/][^"\']+)["\'][^>]*)>([\s\S]*?)</a>', re.I)
        self.playRe = re.compile(r'<a\b([^>]*href=["\']([^"\']*/play[-/][^"\']+)["\'][^>]*)>([\s\S]*?)</a>', re.I)
        self.countRe = re.compile(r"共\s*\d+\s*(集|首|部|个|条|话|片段)")

    def init(self, extend=""):
        if isinstance(extend, str) and extend.strip().startswith("http"):
            self.siteUrl = self._norm_host(extend)
        else:
            self.siteUrl = "http://www.dsxys8.com"
        return None

    def _norm_host(self, h):
        host = str(h).strip().rstrip("/")
        if host.startswith("https://"):
            host = "http://" + host[8:]
        return host

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _unescape(self, value):
        text = str(value or "")
        text = re.sub(r"&nbsp;", " ", text, flags=re.I)
        text = re.sub(r"&quot;", '"', text, flags=re.I)
        text = re.sub(r"&#0?39;|&apos;", "'", text, flags=re.I)
        text = re.sub(r"&lt;", "<", text, flags=re.I)
        text = re.sub(r"&gt;", ">", text, flags=re.I)
        text = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))) if int(m.group(1)) < 0x110000 else m.group(0), text)
        text = re.sub(r"&amp;", "&", text, flags=re.I)
        return text

    def _clean(self, value):
        if value is None:
            return ""
        text = self._unescape(str(value))
        text = re.sub(r"<script\b[^>]*>[\s\S]*?</script>", " ", text, flags=re.I)
        text = re.sub(r"<style\b[^>]*>[\s\S]*?</style>", " ", text, flags=re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text.strip(" /|")

    def _origin(self, url):
        m = re.match(r"^(https?://[^/]+)", str(url or ""), re.I)
        return m.group(1) if m else ""

    def _absolute(self, url, base):
        if not url:
            return ""
        value = self._unescape(str(url)).replace("\\/", "/").strip()
        if not value:
            return ""
        if value.startswith("//"):
            return "http:" + value
        if re.match(r"^https?://", value, re.I):
            return value
        origin = self._origin(base)
        if value.startswith("/"):
            return origin + value
        b = str(base or "")
        cut = b.rfind("/")
        directory = b[:cut + 1] if cut >= 0 else origin + "/"
        return directory + value

    def _path_of(self, url):
        v = str(url or "")
        m = re.match(r"^https?://[^/]+(/[^?#]*)", v, re.I)
        if m:
            return m.group(1)
        cut = len(v)
        for ch in ("?", "#"):
            idx = v.find(ch)
            if idx >= 0:
                cut = min(cut, idx)
        return v[:cut]

    def _fetch(self, url, referer=""):
        target = str(url or "")
        if not target:
            return ""
        if target.startswith("https://www.dsxys8.com"):
            target = "http://www.dsxys8.com" + target[22:]
        headers = {
            "User-Agent": self._ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache"
        }
        if referer:
            headers["Referer"] = referer
        for attempt in range(2):
            try:
                resp = self.net.req(target, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                if attempt == 0:
                    try:
                        self.net.sleep(500)
                    except Exception:
                        pass
                    continue
                return ""
            if resp.get("error"):
                if attempt == 0:
                    try:
                        self.net.sleep(500)
                    except Exception:
                        pass
                    continue
                return ""
            if not 200 <= resp.get("code", 0) < 300:
                if attempt == 0:
                    try:
                        self.net.sleep(500)
                    except Exception:
                        pass
                    continue
                return ""
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            decode_failed = False
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    decode_failed = True
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        decode_failed = True
            if decode_failed:
                if attempt == 0:
                    continue
                return ""
            text = raw.decode("utf-8", "replace") if raw else ""
            lower = text[:100000].lower()
            if any(s in lower for s in self.cfSigns):
                return ""
            return text
        return ""

    def _attr(self, attrs, name):
        m = re.search(r"\b" + name + r"\s*=\s*[\"']([^\"']*)", str(attrs or ""), re.I)
        return self._unescape(m.group(1)).strip() if m else ""

    def _parse_list(self, source, page_url):
        records = []
        seen = set()
        for m in self.listRe.finditer(str(source or "")):
            attrs, href, body = m.group(1), m.group(2), m.group(3)
            absolute = self._absolute(href, page_url)
            path = self._path_of(absolute)
            if not path or path in seen:
                continue
            seen.add(path)
            title = self._attr(attrs, "title")
            if not title:
                tm = re.search(r'class=["\'][^"\']*title[^"\']*["\'][^>]*>([\s\S]*?)</', body, re.I)
                title = self._clean(tm.group(1)) if tm else ""
            if not title:
                am = re.search(r'alt=["\']([^"\']+)', body, re.I)
                title = am.group(1) if am else ""
            if not title:
                continue
            pm = re.search(r"(?:data-original|data-src|src)=[\"']([^\"']+)", body, re.I)
            pic = self._absolute(pm.group(1), absolute) if pm else ""
            rm = re.search(r"(?:pic-text|text-right|text-muted)[^>]*>([\s\S]*?)</(?:span|p|div)>", body, re.I)
            remark = self._clean(rm.group(1)) if rm else ""
            item = {
                "vod_id": path,
                "vod_name": self._clean(title),
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, remark),
                "style": {"type": "rect", "ratio": self.posterRatio}
            }
            records.append(item)
        return records

    def _fetch_list(self, paths):
        for p in paths:
            url = self.siteUrl + p
            source = self._fetch(url, self.siteUrl + "/")
            if source:
                items = self._parse_list(source, url)
                if items:
                    return items
        return []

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

    def homeContent(self, filter):
        classes = [{"type_id": cid, "type_name": name} for cid, name, _ in self.classes]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, name, subs in self.classes:
                if subs:
                    rows = []
                    for v, n in subs:
                        rows.append({"n": n, "v": v})
                    filters[cid] = [{"key": "sub_tid", "name": "子分类", "init": "", "value": rows}]
            if filters:
                result["filters"] = filters
        return result

    def homeVideoContent(self):
        source = self._fetch(self.siteUrl + "/", self.siteUrl + "/")
        return {"list": self._parse_list(source, self.siteUrl + "/")[:80]}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        ext = extend if isinstance(extend, dict) else {}
        sub = str(ext.get("sub_tid") or "").strip()
        target = sub or str(tid or "1")
        if page == 1:
            paths = ["/sort-" + target + "/", "/sort/" + target + ".html"]
        else:
            paths = ["/sort-" + target + "-" + str(page) + "/", "/sort/" + target + "-" + str(page) + ".html"]
        items = self._fetch_list(paths)
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        path = "/search--------------/?wd=" + urllib.parse.quote(keyword, safe="")
        if page > 1:
            path += "&page=" + str(page)
        items = self._fetch_list([path])
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _detail_meta(self, source, detail_url):
        meta = {"title": "", "pic": "", "desc": "", "typeName": "", "year": "", "area": "", "actors": "", "director": ""}
        if not source:
            return meta
        title_patterns = [
            r"<h1\b[^>]*>([\s\S]*?)</h1>",
            r"<h2\b[^>]*class=[\"'][^\"']*title[^\"']*[\"'][^>]*>([\s\S]*?)</h2>",
            r"<div\b[^>]*class=[\"'][^\"']*title[^\"']*[\"'][^>]*>([\s\S]*?)</div>",
            r"<meta\b[^>]*property=[\"']og:title[\"'][^>]*content=[\"']([^\"']+)",
            r"<meta\b[^>]*name=[\"']keywords[\"'][^>]*content=[\"']([^\"',]+)"
        ]
        title_val = ""
        for pat in title_patterns:
            m = re.search(pat, source, re.I)
            if m:
                cand = self._clean(m.group(1))
                if cand and cand != "未知影片" and len(cand) < 40:
                    title_val = cand
                    break
        if not title_val:
            tm = re.search(r"<title\b[^>]*>([\s\S]*?)</title>", source, re.I)
            if tm:
                raw_t = self._clean(tm.group(1))
                clean_t = re.sub(r"(-|_|\s+)(大师兄影视|海量高清|免费在线观看|在线播放|电视剧|电影|全集).*$", "", raw_t, flags=re.I).strip()
                if clean_t:
                    title_val = clean_t
        if not title_val:
            pm = re.search(r"(?:为您提供|提供).*?片\s*([^\s,，。]+?)\s*在线", source)
            if pm:
                title_val = self._clean(pm.group(1))
        meta["title"] = title_val
        pic = re.search(r"<meta\b[^>]*property=[\"']og:image[\"'][^>]*content=[\"']([^\"']+)", source, re.I)
        if not pic:
            pic = re.search(r"(?:data-original|data-src|src)=[\"']([^\"']+\.(?:jpg|jpeg|png|webp))", source, re.I)
        if pic:
            meta["pic"] = self._absolute(pic.group(1), detail_url)
        desc = re.search(r"<meta\b[^>]*(?:name|property)=[\"'](?:description|og:description)[\"'][^>]*content=[\"']([^\"']+)", source, re.I)
        if desc:
            meta["desc"] = self._clean(desc.group(1))
        plain = self._clean(source)
        for label, key in (("类型", "typeName"), ("年份", "year"), ("地区", "area"), ("主演", "actors"), ("导演", "director")):
            found = re.search(label + r"\s*[:：]\s*([^|]{1,120})", plain)
            if found:
                meta[key] = self._clean(found.group(1))
        if not meta["year"]:
            ym = re.search(r"\b(20\d{2})\b", plain)
            if ym:
                meta["year"] = ym.group(1)
        return meta

    def _normalize_episode(self, name):
        value = self._clean(name).replace("$", "").replace("#", "").strip()
        found = re.search(r"第\s*0*(\d+)\s*[集期]", value)
        if found:
            return "第" + str(int(found.group(1))) + "集"
        return value or "播放"

    def _extract_plays(self, source, detail_url):
        groups = {}
        order = []
        for m in self.playRe.finditer(str(source or "")):
            href, body = m.group(2), m.group(3)
            pm = re.search(r"/play-([^/?#'\"<>]+)-(\d+)-(\d+)/", href, re.I)
            sid = pm.group(2) if pm else "1"
            absolute = self._absolute(href, detail_url)
            play_path = self._path_of(absolute)
            if not play_path:
                continue
            name = self._normalize_episode(self._clean(body))
            if sid not in groups:
                groups[sid] = {"paths": [], "names": {}}
                order.append(sid)
            group = groups[sid]
            old = group["names"].get(play_path)
            if old is None:
                group["paths"].append(play_path)
                group["names"][play_path] = name
            elif old == "播放" or "第" in name:
                group["names"][play_path] = name
        order.sort(key=lambda a: int(a) if a.isdigit() else 1)
        sources = []
        for sid in order:
            group = groups[sid]
            eps = []
            for p in group["paths"]:
                val = json.dumps({"playPath": p}, ensure_ascii=False)
                eps.append(group["names"][p] + "$" + val)
            if eps:
                sources.append(("蝴蝶极速线路" + sid, eps))
        return sources

    def _split_names(self, value):
        parts = re.split(r"[、,，/\s]+", str(value or ""))
        return [p.strip() for p in parts if p.strip()]

    def _extract_related(self, source, detail_url, detail_path):
        text = str(source or "")
        markers = ("猜你喜欢", "相关推荐", "热门推荐", "相关视频", "同类推荐", "为你推荐")
        for marker in markers:
            mi = text.find(marker)
            if mi == -1:
                continue
            related = []
            for card in self._parse_list(text[mi:], detail_url):
                if card["vod_id"] == detail_path:
                    continue
                if card["vod_id"] in [r["vod_id"] for r in related]:
                    continue
                related.append(card)
            if related:
                return related
        return []

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "解析汇聚" in t:
            return True
        if self.countRe.search(t):
            return True
        return False

    def _purify_intro(self, desc):
        kept = []
        for raw_line in str(desc or "").splitlines():
            clean = re.sub(r"\s+", " ", str(raw_line or "")).strip()
            if clean and not self._summary_banned(clean):
                kept.append(clean)
        body = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if body and self._summary_banned(body):
            return ""
        return body

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _structured_body(self, title, type_name, code, related_names):
        parts = []
        title_f = self._summary_field(title)
        if title_f:
            parts.append("标题：" + title_f)
        genres = self._split_names(type_name)
        if genres:
            cat_f = self._summary_field("、".join(genres))
            if cat_f:
                parts.append("分类：" + cat_f)
        src_f = self._summary_field(self.siteName)
        if src_f:
            parts.append("片源：" + src_f)
        if code:
            code_f = self._summary_field(code)
            if code_f:
                parts.append("编号：" + code_f)
        names = []
        for rn in (related_names or [])[:6]:
            nf = self._summary_field(rn)
            if nf and not self._summary_banned(nf):
                names.append(nf)
        if names:
            parts.append("相关推荐：" + "、".join(names))
        while parts and self._summary_banned(" · ".join(parts)):
            removed = False
            for i in range(len(parts)):
                if self._summary_banned(parts[i]):
                    del parts[i]
                    removed = True
                    break
            if not removed:
                parts.pop()
        return " · ".join(parts)

    def _build_content(self, desc, title, type_name, code, related_names):
        lines = self._brand_block()
        body = self._purify_intro(desc)
        if not body:
            body = self._structured_body(title, type_name, code, related_names)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail(self, video_id):
        detail_path = str(video_id or "")
        if not detail_path.strip():
            raise ValueError("empty video id")
        detail_url = self._absolute(detail_path, self.siteUrl + "/")
        source = self._fetch(detail_url, self.siteUrl + "/")
        if not source:
            raise RuntimeError("详情请求失败")
        meta = self._detail_meta(source, detail_url)
        sources = self._extract_plays(source, detail_url)
        has_evidence = bool(meta["desc"] or meta["pic"] or meta["typeName"] or meta["actors"])
        if not sources and not has_evidence:
            raise ValueError("未找到该视频")
        if not sources:
            fallback_val = json.dumps({"playPath": self._path_of(detail_url)}, ensure_ascii=False)
            sources = [("蝴蝶极速线路", ["立即播放$" + fallback_val])]
        related = self._extract_related(source, detail_url, self._path_of(detail_url))
        related_names = [r["vod_name"] for r in related]
        title = meta["title"] or "未知影片"
        cm = re.search(r"detail[-/]([^\/?#]+)", detail_path, re.I)
        code = re.sub(r"\.html$", "", cm.group(1), flags=re.I) if cm else ""
        play_froms = []
        play_urls = []
        for line_name, eps in sources:
            play_froms.append(line_name)
            play_urls.append("#".join(eps))
        if related:
            rel_eps = []
            for rit in related:
                clean_name = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean_name:
                    rel_val = json.dumps({"relatedPath": rit["vod_id"]}, ensure_ascii=False)
                    rel_eps.append(clean_name + "$" + rel_val)
            if rel_eps:
                play_froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        vod = {
            "vod_id": detail_path,
            "vod_name": title,
            "vod_pic": meta["pic"],
            "vod_bg": meta["pic"],
            "vod_background": meta["pic"],
            "vod_banner": meta["pic"],
            "vod_remarks": format_remarks(self.brandName, ""),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": self._build_content(meta["desc"], title, meta["typeName"], code, related_names),
            "vod_play_from": "$$$".join(play_froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }
        genres = self._split_names(meta["typeName"])
        if genres:
            vod["vod_class"] = ",".join(genres)
        if meta["year"]:
            vod["vod_year"] = meta["year"]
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

    def _extract_js_object(self, source, variable):
        text = str(source or "")
        m = re.search(r"(?:var\s+|let\s+|const\s+|window\.)?" + re.escape(variable) + r"\s*=\s*", text, re.I)
        if not m:
            return None
        start = text.find("{", m.end())
        if start < 0:
            return None
        depth = 0
        quote = ""
        escaped = False
        limit = min(len(text), start + 150000)
        for index in range(start, limit):
            ch = text[index]
            if quote:
                if escaped:
                    escaped = False
                elif ch == "\\":
                    escaped = True
                elif ch == quote:
                    quote = ""
            elif ch in ("'", '"'):
                quote = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    obj_text = text[start:index + 1]
                    try:
                        value = json.loads(obj_text)
                        if isinstance(value, dict):
                            return value
                    except Exception:
                        pass
                    return self._loose_parse(obj_text)
        return None

    def _loose_parse(self, obj_text):
        out = {}
        for key in ("url", "play_url", "playUrl", "src", "m3u8", "encrypt"):
            m = re.search(r"[\"']" + key + r"[\"']\s*:\s*[\"']([^\"']*)[\"']", obj_text, re.I)
            if m:
                out[key] = m.group(1)
            elif key == "encrypt":
                mn = re.search(r"[\"']encrypt[\"']\s*:\s*(\d+)", obj_text, re.I)
                if mn:
                    out["encrypt"] = mn.group(1)
        return out if out else None

    def _find_url(self, config):
        if not isinstance(config, dict):
            return ""
        for key in ("url", "play_url", "playUrl", "src", "m3u8"):
            if config.get(key):
                return str(config[key])
        for v in config.values():
            if isinstance(v, dict):
                found = self._find_url(v)
                if found:
                    return found
        return ""

    def _b64_decode(self, value):
        s = str(value or "").replace("-", "+").replace("_", "/")
        s = re.sub(r"[^A-Za-z0-9+/=]", "", s)
        while len(s) % 4 != 0:
            s += "="
        try:
            return base64.b64decode(s).decode("utf-8", "replace")
        except Exception:
            return ""

    def _safe_unquote(self, value):
        s = str(value or "")
        try:
            return urllib.parse.unquote(s)
        except Exception:
            return re.sub(r"%([0-9A-Fa-f]{2})", lambda m: chr(int(m.group(1), 16)), s)

    def _decode_url(self, raw_url, page_url):
        raw = self._unescape(str(raw_url or "")).replace("\\/", "/").strip()
        candidates = [raw, self._safe_unquote(raw)]
        decoded = self._b64_decode(raw)
        if decoded:
            candidates.append(decoded)
            candidates.append(self._safe_unquote(decoded))
        for cand in candidates:
            c = self._unescape(str(cand or "")).replace("\\/", "/").strip()
            if c.startswith("http://") or c.startswith("https://") or c.startswith("//") or c.startswith("/"):
                return self._absolute(c, page_url)
        return ""

    def _is_media(self, url):
        lower = self._unescape(str(url or "")).lower()
        if not (lower.startswith("http://") or lower.startswith("https://")):
            return False
        return any(ext in lower for ext in self.mediaExts)

    def _extract_direct_media(self, source, page_url):
        text = self._unescape(str(source or "")).replace("\\/", "/")
        m1 = re.search(r"https?://[^\s\"'<>]+?\.m3u8(?:\?[^\s\"'<>]*)?", text, re.I)
        if m1:
            return self._absolute(m1.group(0), page_url)
        m2 = re.search(r"https?://[^\s\"'<>]+?\.(?:mp4|flv|mkv|webm)(?:\?[^\s\"'<>]*)?", text, re.I)
        if m2:
            return self._absolute(m2.group(0), page_url)
        return ""

    def _direct_result(self, url, headers):
        result = {"parse": 0, "playUrl": "", "url": url, "header": headers}
        path = urlsplit(str(url or "")).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_path = ""
        related_path = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_path = str(data.get("playPath") or data.get("path") or "")
                related_path = str(data.get("relatedPath") or "")
        except Exception:
            pass
        if related_path:
            rel_url = self._absolute(related_path, self.siteUrl + "/")
            rel_headers = {"User-Agent": self._ua, "Referer": rel_url}
            rel_source = self._fetch(rel_url, self.siteUrl + "/")
            rel_sources = self._extract_plays(rel_source, rel_url)
            if rel_sources:
                first_ep = rel_sources[0][1][0]
                first_val = first_ep.split("$", 1)[1] if "$" in first_ep else ""
                try:
                    first_data = json.loads(first_val)
                    if isinstance(first_data, dict):
                        play_path = str(first_data.get("playPath") or "")
                except Exception:
                    play_path = ""
            if not play_path:
                return {"parse": 1, "playUrl": "", "url": rel_url, "header": rel_headers}
        if not play_path:
            play_path = str(id or "")
        play_url = self._absolute(play_path, self.siteUrl + "/")
        headers = {"User-Agent": self._ua, "Referer": play_url}
        if self._is_media(play_url):
            return self._direct_result(play_url, headers)
        origin = self._origin(play_url)
        source = self._fetch(play_url, (origin + "/") if origin else "")
        if not source:
            return {"parse": 1, "playUrl": "", "url": play_url, "header": headers}
        for var in ("player_aaaa", "player_data", "MacPlayer"):
            config = self._extract_js_object(source, var)
            if not config:
                continue
            decoded = self._decode_url(self._find_url(config), play_url)
            if self._is_media(decoded):
                return self._direct_result(decoded, headers)
        direct = self._extract_direct_media(source, play_url)
        if direct:
            return self._direct_result(direct, headers)
        iframe = re.search(r"<iframe\b[^>]*src=[\"']([^\"']+)", source, re.I)
        if iframe:
            return {"parse": 1, "playUrl": "", "url": self._absolute(iframe.group(1), play_url), "header": headers}
        return {"parse": 1, "playUrl": "", "url": play_url, "header": headers}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
