# 咸鱼影视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import gzip
import zlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 21


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "咸鱼影视"
        self.siteUrl = "https://www.jxw888.cn"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        self.options = {}
        self.tops = [
            {"type_id": "1", "type_name": "电影片"},
            {"type_id": "2", "type_name": "连续剧"},
            {"type_id": "3", "type_name": "综艺片"},
            {"type_id": "4", "type_name": "动漫片"},
            {"type_id": "35", "type_name": "电影解说"},
            {"type_id": "36", "type_name": "体育"},
            {"type_id": "46", "type_name": "短剧"}
        ]
        self.subMap = {
            "1": [
                ("6", "动作片"),
                ("7", "喜剧片"),
                ("8", "爱情片"),
                ("9", "科幻片"),
                ("10", "恐怖片"),
                ("11", "剧情片"),
                ("12", "战争片"),
                ("20", "记录片"),
                ("45", "预告片")
            ],
            "2": [
                ("13", "国产剧"),
                ("14", "香港剧"),
                ("15", "韩国剧"),
                ("16", "欧美剧"),
                ("21", "台湾剧"),
                ("22", "日本剧"),
                ("23", "海外剧"),
                ("24", "泰国剧")
            ],
            "3": [
                ("25", "大陆综艺"),
                ("26", "港台综艺"),
                ("27", "日韩综艺"),
                ("28", "欧美综艺")
            ],
            "4": [
                ("29", "国产动漫"),
                ("30", "日韩动漫"),
                ("31", "欧美动漫"),
                ("32", "港台动漫"),
                ("33", "海外动漫")
            ],
            "36": [
                ("37", "足球"),
                ("38", "篮球"),
                ("39", "网球"),
                ("40", "斯诺克")
            ]
        }
        self.allYears = [
            "2028", "2027", "2026", "2025", "2024", "2023",
            "2022", "2021", "2020", "2019", "2018", "2017",
            "2016", "2015", "2014", "2013", "2012", "2011",
            "2010", "2009", "2008", "2007", "2006", "2005",
            "2003", "2002", "2000", "1998", "1996", "1995",
            "1989", "1978", "1973", "1942"
        ]
        self.allAreas = [
            "中国大陆", "中国香港", "中国台湾", "美国", "日本", "韩国",
            "英国", "法国", "德国", "俄罗斯", "印度", "泰国",
            "加拿大", "澳大利亚", "意大利", "西班牙", "巴西", "新加坡"
        ]
        self.areaYearTids = ("1", "2", "3", "4", "35", "46")
        self.cardRe = re.compile(
            r'<a class="card" href="/detail/(\d+)\.html">[\s\S]*?<img[^>]+src="([^"]+)"'
            r'(?:[\s\S]*?<b>([^<]*)</b>)?[\s\S]*?<div class="nm">(.*?)</div>'
            r'[\s\S]*?<div class="rm">(.*?)</div>'
        )
        self.relRe = re.compile(
            r'<a class="relcard" href="/detail/(\d+)\.html"[^>]*>'
            r'[\s\S]*?<div class="t">(.*?)</div>'
        )
        self.countRe = re.compile(r"共\s*\d+\s*[集部首个话期]")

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

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return ""
        full = str(target_url)
        if full.startswith("//"):
            full = "https:" + full
        elif not full.startswith("http"):
            full = self.siteUrl + "/" + full.lstrip("/")
        headers = {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate"
        }
        for attempt in range(2):
            try:
                resp = self.net.req(full, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                if attempt == 0:
                    continue
                return ""
            if resp.get("error"):
                if attempt == 0:
                    continue
                return ""
            if not 200 <= resp.get("code", 0) < 300:
                if attempt == 0:
                    continue
                return ""
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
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
            try:
                return raw.decode("utf-8")
            except Exception:
                return raw.decode("utf-8", errors="ignore")
        return ""

    def _decode_entities(self, value):
        if not value:
            return ""
        text = str(value)
        text = text.replace("&lt;", "<").replace("&gt;", ">")
        text = text.replace("&quot;", '"').replace("&#39;", "'")
        text = text.replace("&nbsp;", " ").replace("&amp;", "&")
        return text

    def _strip(self, value):
        if not value:
            return ""
        text = re.sub(r"<[^>]*>", "", str(value))
        return re.sub(r"\s+", " ", self._decode_entities(text)).strip()

    def _decode_pic(self, src):
        if not src:
            return ""
        url = self._decode_entities(str(src)).strip()
        if "pic.php?" in url:
            matched = re.search(r"[?&]u=([^&]+)", url)
            if matched and matched.group(1):
                try:
                    url = urllib.parse.unquote(matched.group(1))
                except Exception:
                    url = matched.group(1)
            else:
                return ""
        if url.startswith("//"):
            return "https:" + url
        if url.startswith("/"):
            return self.siteUrl + url
        return url

    def _extract_vod(self, html_text):
        if not html_text:
            return None
        key = "const VOD ="
        start = html_text.find(key)
        if start < 0:
            return None
        brace = html_text.find("{", start + len(key))
        if brace < 0:
            return None
        depth = 0
        in_str = False
        esc = False
        pos = brace
        while pos < len(html_text):
            ch = html_text[pos]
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
                        raw = html_text[brace:pos + 1]
                        try:
                            return json.loads(raw)
                        except Exception:
                            return None
            pos += 1
        return None

    def _parse_cards(self, html_text):
        cards = []
        seen = {}
        for matched in self.cardRe.finditer(str(html_text or "")):
            vid = matched.group(1)
            if not vid or vid in seen:
                continue
            name = self._strip(matched.group(4))
            if not name:
                continue
            pic = self._decode_pic(matched.group(2))
            status = self._decode_entities(matched.group(3) or "").strip()
            remark = self._strip(matched.group(5))
            meta = remark
            if status:
                meta = (remark + " · " + status) if remark else status
            seen[vid] = True
            cards.append({
                "vod_id": "vod/" + vid,
                "vod_name": name,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, meta),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return cards

    def _clean_ep_name(self, name):
        text = str(name or "").strip()
        text = text.replace("$", "").replace("#", "").strip()
        return text if text else "正片"

    def _parse_related(self, html_text, self_vid):
        related = []
        seen = {}
        for matched in self.relRe.finditer(str(html_text or "")):
            rid = matched.group(1)
            title = self._clean_ep_name(self._strip(matched.group(2)))
            if not rid or rid in seen or not title:
                continue
            seen[rid] = True
            related.append({
                "id": rid,
                "title": title,
                "playUrl": self.siteUrl + "/detail/" + rid + "-1-0.html"
            })
        return related

    def _primary_line_index(self, lines):
        best = 0
        best_count = -1
        for index, line in enumerate(lines):
            episodes = line.get("eps") or []
            if len(episodes) > best_count:
                best_count = len(episodes)
                best = index
        return best

    def _line_eps(self, vid, line_idx, line):
        episodes = line.get("eps") or []
        out = []
        single = len(episodes) <= 1
        for index, episode in enumerate(episodes):
            if single:
                ep_name = self._clean_ep_name(episode.get("t"))
            else:
                ep_name = "第" + str(index + 1) + "集"
            token = "play:" + vid + ":" + str(line_idx) + ":" + str(index + 1)
            out.append(ep_name + "$" + token)
        return out

    def _build_sources(self, vid, lines, related):
        sources = []
        if lines:
            primary = self._primary_line_index(lines)
            order = [primary] + [i for i in range(len(lines)) if i != primary]
            for pos, line_idx in enumerate(order):
                episodes = self._line_eps(vid, line_idx, lines[line_idx])
                if not episodes:
                    continue
                name = self.lineName if pos == 0 else "线路" + str(pos + 1)
                sources.append((name, episodes))
        if related:
            rep = []
            for item in related:
                clean = item["title"].replace("$", "").replace("#", "").strip()
                if clean:
                    rep.append(clean + "$" + item["playUrl"])
            if rep:
                sources.append(("相关推荐", rep))
        return sources

    def _option_rows(self, pairs):
        rows = [{"n": "全部", "v": ""}]
        for value, name in pairs:
            rows.append({"n": name, "v": value})
        return rows

    def _value_rows(self, values):
        rows = [{"n": "全部", "v": ""}]
        for value in values:
            rows.append({"n": value, "v": value})
        return rows

    def _filters_for(self, tid):
        rows = []
        if tid in self.subMap:
            rows.append({
                "key": "sub",
                "name": "子分类",
                "init": "",
                "value": self._option_rows(self.subMap[tid])
            })
        if tid in self.areaYearTids:
            rows.append({
                "key": "area",
                "name": "地区",
                "init": "",
                "value": self._value_rows(self.allAreas)
            })
            rows.append({
                "key": "y",
                "name": "年份",
                "init": "",
                "value": self._value_rows(self.allYears)
            })
        return rows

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

    def _list_result(self, items, page):
        if not items:
            return self._empty(page)
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _has_count_copy(self, text):
        if self.countRe.search(str(text or "")):
            return True
        return "解析汇聚" in str(text or "")

    def _fold_field(self, value):
        return self._strip(value).replace("导演", "导·演")

    def _strip_count_segments(self, body):
        kept = []
        for segment in str(body or "").split(" · "):
            if self._has_count_copy(segment):
                continue
            kept.append(segment.replace("导演", "导·演"))
        return " · ".join(kept)

    def _clean_intro(self, raw):
        if not raw:
            return ""
        text = re.sub(r"(?i)<br\s*/?>", "\n", str(raw))
        text = re.sub(r"(?i)</p\s*>", "\n", text)
        text = re.sub(r"<[^>]*>", "", text)
        text = self._decode_entities(text)
        kept = []
        for line in text.split("\n"):
            folded = re.sub(r"\s+", " ", line).strip()
            if not folded:
                continue
            if "导演" in folded:
                continue
            if self._has_count_copy(folded):
                continue
            kept.append(folded)
        body = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if body in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
            return ""
        if self._has_count_copy(body):
            return ""
        return body.replace("导演", "导·演")

    def _structured_body(self, name, type_name, play_froms, vid, related):
        parts = []
        title = self._fold_field(name)
        if title:
            parts.append("标题：%s" % title)
        cat_name = self._fold_field(type_name)
        if cat_name:
            parts.append("分类：%s" % cat_name)
        source = self._fold_field("、".join(play_froms)) if play_froms else "蝴蝶专线"
        parts.append("片源：%s" % source)
        parts.append("编号：%s" % self._fold_field(vid))
        if related:
            names = []
            for item in related[:6]:
                folded = self._fold_field(item["title"])
                if folded:
                    names.append(folded)
            if names:
                parts.append("相关推荐：%s" % "、".join(names))
        return self._strip_count_segments(" · ".join(parts))

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def homeContent(self, filter):
        classes = [{"type_id": "latest", "type_name": "最新更新"}]
        for item in self.tops:
            classes.append(dict(item))
        result = {"class": classes}
        if filter:
            filters = {}
            for item in self.tops:
                rows = self._filters_for(item["type_id"])
                if rows:
                    filters[item["type_id"]] = rows
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/?pg=1")
        return {"list": self._parse_cards(html_text)}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        ext = extend if isinstance(extend, dict) else {}
        cid = str(tid or "latest")
        real_tid = cid
        sub = str(ext.get("sub") or "").strip()
        if sub and sub != "全部":
            real_tid = sub
        year = str(ext.get("y") or "").strip()
        if year == "全部":
            year = ""
        area = str(ext.get("area") or "").strip()
        if area == "全部":
            area = ""
        if real_tid == "latest":
            url = self.siteUrl + "/?pg=" + str(page)
        else:
            query = ""
            if year:
                query += ("&" if query else "?") + "y=" + quote(year, safe="")
            if area:
                query += ("&" if query else "?") + "area=" + quote(area, safe="")
            if page == 1 and not query:
                url = self.siteUrl + "/list/" + real_tid + ".html"
            else:
                url = self.siteUrl + "/list/" + real_tid + "-" + str(page) + ".html" + query
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return self._empty(page)
        html_text = self._fetch(self.siteUrl + "/?wd=" + quote(keyword, safe=""))
        items = self._parse_cards(html_text)
        return self._list_result(items, page)

    def _detail(self, video_id):
        vid = str(video_id or "")
        if vid.startswith("vod/"):
            vid = vid[4:]
        vid = vid.strip()
        if not vid:
            raise ValueError("empty video id")
        detail_url = self.siteUrl + "/detail/" + vid + ".html"
        dhtml = self._fetch(detail_url)
        if not dhtml:
            raise RuntimeError("详情页加载失败，请稍后重试")
        related = self._parse_related(dhtml, vid)
        phtml = self._fetch(self.siteUrl + "/detail/" + vid + "-1-0.html", detail_url)
        vod = self._extract_vod(phtml) if phtml else None
        name = ""
        pic = ""
        remarks = ""
        desc = ""
        type_name = ""
        year = ""
        score = ""
        if vod:
            name = self._strip(vod.get("name") or "")
            pic = str(vod.get("pic") or "")
            remarks = self._strip(vod.get("remarks") or "")
            desc = str(vod.get("content") or "")
            type_name = self._strip(vod.get("type_name") or vod.get("class") or "")
            if vod.get("year"):
                year = str(vod["year"])
            if vod.get("score") is not None:
                try:
                    score_value = float(str(vod["score"]))
                    if 0 <= score_value <= 10:
                        score = str(vod["score"])
                except Exception:
                    score = ""
            sources = self._build_sources(vid, vod.get("lines") or [], related)
        else:
            hm = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", dhtml)
            if hm:
                name = self._strip(hm.group(1))
            im = re.search(r'<img[^>]+src="([^"]+)"', dhtml)
            if im:
                pic = self._decode_pic(im.group(1))
            mm = re.search(r'<meta name="description" content="([^"]*)"', dhtml)
            if mm:
                full = self._decode_entities(mm.group(1))
                desc_index = full.find("剧情简介：")
                if desc_index >= 0:
                    desc = full[desc_index + 5:].strip()
            episodes = []
            seen_ep = {}
            ep_re = re.compile(r"/detail/" + re.escape(vid) + r"-(\d+)-0\.html")
            for ep_match in ep_re.finditer(dhtml):
                ep_no = int(ep_match.group(1))
                token = "play:" + vid + ":0:" + str(ep_no)
                if token in seen_ep:
                    continue
                seen_ep[token] = True
                episodes.append("第" + str(ep_no) + "集$" + token)
            sources = []
            if episodes:
                sources.append((self.lineName, episodes))
            if related:
                rep = []
                for item in related:
                    clean = item["title"].replace("$", "").replace("#", "").strip()
                    if clean:
                        rep.append(clean + "$" + item["playUrl"])
                if rep:
                    sources.append(("相关推荐", rep))
        if not pic:
            im2 = re.search(r'<img[^>]+src="([^"]+)"', dhtml)
            if im2:
                pic = self._decode_pic(im2.group(1))
        if not sources:
            raise ValueError("未找到该视频或暂无可播放线路")
        if not name:
            name = vid
        froms = [line_name for line_name, _eps in sources]
        play_froms = [line_name for line_name, _eps in sources if line_name != "相关推荐"]
        play_urls = ["#".join(eps) for _line_name, eps in sources]
        lines = self._brand_block()
        body = self._clean_intro(desc)
        if not body:
            body = self._structured_body(name, type_name, play_froms, vid, related)
        if body:
            lines.append(body)
        vod_out = {
            "vod_id": "vod/" + vid,
            "vod_name": name,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, remarks),
            "vod_content": "\n".join(lines),
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }
        if year:
            vod_out["vod_year"] = year
        if type_name:
            vod_out["vod_class"] = type_name
        if score:
            vod_out["vod_score"] = score
        return {"list": [vod_out]}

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

    def _resolve_play_page(self, play_url):
        html_text = self._fetch(play_url, self.siteUrl + "/")
        vod = self._extract_vod(html_text) if html_text else None
        if not vod:
            return ""
        lines = vod.get("lines") or []
        if not lines:
            return ""
        primary = self._primary_line_index(lines)
        episodes = lines[primary].get("eps") or []
        if not episodes:
            return ""
        return str(episodes[0].get("u") or "")

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        value = str(id or "").strip()
        headers = {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/"
        }
        url = ""
        play_url = ""
        if value.startswith("play:"):
            parts = value.split(":")
            if len(parts) != 4:
                return {"parse": 0, "url": "", "msg": "播放参数无效"}
            vid = parts[1]
            try:
                line_idx = int(parts[2])
            except Exception:
                line_idx = 0
            try:
                ep_no = int(parts[3])
            except Exception:
                ep_no = 1
            if ep_no < 1:
                ep_no = 1
            play_url = self.siteUrl + "/detail/" + vid + "-" + str(ep_no) + "-" + str(line_idx) + ".html"
            html_text = self._fetch(play_url, self.siteUrl + "/detail/" + vid + ".html")
            vod = self._extract_vod(html_text) if html_text else None
            if vod:
                lines = vod.get("lines") or []
                if 0 <= line_idx < len(lines):
                    episodes = lines[line_idx].get("eps") or []
                    if 1 <= ep_no <= len(episodes):
                        url = str(episodes[ep_no - 1].get("u") or "")
        elif value.startswith("http"):
            if "/detail/" in value:
                play_url = value
                url = self._resolve_play_page(value)
            else:
                url = value
        else:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        if url:
            if url.startswith("//"):
                url = "https:" + url
            elif url.startswith("/"):
                url = self.siteUrl + url
            low = url.lower()
            path = urlsplit(url).path.lower()
            if ".m3u8" in low or path.endswith((".mp4", ".flv", ".mkv", ".mpd", ".ts")):
                return {"parse": 0, "url": url, "header": headers}
            if ".html" in path:
                return {"parse": 1, "playUrl": "", "url": url, "header": headers}
            result = {"parse": 0, "url": url, "header": headers}
            result["format"] = "hls"
            return result
        if play_url:
            return {"parse": 1, "playUrl": "", "url": play_url, "header": headers}
        return {"parse": 0, "url": "", "msg": "播放参数无效"}

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
