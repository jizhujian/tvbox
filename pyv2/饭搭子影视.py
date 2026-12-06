# 饭搭子影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import gzip
import zlib
import urllib.parse

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 12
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
        self.siteName = "饭搭子影视"
        self.siteUrl = "https://fdzys.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        self.options = {}
        self.typeNames = {
            "movie": "电影",
            "tv": "电视剧",
            "dongman": "动漫",
            "zongyi": "综艺",
            "tiyu": "体育",
            "duanju": "短剧",
            "meiju": "美剧"
        }
        self.categories = [
            ("1", "电影"),
            ("2", "电视剧"),
            ("3", "动漫"),
            ("4", "综艺"),
            ("5", "体育"),
            ("43", "美剧"),
            ("46", "短剧")
        ]
        self.subs = {
            "1": [
                ("6", "动作"),
                ("7", "喜剧"),
                ("8", "爱情"),
                ("9", "科幻"),
                ("10", "恐怖片"),
                ("11", "剧情"),
                ("12", "战争")
            ],
            "2": [
                ("13", "国产剧"),
                ("14", "欧美剧"),
                ("15", "日本剧"),
                ("16", "韩国剧")
            ],
            "3": [
                ("20", "国漫"),
                ("21", "日韩"),
                ("22", "欧美"),
                ("23", "港台"),
                ("24", "海外")
            ],
            "4": [
                ("25", "大陆"),
                ("26", "港台"),
                ("27", "日韩"),
                ("28", "欧美")
            ],
            "5": [
                ("29", "足球"),
                ("30", "篮球"),
                ("31", "网球"),
                ("32", "斯诺克")
            ]
        }
        self.blockRe = re.compile(r'<div class="myui-vodbox-content">([\s\S]*?)</div>\s*</div>')
        self.vidRe = re.compile(r"^/(movie|tv|dongman|zongyi|tiyu|duanju|meiju)/([^/]+)$")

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
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".mpd"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _unwrap(self, raw):
        if not raw:
            return ""
        t = str(raw).strip()
        if len(t) >= 2 and t[0] == '"' and t[-1] == '"':
            try:
                dec = json.loads(t)
                if isinstance(dec, str) and dec:
                    return dec
            except Exception:
                t = t[1:-1]
        return t.replace('\\"', '"').replace("\\/", "/").replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", " ")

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
        try:
            return raw.decode("utf-8")
        except Exception:
            return raw.decode("utf-8", errors="ignore")

    def _fetch_once(self, url, referer):
        headers = {"User-Agent": self._ua}
        if referer:
            headers["Referer"] = referer
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return 0, None
        if resp.get("error"):
            return 0, None
        code = int(resp.get("code") or 0)
        if code == 200:
            data = self._decode_body(resp)
            if data:
                return code, self._unwrap(data)
        return code, None

    def _fetch2(self, url, referer=None):
        full = url if str(url).startswith("http") else self.siteUrl + "/" + str(url).lstrip("/")
        ref = referer if referer is not None else (self.siteUrl + "/")
        code, text = self._fetch_once(full, ref)
        if text is None and full.startswith("https://"):
            fb_ref = ref
            if fb_ref and fb_ref.startswith("https://"):
                fb_ref = "http://" + fb_ref[8:]
            code, text = self._fetch_once("http://" + full[8:], fb_ref)
        return code, (text if text is not None else "")

    def _fetch(self, url, referer=None):
        return self._fetch2(url, referer)[1]

    def _decode_url_entities(self, s):
        return str(s or "").replace("&amp;", "&")

    def _decode_text_entities(self, s):
        t = str(s or "")
        t = t.replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">")
        return t

    def _to_path(self, href):
        p = str(href or "").strip()
        if p.startswith("http://") or p.startswith("https://"):
            i = p.find("/", 8)
            p = p[i:] if i >= 0 else "/"
        return p

    def _abs(self, url):
        u = str(url or "").strip()
        if not u:
            return ""
        if u.startswith("http://") or u.startswith("https://"):
            return u
        if u.startswith("//"):
            return "https:" + u
        if u.startswith("/"):
            return self.siteUrl + u
        return self.siteUrl + "/" + u

    def _path_info(self, path):
        p = str(path or "")
        q = p.find("?")
        if q >= 0:
            p = p[:q]
        if len(p) > 1 and p.endswith("/"):
            p = p[:-1]
        m = self.vidRe.match(p)
        if not m:
            return None
        return {"vid": m.group(1) + "/" + m.group(2), "type": m.group(1)}

    def _parse_cards(self, html_text):
        items = []
        seen = set()
        for m in self.blockRe.finditer(str(html_text or "")):
            block = m.group(1)
            hm = re.search(r'<a[^>]+href="([^"]+)"', block)
            if not hm:
                continue
            path = self._decode_url_entities(self._to_path(hm.group(1)))
            info = self._path_info(path)
            if not info:
                continue
            vid = info["vid"]
            if vid in seen:
                continue
            pic_m = re.search(r'data-src="([^"]+)"', block) or re.search(r'data-original="([^"]+)"', block) or re.search(r'src="([^"]+)"', block)
            title_m = re.search(r'(?:alt|title)="([^"]+)"', block)
            if not pic_m or not title_m:
                continue
            pic = self._abs(self._decode_url_entities(pic_m.group(1)))
            title = self._decode_text_entities(title_m.group(1)).strip()
            if not title or not pic:
                continue
            tag_m = re.search(r'<div class="tag text-overflow">([^<]*)</div>', block)
            tag = tag_m.group(1).strip() if tag_m else ""
            year_m = re.search(r'<div class="right">\s*(20\d\d)\s*</div>', block)
            year = year_m.group(1) if year_m else ""
            seen.add(vid)
            items.append({
                "vod_id": vid,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, tag),
                "vod_year": year,
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return items

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _list_result(self, items, page):
        if not items:
            return self._empty(page)
        pagecount = page + 1 if len(items) >= PAGE_SIZE else page
        return {"list": items, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def homeContent(self, filter=False):
        classes = [{"type_id": cid, "type_name": name} for cid, name in self.categories]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, _name in self.categories:
                subs = self.subs.get(cid)
                if subs:
                    opts = [{"n": "全部", "v": ""}] + [{"n": n, "v": v} for v, n in subs]
                    filters[cid] = [{"key": "sub", "name": "分类", "init": "", "value": opts}]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/label/list_new/type_id/1/page/1")
        items = self._parse_cards(html_text)
        if not items:
            html2 = self._fetch(self.siteUrl + "/")
            items = self._parse_cards(html2)
        return {"list": items}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        ext = extend if isinstance(extend, dict) else {}
        label = str(tid or "1").strip()
        sub = ext.get("sub")
        if sub is not None:
            sub_s = str(sub).strip()
            if sub_s != "":
                label = sub_s
        if not re.fullmatch(r"\d+", label):
            label = "1"
        url = self.siteUrl + "/label/list_new/type_id/" + label + "/page/" + str(page)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        url = self.siteUrl + "/yu-" + urllib.parse.quote(keyword, safe="") + "-xianguan-de-yingpian-shippin-zhibo"
        if page > 1:
            url += "/page/" + str(page)
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def _parse_jsonld(self, html_text):
        out = {"name": "", "desc": "", "poster": "", "actors": [], "year": "", "numericId": ""}
        for m in re.finditer(r'<script type="application/ld\+json">([\s\S]*?)</script>', html_text):
            try:
                data = json.loads(m.group(1))
            except Exception:
                data = None
            if not isinstance(data, dict) or data.get("@type") != "VideoObject":
                continue
            if data.get("name"):
                out["name"] = str(data["name"]).strip()
            if data.get("description"):
                out["desc"] = str(data["description"]).strip()
            if data.get("thumbnailUrl"):
                out["poster"] = str(data["thumbnailUrl"]).strip()
            a = data.get("actor")
            if a:
                lst = a if isinstance(a, list) else [a]
                for entry in lst:
                    if isinstance(entry, dict) and entry.get("name"):
                        n = str(entry["name"]).strip()
                        if n:
                            out["actors"].append(n)
            ident = str(data.get("identifier") or "")
            dash = ident.rfind("-")
            if dash >= 0:
                out["numericId"] = ident[dash + 1:]
            if data.get("uploadDate"):
                try:
                    num = float(data["uploadDate"])
                    if num > 0:
                        import datetime
                        out["year"] = str(datetime.datetime.utcfromtimestamp(num).year)
                except Exception:
                    pass
            break
        return out

    def _head_segment(self, html_text):
        ppos = html_text.find('id="playlist1"')
        return html_text[:ppos] if ppos > 0 else html_text[:120000]

    def _parse_head_genres(self, html_text):
        head = self._head_segment(html_text)
        tags = []
        for m in re.finditer(r'<a class="tag"[^>]*>([^<]+)</a>', head):
            t = m.group(1).strip()
            if t and t not in tags:
                tags.append(t)
        return tags

    def _parse_head_status(self, html_text):
        head = self._head_segment(html_text)
        m = re.search(r">\s*(已完结|全集|连载中|更新至第?\d+集)\s*<", head)
        return m.group(1) if m else ""

    def _parse_playlists(self, html_text, vid):
        tabs = {}
        for m in re.finditer(r'<a[^>]+href="#(playlist\d+)"[^>]*>([^<]{1,30})', html_text):
            pid = m.group(1)
            name = m.group(2).strip()
            if not name:
                continue
            if not re.search(r"[\w一-鿿]", name):
                continue
            if "span" in name or "{" in name or "}" in name or "active-route" in name:
                continue
            tabs[pid] = name
        keys = sorted(tabs.keys(), key=lambda k: int(k.replace("playlist", "")))
        lines = []
        seen_lines = set()
        for pid in keys:
            start = html_text.find('id="' + pid + '"')
            if start < 0:
                continue
            nxt = html_text.find('id="playlist', start + 10)
            end = nxt if nxt > 0 else start + 120000
            seg = html_text[start:end]
            eps = []
            seen = set()
            for em in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([^<]{1,30})</a>', seg):
                href = self._decode_url_entities(self._to_path(em.group(1)))
                ename = em.group(2).strip()
                if not ename:
                    continue
                if not href.startswith("/" + vid + "/"):
                    continue
                if href in seen:
                    continue
                seen.add(href)
                ename = ename.replace("$", "").replace("#", "").strip()
                if not ename:
                    ename = "正片"
                eps.append({"name": ename, "path": href})
            if eps:
                key = "".join(e["path"] + "|" for e in eps)
                if key in seen_lines:
                    continue
                seen_lines.add(key)
                lines.append({"name": tabs[pid], "episodes": eps})
        return lines

    def _parse_related(self, html_text, self_vid):
        start = html_text.find("同演员推荐")
        if start < 0:
            return []
        end = html_text.find("今日播放飙升", start)
        if end < 0:
            end = start + 60000
        seg = html_text[start:end]
        related = []
        seen = set()
        for m in self.blockRe.finditer(seg):
            block = m.group(1)
            hm = re.search(r'<a[^>]+href="([^"]+)"', block)
            if not hm:
                continue
            path = self._decode_url_entities(self._to_path(hm.group(1)))
            info = self._path_info(path)
            if not info:
                continue
            if info["vid"] == self_vid or info["vid"] in seen:
                continue
            tm = re.search(r'(?:alt|title)="([^"]+)"', block)
            title = self._decode_text_entities(tm.group(1)).strip() if tm else ""
            if not title:
                continue
            seen.add(info["vid"])
            related.append({"url": self._abs(hm.group(1)), "title": title, "vid": info["vid"]})
        return related[:12]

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
        vid = str(video_id or "").strip().strip("/")
        if not vid or "/" not in vid:
            raise ValueError("未找到该视频")
        detail_url = self.siteUrl + "/" + vid
        code, html_text = self._fetch2(detail_url)
        title_m = re.search(r"<title>([\s\S]*?)</title>", html_text or "", re.I)
        page_title = title_m.group(1).strip() if title_m else ""
        if code == 404 or "404页面" in page_title:
            raise ValueError("未找到该视频")
        if not html_text:
            raise RuntimeError("饭搭子影视详情请求失败")
        meta = self._parse_jsonld(html_text)
        if not meta["name"]:
            hm = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", html_text, re.I)
            if hm:
                meta["name"] = re.sub(r"<[^>]+>", "", hm.group(1)).strip()
        if not meta["name"]:
            raise RuntimeError("饭搭子影视详情页无标题，接口异常")
        if not meta["poster"]:
            pm = re.search(r'data-src="([^"]+)"', html_text) or re.search(r'data-original="([^"]+)"', html_text) or re.search(r'src="([^"]+)"', html_text)
            if pm:
                meta["poster"] = pm.group(1)
        poster = self._abs(meta["poster"])
        vtype = vid.split("/")[0]
        type_name = self.typeNames.get(vtype, "")
        genres = self._parse_head_genres(html_text)
        if not genres and type_name:
            genres = [type_name]
        status_text = self._parse_head_status(html_text)
        lines = self._parse_playlists(html_text, vid)
        related = self._parse_related(html_text, vid)
        froms = []
        play_urls = []
        play_froms = []
        for i, line in enumerate(lines):
            eps = []
            for ep in line["episodes"]:
                clean = ep["name"].replace("$", "").replace("#", "").strip() or "正片"
                eps.append(clean + "$" + json.dumps({"kind": "play", "path": ep["path"]}, ensure_ascii=False))
            if eps:
                lname = self.lineName if i == 0 else "🦋 备用线路" + str(i + 1)
                froms.append(lname)
                play_froms.append(lname)
                play_urls.append("#".join(eps))
        if not play_urls:
            raise RuntimeError("饭搭子影视详情页无选集，接口异常")
        related_titles = [r["title"] for r in related]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["title"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"kind": "related", "url": rit["url"], "title": rit["title"]}, ensure_ascii=False))
            if rel_eps:
                froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        parts = ["标题：%s" % meta["name"]]
        if type_name:
            parts.append("分类：%s" % type_name)
        parts.append("片源：%s" % ("、".join(play_froms) if play_froms else self.lineName))
        parts.append("编号：%s" % (meta["numericId"] or vid))
        if related_titles:
            names = [self._summary_field(t) for t in related_titles[:6]]
            names = [n for n in names if n]
            if names:
                parts.append("相关推荐：%s" % "、".join(names))
        vod = {
            "vod_id": vid,
            "vod_name": meta["name"],
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks(self.brandName, status_text),
            "vod_year": meta["year"] or "",
            "vod_class": "、".join(genres),
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_content": self._content(meta["desc"], parts),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.posterRatio}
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

    def _brace_json(self, html_text, start):
        i = start
        depth = 0
        in_str = False
        esc = False
        while i < len(html_text):
            ch = html_text[i]
            if in_str:
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == "{":
                    depth += 1
                elif ch == "}":
                    depth -= 1
                    if depth == 0:
                        return html_text[start:i + 1]
            i += 1
        return None

    def _detail_url_from_play_path(self, play_path):
        p = play_path[1:] if play_path.startswith("/") else play_path
        slash1 = p.find("/")
        if slash1 < 0:
            return self.siteUrl + "/" + p
        vtype = p[:slash1]
        rest = p[slash1 + 1:]
        slash2 = rest.find("/")
        slug = rest[:slash2] if slash2 >= 0 else rest
        return self.siteUrl + "/" + vtype + "/" + slug

    def _play_result(self, url, headers):
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        result = {"parse": 0, "url": url, "header": headers}
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def _resolve_play_url(self, url, play_page_url):
        headers = {"User-Agent": self._ua, "Referer": play_page_url}
        path = urllib.parse.urlsplit(str(url or "")).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return self._play_result(url, headers)
        if "/share/" in url:
            share_html = self._fetch(url, referer=play_page_url)
            if share_html:
                mm = re.search(r'var\s+main\s*=\s*"([^"]+\.m3u8[^"]*)"', share_html)
                if mm:
                    media = self._decode_url_entities(mm.group(1).replace("\\/", "/"))
                    if not media.startswith("http"):
                        media = urllib.parse.urljoin(url, media)
                    return self._play_result(media, headers)
            return {"parse": 1, "playUrl": "", "url": url, "header": headers}
        return {"parse": 1, "playUrl": "", "url": url, "header": headers}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        kind = ""
        play_path = ""
        related_url = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                kind = str(data.get("kind") or "")
                play_path = str(data.get("path") or "")
                related_url = str(data.get("url") or "")
        except Exception:
            pass
        headers = {"User-Agent": self._ua, "Referer": self.siteUrl + "/"}
        if kind == "related":
            if not related_url:
                return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/", "header": headers}
            rhtml = self._fetch(related_url)
            if not rhtml:
                return {"parse": 1, "playUrl": "", "url": related_url, "header": headers}
            rvid = related_url[len(self.siteUrl):] if related_url.startswith(self.siteUrl) else related_url
            rvid = rvid.lstrip("/")
            q = rvid.find("?")
            if q >= 0:
                rvid = rvid[:q]
            rlines = self._parse_playlists(rhtml, rvid)
            if not rlines or not rlines[0]["episodes"]:
                return {"parse": 1, "playUrl": "", "url": related_url, "header": headers}
            play_path = rlines[0]["episodes"][0]["path"]
        else:
            play_path = self._decode_url_entities(self._to_path(str(play_path or id or "")))
        if not play_path:
            return {"parse": 1, "playUrl": "", "url": self.siteUrl + "/", "header": headers}
        if not play_path.startswith("/"):
            play_path = "/" + play_path
        play_page_url = self.siteUrl + play_path
        ref_detail = self._detail_url_from_play_path(play_path)
        html_text = self._fetch(play_page_url, referer=ref_detail)
        if not html_text:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        idx = html_text.find('{"flag":"play"')
        if idx < 0:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        raw = self._brace_json(html_text, idx)
        data2 = None
        if raw:
            try:
                data2 = json.loads(raw)
            except Exception:
                data2 = None
        if not data2:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        url = str(data2.get("url") or "").strip()
        if not url:
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        url = self._decode_url_entities(url)
        encrypt = data2.get("encrypt")
        if encrypt is None:
            encrypt = 0
        path = urllib.parse.urlsplit(url).path.lower()
        if str(encrypt) != "0" and not path.endswith((".m3u8", ".mp4")):
            return {"parse": 1, "playUrl": "", "url": play_page_url, "header": {"User-Agent": self._ua, "Referer": play_page_url}}
        return self._resolve_play_url(url, play_page_url)

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
