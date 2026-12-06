# 独播库 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import gzip
import zlib
import time
import base64
import random
import string
import urllib.parse
from urllib.parse import quote, urlsplit, urlencode

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 48
COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    CLASSES = [
        ("1", "电影"), ("2", "连续剧"), ("3", "综艺"), ("4", "动漫")
    ]
    FILTERS = {
        "1": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "香港", "台湾", "韩国", "日本", "欧美", "泰国"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "class",
                "剧情",
                [
                    "", "喜剧", "爱情", "动作", "科幻", "悬疑", "惊悚", "恐怖", "战争", "犯罪", "纪录片", "剧情",
                    "歌舞", "家庭", "历史", "奇幻", "冒险", "传记", "动画", "短片"
                ]
            ),
            (
                "lang",
                "语言",
                [
                    "", "国语", "粤语", "英语", "韩语", "日语", "泰语"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "更早"
                ]
            ),
        ],
        "2": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "香港", "台湾", "韩国", "日本", "新加坡", "泰国"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "class",
                "剧情",
                [
                    "", "悬疑", "武侠", "科幻", "都市", "爱情", "古装", "战争", "青春", "偶像", "喜剧", "家庭",
                    "奇幻", "剧情", "乡村", "年代", "警匪", "谍战", "历险", "罪案", "宫廷", "经典", "动作", "惊悚",
                    "历史", "穿越", "同性"
                ]
            ),
            (
                "lang",
                "语言",
                [
                    "", "国语", "粤语", "韩语", "泰语", "日语"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "2020", "更早"
                ]
            ),
        ],
        "3": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "香港", "台湾", "韩国", "日本", "欧美"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "更早"
                ]
            ),
        ],
        "4": [
            (
                "area",
                "地区",
                [
                    "", "大陆", "日本", "欧美", "韩国"
                ]
            ),
            (
                "order",
                "排序",
                [
                    "", "人气", "评分"
                ]
            ),
            (
                "year",
                "年份",
                [
                    "", "2026", "2025", "2024", "2023", "2022", "2021", "更早"
                ]
            ),
        ],
    }

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "独播库"
        self.siteUrl = "https://api.dbokutv.com"
        self.referer = "https://www.dbku.tv/"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        self.playUa = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"
        self.playHeaders = {
            "User-Agent": self.playUa,
            "origin": "https://w.duboku.io",
            "referer": "https://w.duboku.io/",
            "priority": "u=1, i"
        }
        self.posterRatio = 1.78
        self.options = {}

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

    def _enc(self, value):
        return quote(str(value if value is not None else ""), safe="")

    def _decode_body(self, raw, resp_headers):
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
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
        return raw.decode("utf-8", errors="ignore")

    def _fetch(self, url):
        headers = {
            "User-Agent": self.ua,
            "Referer": self.referer,
            "Accept": "application/json",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        last = ""
        for attempt in range(2):
            code = 0
            text = ""
            try:
                resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                resp = None
            if resp is not None and not resp.get("error"):
                code = resp.get("code", 0) or 0
                raw = resp.get("content") or b""
                if isinstance(raw, str):
                    raw = raw.encode("utf-8", "ignore")
                text = self._decode_body(raw, resp.get("headers") or {})
                if code != 429 and code < 500:
                    return code, text
                last = text
            if attempt == 0:
                self.net.sleep(500)
        return 0, last

    def _decode(self, value):
        if not isinstance(value, str):
            return ""
        stripped = value.strip("'\"")
        if not stripped:
            return ""
        b64 = ""
        for i in range(0, len(stripped), 10):
            b64 += stripped[i:i + 10][::-1]
        b64 = b64.replace(".", "=")
        b64 += "=" * ((4 - len(b64) % 4) % 4)
        try:
            return base64.b64decode(b64).decode("utf-8")
        except Exception:
            return ""

    def _decode_required(self, value, field):
        result = self._decode(value)
        if not result:
            raise ValueError("decode failed: " + field)
        return result

    def _rand_str(self, length):
        alphabet = string.ascii_letters + string.digits
        return "".join(random.choice(alphabet) for _ in range(length))

    def _sign(self, url):
        number = random.randint(0, 800000000)
        pair = str(number + 100000000) + str(900000000 - number)
        timestamp = str(int(time.time()))
        interleaved = ""
        count = min(len(pair), len(timestamp))
        for i in range(count):
            interleaved += pair[i] + timestamp[i]
        interleaved += pair[count:] + timestamp[count:]
        ssid = base64.b64encode(interleaved.encode("utf-8")).decode("utf-8").replace("=", ".")
        params = {"sign": self._rand_str(60), "token": self._rand_str(38), "ssid": ssid}
        sep = "&" if "?" in url else "?"
        return url + sep + urlencode(params)

    def _request(self, path, query=None):
        url = self._sign(self.siteUrl + path)
        if query:
            url += "&" + urlencode(query)
        code, text = self._fetch(url)
        if code < 200 or code >= 300:
            raise ValueError("HTTP %s" % code)
        data = json.loads(text)
        if not isinstance(data, (dict, list)):
            raise ValueError("bad json")
        return data

    def _clean(self, value):
        text = str(value if value is not None else "")
        text = re.sub(r"<[^>]+>", "", text)
        text = text.replace("&amp;", "&").replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">")
        return re.sub(r"\s+", " ", text).strip()

    def _api_path(self, value):
        if not isinstance(value, str) or not value.startswith("/") or value.startswith("//") or "?" in value or "#" in value:
            raise ValueError("bad resource path")
        return value

    def _parse_names(self, value):
        if isinstance(value, list):
            parts = value
        else:
            parts = re.split(r"[,，/、\s]+", str(value or ""))
        out = []
        seen = set()
        for raw in parts:
            name = self._clean(raw)
            if name and name not in seen:
                seen.add(name)
                out.append(name)
        return out

    def _card(self, row):
        if not isinstance(row, dict):
            return None
        raw_id = row.get("DId") if row.get("DId") is not None else row.get("DuId")
        vid = self._decode(raw_id)
        if not vid:
            return None
        title = self._clean(row.get("Name") or "")
        if not title:
            title = "作品 " + vid
        poster = self._decode(row.get("TnId")) or ""
        tag = self._clean(row.get("Tag") or "")
        return {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_remarks": format_remarks(self.brandName, tag),
            "style": {"type": "rect", "ratio": self.posterRatio}
        }

    def _cards(self, rows):
        out = []
        seen = set()
        for row in rows or []:
            card = self._card(row)
            if card and card["vod_id"] not in seen:
                seen.add(card["vod_id"])
                out.append(card)
        return out

    def _total_pages(self, data):
        if not isinstance(data, dict) or not isinstance(data.get("PaginationList"), list):
            return None
        total = None
        for entry in data.get("PaginationList"):
            if not isinstance(entry, dict):
                continue
            candidate = None
            if entry.get("Type") == "StartEnd":
                raw_pid = entry.get("PId") if entry.get("PId") is not None else entry.get("PuId")
                parts = self._decode(raw_pid).split("-")
                if len(parts) > 8:
                    try:
                        candidate = int(parts[8])
                    except Exception:
                        candidate = None
            elif entry.get("Type") == "ShortPage":
                name_parts = self._clean(entry.get("Name") or "").split("/")
                if len(name_parts) > 1:
                    try:
                        candidate = int(name_parts[1])
                    except Exception:
                        candidate = None
            if isinstance(candidate, int) and candidate > 0:
                total = max(total or 0, candidate)
        return total

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _result(self, data, page):
        cards = self._cards(data.get("VodList") or [])
        total_pages = self._total_pages(data)
        if total_pages is not None and page > total_pages:
            return self._empty(page)
        if not cards:
            return self._empty(page)
        pagecount = total_pages or page
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _filter_rows(self, tid):
        rows = []
        for key, name, values in self.FILTERS.get(str(tid), []):
            rows.append({
                "key": key,
                "name": name,
                "init": "",
                "value": [{"n": "全部" if v == "" else v, "v": v} for v in values]
            })
        return rows

    def homeContent(self, filter):
        classes = [{"type_id": tid, "type_name": name} for tid, name in self.CLASSES]
        result = {"class": classes}
        if filter:
            result["filters"] = {}
            for tid, name in self.CLASSES:
                result["filters"][tid] = self._filter_rows(tid)
        return result

    def _home_data(self):
        data = self._request("/home")
        if not isinstance(data, list):
            raise ValueError("bad home data")
        all_vods = []
        for sec in data:
            if isinstance(sec, dict) and isinstance(sec.get("VodList"), list):
                all_vods.extend(sec["VodList"])
        return all_vods

    def homeVideoContent(self):
        try:
            return {"list": self._cards(self._home_data())}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tid = str(tid or "1")
        if tid not in self.FILTERS:
            return self._empty(page)
        ext = extend if isinstance(extend, dict) else {}

        def pick(key):
            allowed = None
            for k, n, values in self.FILTERS[tid]:
                if k == key:
                    allowed = values
                    break
            cand = str(ext.get(key) or "")
            if allowed is not None and cand in allowed:
                return cand
            return ""

        area = self._enc(pick("area"))
        order = self._enc(pick("order"))
        cl = self._enc(pick("class"))
        lang = self._enc(pick("lang"))
        year = self._enc(pick("year"))
        page_str = "" if page == 1 else str(page)
        path = "/vodshow/" + tid + "-" + area + "-" + order + "-" + cl + "-" + lang + "----" + page_str + "---" + year
        try:
            data = self._request(path)
        except Exception:
            return self._empty(page)
        if not isinstance(data, dict):
            return self._empty(page)
        return self._result(data, page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        if page > 1:
            return self._empty(page)
        keyword = self._clean(key or "")
        if not keyword:
            return self._empty(page)
        try:
            data = self._request("/vodsearch", {"wd": keyword})
        except Exception:
            return self._empty(page)
        if not isinstance(data, list):
            return self._empty(page)
        cards = self._cards(data)
        if not cards:
            return self._empty(page)
        return {"list": cards, "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _banned(self, text):
        if "导演" in text or "解析汇聚" in text:
            return True
        return COUNT_RE.search(text) is not None

    def _summary_body(self, desc_raw, title, genres, vid):
        kept = []
        for raw_line in str(desc_raw or "").split("\n"):
            line = self._clean(raw_line)
            if not line:
                continue
            if line in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
                continue
            if self._banned(line):
                continue
            kept.append(line)
        joined = " ".join(kept)
        joined = re.sub(r"\s+", " ", joined).strip()
        if joined and not self._banned(joined):
            return joined
        parts = ["标题：%s" % title]
        if genres:
            parts.append("分类：%s" % "、".join(genres))
        parts.append("片源：%s" % self.lineName)
        parts.append("编号：%s" % vid)
        cleaned_parts = []
        for part in parts:
            seg = re.sub(r"\s+", " ", part).strip()
            seg = seg.replace("导演", "导·演")
            if not seg:
                continue
            if COUNT_RE.search(seg) or "解析汇聚" in seg or "导演" in seg:
                continue
            cleaned_parts.append(seg)
        return " · ".join(cleaned_parts)

    def _detail(self, video_id):
        try:
            vid = self._api_path(str(video_id or ""))
        except Exception:
            raise ValueError("视频编号无效")
        try:
            data = self._request(vid)
        except ValueError as e:
            if str(e) == "HTTP 404":
                raise ValueError("未找到该视频")
            raise RuntimeError("详情请求失败")
        except Exception:
            raise RuntimeError("详情请求失败")
        if not isinstance(data, dict) or not isinstance(data.get("Playlist"), list):
            raise RuntimeError("详情数据异常")
        episodes = []
        seen = set()
        for entry in data.get("Playlist"):
            if not isinstance(entry, dict):
                continue
            try:
                ep_path = self._api_path(self._decode_required(entry.get("VId"), "episode path"))
            except Exception:
                continue
            if ep_path in seen:
                continue
            seen.add(ep_path)
            ep_name = self._clean(entry.get("EpisodeName") or "") or "播放"
            ep_name = ep_name.replace("$", "").replace("#", "").strip() or "播放"
            episodes.append((ep_name, ep_path))
        title = self._clean(data.get("Name") or "")
        if not title:
            raise RuntimeError("详情数据异常")
        if not episodes:
            raise RuntimeError("该视频暂无可播放线路")
        parts = []
        for ep_name, ep_path in episodes:
            value = json.dumps({"path": ep_path}, separators=(",", ":"))
            parts.append("%s$%s" % (ep_name, value))
        genres = []
        seen_g = set()
        for raw in self._parse_names(data.get("Genre")) + self._parse_names(data.get("Scenario")) + self._parse_names(data.get("Language")):
            if raw not in seen_g:
                seen_g.add(raw)
                genres.append(raw)
        lines = self._brand_block()
        body = self._summary_body(data.get("Description") or "", title, genres, vid)
        if body:
            lines.append(body)
        poster = self._decode(data.get("TnId")) or ""
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "正片"),
            "vod_content": "\n".join(lines),
            "vod_play_from": self.lineName,
            "vod_play_url": "#".join(parts)
        }
        if genres:
            vod["type_name"] = "、".join(genres)
        if data.get("ReleaseYear"):
            vod["vod_year"] = str(data.get("ReleaseYear"))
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
        text = str(id or "").strip()
        ref = {}
        if text.startswith("{"):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, dict):
                    ref = parsed
            except Exception:
                ref = {}
        ep_path = str(ref.get("path") or "")
        if not ep_path and text and not text.startswith("{"):
            ep_path = text
        try:
            ep_path = self._api_path(ep_path)
            data = self._request(ep_path)
            url = self._decode_required(data.get("HId"), "play url")
        except Exception:
            return {"parse": 0, "url": "", "msg": "播放地址获取失败"}
        if not re.match(r"^https?://[^/\s]+", url, re.I):
            return {"parse": 0, "url": "", "msg": "播放地址获取失败"}
        result = {"parse": 0, "url": url, "header": dict(self.playHeaders)}
        path = urlsplit(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
