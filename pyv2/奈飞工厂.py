# 奈飞工厂 FongMi 爬虫 v1.1.0（Kavi，2026-12-03）
import base64
import gzip
import json
import re
import urllib.parse
import zlib

try:
    from base.spider import Spider as SpiderBase
except Exception:
    class SpiderBase(object):
        pass


DEFAULT_HOST = "https://www.netflixgc.com"
SITE_NAME = "奈飞工厂"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
PAGE_SIZE = 40
SEARCH_PAGE_SIZE = 10
TIMEOUT_MS = 8000
POSTER_RATIO = 0.75
PLAY_FROM = "蝴蝶专线"
LIST_API = "/index.php/ds_api/vod"
BAIDU_PROXY_PREFIX = "https://image.baidu.com/search/down?url="


CATEGORIES = [
    {
        "type_id": "1",
        "type_name": "电影",
    },
    {
        "type_id": "2",
        "type_name": "连续剧",
    },
    {
        "type_id": "24",
        "type_name": "纪录片",
    },
    {
        "type_id": "3",
        "type_name": "漫剧",
    },
    {
        "type_id": "23",
        "type_name": "综艺",
    },
    {
        "type_id": "57",
        "type_name": "直播",
    },
]


FILTER_VALUES = {
    "1": {
        "class": [
            "",
            "喜剧",
            "爱情",
            "恐怖",
            "动作",
            "科幻",
            "剧情",
            "犯罪",
            "奇幻",
            "悬疑",
            "惊悚",
            "家庭",
            "冒险",
            "同性",
            "运动",
            "战争",
            "灾难",
            "NETFLIX",
            "HBO",
            "BBC ONE",
            "HULU",
            "APPLE TV",
            "FOX"
        ],
        "area": [
            "",
            "中国",
            "大陆",
            "香港",
            "台湾",
            "美国",
            "韩国",
            "日本",
            "泰国",
            "新加坡",
            "马来西亚",
            "印度",
            "英国",
            "法国",
            "瑞典",
            "瑞士",
            "乌克兰",
            "加拿大",
            "西班牙",
            "俄罗斯",
            "其它"
        ],
        "year": [
            "",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2018",
            "2017",
            "2016",
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010",
            "2009",
            "2008",
            "2007",
            "2006",
            "2005",
            "2004",
            "2003",
            "2002",
            "2001",
            "2000",
            "1999",
            "1998",
            "1997",
            "1996",
            "1995",
            "1994",
            "1993",
            "1992",
            "1991",
            "1990",
            "其他"
        ],
        "lang": [
            "",
            "中文",
            "粤语",
            "闽南语",
            "英语",
            "日语",
            "韩语",
            "法语",
            "俄语",
            "法语",
            "德语",
            "泰语",
            "瑞典语",
            "印度语"
        ],
        "letter": [
            "",
            "A",
            "B",
            "C",
            "D",
            "E",
            "F",
            "G",
            "H",
            "I",
            "J",
            "K",
            "L",
            "M",
            "N",
            "O",
            "P",
            "Q",
            "R",
            "S",
            "T",
            "U",
            "V",
            "W",
            "X",
            "Y",
            "Z",
            "0-9"
        ]
    },
    "2": {
        "class": [
            "",
            "古装",
            "战争",
            "青春偶像",
            "喜剧",
            "爱情",
            "家庭",
            "犯罪",
            "动作",
            "奇幻",
            "剧情",
            "历史",
            "经典",
            "乡村",
            "情景",
            "商战",
            "恐怖",
            "悬疑",
            "惊悚",
            "冒险",
            "同性",
            "运动",
            "战争",
            "灾难",
            "NETFLIX",
            "HBO",
            "BBC ONE",
            "HULU",
            "APPLE TV",
            "FOX",
            "NBC",
            "其他"
        ],
        "area": [
            "",
            "中国",
            "大陆",
            "香港",
            "台湾",
            "美国",
            "韩国",
            "日本",
            "泰国",
            "新加坡",
            "马来西亚",
            "印度",
            "英国",
            "法国",
            "瑞典",
            "瑞士",
            "乌克兰",
            "加拿大",
            "西班牙",
            "俄罗斯",
            "其它"
        ],
        "year": [
            "",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2018",
            "2017",
            "2016",
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010",
            "2009",
            "2008",
            "2007",
            "2006",
            "2005",
            "2004",
            "2003",
            "2002",
            "2001",
            "2000"
        ],
        "lang": [
            "",
            "中文",
            "国语",
            "粤语",
            "闽南语",
            "英语",
            "日语",
            "韩语",
            "法语",
            "俄语",
            "法语",
            "德语",
            "泰语",
            "瑞典语",
            "印度语",
            "其它"
        ],
        "letter": [
            "",
            "A",
            "B",
            "C",
            "D",
            "E",
            "F",
            "G",
            "H",
            "I",
            "J",
            "K",
            "L",
            "M",
            "N",
            "O",
            "P",
            "Q",
            "R",
            "S",
            "T",
            "U",
            "V",
            "W",
            "X",
            "Y",
            "Z",
            "0-9"
        ]
    },
    "24": {
        "class": [
            "",
            "人物",
            "军事",
            "历史",
            "文化",
            "探索",
            "科技",
            "自然",
            "剧情",
            "纪录片",
            "NETFLIX"
        ],
        "area": [
            "",
            "美国",
            "日本",
            "韩国",
            "英国"
        ],
        "year": [
            "",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2018",
            "2017",
            "2016",
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "其他"
        ],
        "lang": [
            "",
            "英语",
            "日语",
            "韩语"
        ],
        "letter": [
            "",
            "A",
            "B",
            "C",
            "D",
            "E",
            "F",
            "G",
            "H",
            "I",
            "J",
            "K",
            "L",
            "M",
            "N",
            "O",
            "P",
            "Q",
            "R",
            "S",
            "T",
            "U",
            "V",
            "W",
            "X",
            "Y",
            "Z",
            "0-9"
        ]
    },
    "3": {
        "class": [
            "",
            "搞笑",
            "热血",
            "催泪",
            "后宫",
            "机战",
            "致郁",
            "百合",
            "推理",
            "校园",
            "音乐",
            "社团",
            "装通",
            "战斗",
            "日常",
            "恋爱",
            "冒险",
            "魔幻",
            "喜剧",
            "冒险",
            "动作",
            "奇幻",
            "剧情",
            "动画",
            "科幻",
            "NETFLIX"
        ],
        "area": [
            "",
            "日本",
            "美国",
            "其他"
        ],
        "year": [
            "",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2018",
            "2017",
            "2016",
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "2010",
            "2009",
            "2008",
            "2007",
            "2006",
            "2005",
            "2004",
            "2003",
            "2002",
            "2001",
            "2000",
            "1999",
            "1998",
            "1997",
            "1996",
            "1995",
            "1994",
            "1993",
            "1992",
            "1991",
            "1990",
            "其他"
        ],
        "lang": [
            "",
            "日语",
            "英语"
        ],
        "letter": [
            "",
            "A",
            "B",
            "C",
            "D",
            "E",
            "F",
            "G",
            "H",
            "I",
            "J",
            "K",
            "L",
            "M",
            "N",
            "O",
            "P",
            "Q",
            "R",
            "S",
            "T",
            "U",
            "V",
            "W",
            "X",
            "Y",
            "Z",
            "0-9"
        ]
    },
    "23": {
        "class": [
            "",
            "真人秀",
            "搞笑",
            "音乐",
            "冒险",
            "爱情",
            "喜剧",
            "脱口秀",
            "NETFLIX"
        ],
        "area": [
            "",
            "美国",
            "日本",
            "韩国"
        ],
        "year": [
            "",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2018",
            "2017",
            "2016",
            "2015",
            "2014",
            "2013",
            "2012",
            "2011",
            "其他"
        ],
        "lang": [
            "",
            "英语",
            "日语",
            "韩语"
        ],
        "letter": [
            "",
            "A",
            "B",
            "C",
            "D",
            "E",
            "F",
            "G",
            "H",
            "I",
            "J",
            "K",
            "L",
            "M",
            "N",
            "O",
            "P",
            "Q",
            "R",
            "S",
            "T",
            "U",
            "V",
            "W",
            "X",
            "Y",
            "Z",
            "0-9"
        ]
    },
    "57": {
        "letter": [
            "",
            "A",
            "B",
            "C",
            "D",
            "E",
            "F",
            "G",
            "H",
            "I",
            "J",
            "K",
            "L",
            "M",
            "N",
            "O",
            "P",
            "Q",
            "R",
            "S",
            "T",
            "U",
            "V",
            "W",
            "X",
            "Y",
            "Z",
            "0-9"
        ]
    }
}


DIM_NAMES = {
    "class": "类型",
    "area": "地区",
    "year": "年份",
    "lang": "语言",
    "letter": "字母",
}


def _build_filters():
    filters = {}
    for tid in (
        "1",
        "2",
        "24",
        "3",
        "23",
        "57",
    ):
        rows = []
        dims = FILTER_VALUES.get(tid) or {}
        for key in (
            "class",
            "area",
            "year",
            "lang",
            "letter",
        ):
            values = dims.get(key)
            if not values:
                continue
            options = []
            for v in values:
                n = "全部" if v == "" else v
                option = {}
                option["n"] = n
                option["v"] = v
                options.append(option)
            row = {}
            row["key"] = key
            row["name"] = DIM_NAMES[key]
            row["init"] = ""
            row["value"] = options
            rows.append(row)
        sort_options = []
        for item in (
            ("最新", "time"),
            ("最热", "hits"),
            ("评分", "score"),
        ):
            option = {}
            option["n"] = item[0]
            option["v"] = item[1]
            sort_options.append(option)
        sort_row = {}
        sort_row["key"] = "by"
        sort_row["name"] = "排序"
        sort_row["init"] = "time"
        sort_row["value"] = sort_options
        rows.append(sort_row)
        filters[tid] = rows
    return filters


def _clean_episode_name(name):
    text = str(name or "")
    text = text.replace("$", "")
    text = text.replace("#", "")
    return text.strip()


def _format_remarks(brand, meta):
    clean_meta = str(meta or "")
    clean_meta = clean_meta.strip()
    clean_meta = re.sub(
        r"[\r\n\t]+",
        " ",
        clean_meta,
    )
    clean_meta = clean_meta.strip()
    if clean_meta:
        return "%s | %s" % (
            brand,
            clean_meta,
        )
    return brand


def _brand_content(lines, site_url):
    block = []
    block.append("🦋 蝴蝶影视官方交流群：@tvshare23")
    block.append("当前主站：" + site_url)
    block.append("━" * 28)
    block.append("━" * 7)
    block.extend(lines)
    return "\n".join(block)


def _clean_synopsis(text):
    kept = []
    for line in str(text or "").split("\n"):
        cleaned = re.sub(r"导演[:：][^\n，。；]*", "", line)
        if "导演" in cleaned:
            continue
        kept.append(cleaned)
    return "\n".join(kept).strip()


def _unwrap_poster(pic):
    url = str(pic or "")
    url = url.strip()
    if not url:
        return ""
    if url.startswith(BAIDU_PROXY_PREFIX):
        inner = url[len(BAIDU_PROXY_PREFIX):]
        inner = urllib.parse.unquote(inner)
        return inner.strip()
    return url


def _strip_html(text):
    clean = re.sub(
        r"<[^>]+>",
        "",
        str(text or ""),
    )
    clean = clean.replace("&nbsp;", " ")
    clean = clean.replace("&amp;", "&")
    clean = clean.replace("&lt;", "<")
    clean = clean.replace("&gt;", ">")
    clean = clean.replace("&quot;", '"')
    clean = clean.replace("&#39;", "'")
    return clean.strip()


def _extract_json_obj(html, marker):
    idx = html.find(marker)
    if idx < 0:
        return ""
    start = html.find("{", idx)
    if start < 0:
        return ""
    depth = 0
    in_str = False
    esc = False
    i = start
    while i < len(html):
        c = html[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return html[start:i + 1]
        i += 1
    return ""


def _decrypt_play_url(enc):
    raw = str(enc or "")
    raw = raw.strip()
    if not raw:
        return ""
    try:
        decoded = base64.b64decode(raw)
    except Exception:
        return ""
    try:
        text = decoded.decode("utf-8")
    except Exception:
        return ""
    decoded_text = urllib.parse.unquote(text)
    return decoded_text.strip()


def _empty_page(page):
    return {
        "list": [],
        "page": page,
        "pagecount": 1,
        "limit": PAGE_SIZE,
        "total": 0,
    }


def _card(vod_id, vod_name, vod_pic, vod_remarks):
    card = {}
    card["vod_id"] = str(vod_id)
    card["vod_name"] = str(vod_name or "")
    card["vod_pic"] = _unwrap_poster(vod_pic)
    card["vod_remarks"] = _format_remarks(
        "蝴蝶影视",
        vod_remarks,
    )
    card["style"] = {
        "type": "rect",
        "ratio": POSTER_RATIO,
    }
    return card


class Spider(SpiderBase):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = SITE_NAME
        self.siteUrl = DEFAULT_HOST
        self.tgGroup = "https://t.me/tvshare23"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = UA
        self.options = {}
        self.extend = ""

    def init(self, extend=""):
        self.extend = extend or ""
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif extend:
            try:
                options = json.loads(extend)
            except Exception:
                options = {}
        self.options = options
        host = str(options.get("host") or "")
        host = host.strip()
        if host:
            host = host.rstrip("/")
            if host.startswith("http"):
                self.siteUrl = host
        return None

    def isVideoFormat(self, url):
        low = str(url or "")
        low = low.lower()
        return any(
            k in low
            for k in (
                ".m3u8",
                ".mp4",
                ".flv",
                ".mkv",
                ".avi",
                ".ts",
                ".mpd",
            )
        )

    def manualVideoCheck(self):
        return False

    def _fetch(self, target_url, data=None, referer="", headers_custom=None):
        if not target_url:
            return {
                "code": 0,
                "text": "",
                "bytes": b"",
                "err": "",
                "final_url": "",
            }
        if target_url.startswith("//"):
            target_url = "https:" + target_url
        elif target_url.startswith("/"):
            target_url = self.siteUrl + target_url
        headers = {
            "User-Agent": self._ua,
            "Referer": referer if referer else (self.siteUrl + "/"),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
        if headers_custom:
            headers.update(headers_custom)
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
            "cookie": True,
        }
        if data is not None:
            options["method"] = "POST"
            if isinstance(data, dict):
                options["postType"] = "form"
                options["data"] = data
                headers["X-Requested-With"] = "XMLHttpRequest"
            elif isinstance(data, bytes):
                options["body"] = list(data)
            elif isinstance(data, str):
                options["body"] = data
        last_err = ""
        for attempt in range(3):
            try:
                resp = self.net.req(target_url, options)
            except Exception as e:
                last_err = str(e)
                if attempt < 2:
                    continue
                return {
                    "code": -1,
                    "text": "",
                    "bytes": b"",
                    "err": str(e),
                    "final_url": target_url,
                }
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt < 2:
                    continue
                return {
                    "code": -1,
                    "text": "",
                    "bytes": b"",
                    "err": last_err,
                    "final_url": target_url,
                }
            code = resp.get("code", 0)
            raw = resp.get("content", b"")
            if isinstance(raw, str):
                raw = raw.encode("utf-8")
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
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
                text = raw.decode("utf-8")
            except Exception:
                text = raw.decode("latin1", errors="ignore")
            if code in (451, 403, 429) and attempt < 2:
                last_err = "HTTP %s" % code
                continue
            err = ""
            if not 200 <= code < 300:
                err = "HTTP %s" % code
            return {
                "code": code,
                "text": text,
                "bytes": raw if 200 <= code < 300 else b"",
                "err": err,
                "final_url": target_url,
            }
        return {
            "code": -1,
            "text": "",
            "bytes": b"",
            "err": last_err,
            "final_url": target_url,
        }

    def _post_list(self, tid, page, extend):
        params = {}
        params["type"] = str(tid)
        params["class"] = str(extend.get("class") or "")
        params["area"] = str(extend.get("area") or "")
        params["year"] = str(extend.get("year") or "")
        params["lang"] = str(extend.get("lang") or "")
        params["letter"] = str(extend.get("letter") or "")
        params["by"] = str(extend.get("by") or "time")
        params["page"] = str(page)
        res = self._fetch(LIST_API, data=params)
        if res["code"] != 200:
            return None
        try:
            data = json.loads(res["text"])
        except Exception:
            return None
        if not isinstance(data, dict):
            return None
        if data.get("code") != 1:
            return None
        return data

    def _parse_api_cards(self, data):
        cards = []
        items = data.get("list") or []
        for item in items:
            if not isinstance(item, dict):
                continue
            vid = item.get("vod_id")
            if vid is None:
                continue
            name = item.get("vod_name") or ""
            pic = item.get("vod_pic") or ""
            remarks = item.get("vod_remarks") or ""
            if not remarks:
                remarks = _strip_html(item.get("vod_tag") or "")
            cards.append(_card(vid, name, pic, remarks))
        return cards

    def _parse_search_cards(self, page_html):
        cards = []
        blocks = re.findall(
            r'<div class="vod-detail style-detail cor4 search-list">(.*?)</div>\s*</div>\s*</div>',
            page_html,
            re.S,
        )
        for block in blocks:
            link_m = re.search(
                r'href="/voddetail/(\d+)\.html"',
                block,
            )
            if not link_m:
                continue
            vid = link_m.group(1)
            title_m = re.search(
                r'<h3 class="slide-info-title[^>]*>(.*?)</h3>',
                block,
                re.S,
            )
            name = ""
            if title_m:
                name = _strip_html(title_m.group(1))
            pic_m = re.search(
                r'data-src="([^"]+)"',
                block,
            )
            pic = ""
            if pic_m:
                pic = pic_m.group(1)
            remarks_m = re.search(
                r'<span class="slide-info-remarks cor5">(.*?)</span>',
                block,
                re.S,
            )
            remarks = ""
            if remarks_m:
                remarks = _strip_html(remarks_m.group(1))
            cards.append(_card(vid, name, pic, remarks))
        return cards

    def _parse_detail(self, page_html, vid):
        det = {}
        det["title"] = ""
        det["poster"] = ""
        det["score"] = ""
        det["status"] = ""
        det["year"] = ""
        det["area"] = ""
        det["category"] = ""
        det["intro"] = ""
        det["sources"] = []
        det["recs"] = []
        det["has_play"] = False
        title_m = re.search(
            r'<h3 class="slide-info-title[^>]*>(.*?)</h3>',
            page_html,
            re.S,
        )
        if title_m:
            det["title"] = _strip_html(title_m.group(1))
        poster_m = re.search(
            r'detail-pic">.*?data-src="([^"]+)"',
            page_html,
            re.S,
        )
        if poster_m:
            det["poster"] = _unwrap_poster(poster_m.group(1))
        score_m = re.search(
            r'class="fraction"[^>]*>(.*?)<',
            page_html,
        )
        if score_m:
            score_text = score_m.group(1)
            det["score"] = score_text.strip()
        status_m = re.search(
            r"状态：</em><span>(.*?)</span>",
            page_html,
        )
        if status_m:
            det["status"] = _strip_html(status_m.group(1))
        year_m = re.search(
            r"年份：</em>([^<]+)",
            page_html,
        )
        if year_m:
            year_text = year_m.group(1)
            det["year"] = year_text.strip()
        area_m = re.search(
            r"地区：</em>([^<]+)",
            page_html,
        )
        if area_m:
            det["area"] = _strip_html(area_m.group(1))
        title_tag_m = re.search(
            r"<title>([^<]+)</title>",
            page_html,
        )
        if title_tag_m:
            cat_m = re.search(
                r"_([^_ ]+) -",
                title_tag_m.group(1),
            )
            if cat_m:
                category_text = cat_m.group(1)
                det["category"] = category_text.strip()
        intro_m = re.search(
            r'id="height_limit"[^>]*>([\s\S]*?)</div>',
            page_html,
            re.S,
        )
        if intro_m:
            det["intro"] = _strip_html(intro_m.group(1))
        tab_names = []
        tab_blocks = re.findall(
            r'<a class="swiper-slide">(.*?)</a>',
            page_html,
            re.S,
        )
        for tab in tab_blocks:
            name_m = re.search(
                r"&nbsp;([^<]+)",
                tab,
            )
            if name_m:
                tab_name = name_m.group(1)
                tab_names.append(tab_name.strip())
        box_blocks = re.findall(
            r'<div class="anthology-list-box[^>]*>(.*?)</ul>',
            page_html,
            re.S,
        )
        sources = []
        for index in range(len(box_blocks)):
            box = box_blocks[index]
            eps = re.findall(
                r'href="(/vodplay/\d+-\d+-\d+\.html)">([^<]+)</a>',
                box,
            )
            if not eps:
                continue
            name = ""
            if index < len(tab_names):
                name = tab_names[index]
            if not name:
                name = PLAY_FROM
            ep_list = []
            for ep in eps:
                ep_name = _clean_episode_name(ep[1])
                if not ep_name:
                    continue
                ep_url = self.siteUrl + ep[0]
                ep_list.append(ep_name + "$" + ep_url)
            if ep_list:
                sources.append((name, ep_list))
        det["sources"] = sources
        if sources:
            det["has_play"] = True
        rel = re.findall(
            r'class="public-list-exp" href="/voddetail/(\d+)\.html" title="([^"]+)"',
            page_html,
        )
        recs = []
        for item in rel:
            if item[0] == vid:
                continue
            recs.append((item[0], item[1]))
        det["recs"] = recs
        return det

    def _brand_summary(self, det, vid):
        lines = []
        intro = _clean_synopsis(det["intro"])
        if intro:
            lines.append(intro)
            return _brand_content(lines, self.siteUrl)
        lines.append("标题：" + det["title"])
        lines.append("分类：" + det["category"])
        lines.append("片源：" + PLAY_FROM)
        lines.append("编号：" + vid)
        lines.append("相关推荐：")
        index = 0
        for rec in det["recs"][:6]:
            index = index + 1
            lines.append(str(index) + ". " + rec[1])
        return _brand_content(lines, self.siteUrl)

    def _play_headers(self):
        return {
            "User-Agent": self._ua,
            "Referer": self.siteUrl + "/",
            "Origin": self.siteUrl,
        }

    def _resolve_play(self, play_url):
        res = self._fetch(play_url, referer=self.siteUrl + "/")
        if res["code"] != 200:
            return {
                "parse": 0,
                "msg": "播放页获取失败",
            }
        raw = _extract_json_obj(res["text"], "var player_aaaa")
        if not raw:
            return {
                "parse": 0,
                "msg": "播放地址解析失败",
            }
        try:
            data = json.loads(raw)
        except Exception:
            return {
                "parse": 0,
                "msg": "播放地址解析失败",
            }
        enc = data.get("url") or ""
        encrypt = data.get("encrypt")
        if encrypt == 2:
            url = _decrypt_play_url(enc)
        elif encrypt == 1:
            url = urllib.parse.unquote(str(enc or ""))
        else:
            url = str(enc or "")
        url = url.strip()
        if not url:
            return {
                "parse": 0,
                "msg": "播放地址为空",
            }
        if url.startswith("//"):
            url = "https:" + url
        if not url.startswith("http"):
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        result = {
            "parse": 0,
            "url": url,
            "header": self._play_headers(),
        }
        path = url.split("?")[0].lower()
        suffixes = (
            ".m3u8",
            ".mp4",
            ".flv",
            ".mkv",
            ".webm",
            ".ts",
            ".mpd",
            ".avi",
            ".mov",
        )
        has_suffix = False
        for suffix in suffixes:
            if path.endswith(suffix) or ".m3u8" in path:
                has_suffix = True
                break
        if not has_suffix:
            result["format"] = "hls"
        return result

    def homeContent(self, filter):
        result = {}
        result["class"] = CATEGORIES
        if filter:
            result["filters"] = _build_filters()
        return result

    def homeVideoContent(self):
        data = self._post_list("", 1, {})
        if data is None:
            return {
                "list": [],
            }
        cards = self._parse_api_cards(data)
        return {
            "list": cards,
        }

    def categoryContent(self, tid, pg, filter, extend):
        page = 1
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = {}
        if isinstance(extend, dict):
            ext = extend
        data = self._post_list(tid, page, ext)
        if data is None:
            return _empty_page(page)
        cards = self._parse_api_cards(data)
        total = data.get("total") or 0
        pagecount = data.get("pagecount") or 1
        try:
            total = int(total)
        except Exception:
            total = 0
        try:
            pagecount = int(pagecount)
        except Exception:
            pagecount = 1
        if pagecount < 1:
            pagecount = 1
        return {
            "list": cards,
            "page": page,
            "pagecount": pagecount,
            "limit": PAGE_SIZE,
            "total": total,
        }

    def searchContent(self, key, quick, pg="1"):
        page = 1
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword_raw = str(key or "")
        keyword = keyword_raw.strip()
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0,
            }
        encoded = urllib.parse.quote(keyword, safe="")
        path = (
            "/vodsearch/"
            + encoded
            + "----------"
            + str(page)
            + "---.html"
        )
        res = self._fetch(path)
        if res["code"] != 200:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0,
            }
        cards = self._parse_search_cards(res["text"])
        total = 0
        pagecount = 1
        tip_m = re.search(
            r"共(\d+)条数据,当前(\d+)/(\d+)页",
            res["text"],
        )
        if tip_m:
            try:
                total = int(tip_m.group(1))
            except Exception:
                total = 0
            try:
                pagecount = int(tip_m.group(3))
            except Exception:
                pagecount = 1
        if pagecount < 1:
            pagecount = 1
        if not cards:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0,
            }
        return {
            "list": cards,
            "page": page,
            "pagecount": pagecount,
            "limit": SEARCH_PAGE_SIZE,
            "total": total,
        }

    def _detail(self, video_id):
        if video_id is None or str(video_id) == "":
            return None, "缺少影片 ID"
        raw_text = str(video_id)
        raw = raw_text.strip()
        vid = raw
        if vid.startswith("vod@"):
            vid = vid[4:]
        if "/" in vid:
            vid = vid.rstrip("/")
            vid_parts = vid.split("/")
            vid = vid_parts[-1]
        if not vid.isdigit():
            return None, "未找到该影片"
        res = self._fetch("/voddetail/" + vid + ".html")
        if res["code"] != 200:
            return None, "未找到该影片"
        det = self._parse_detail(res["text"], vid)
        if not det["title"]:
            return None, "未找到该影片"
        if not det["has_play"]:
            return None, "未找到该影片"
        title = det["title"]
        if not title:
            title = vid
        froms = []
        url_lines = []
        for source in det["sources"]:
            froms.append(source[0])
            url_lines.append("#".join(source[1]))
        if froms:
            froms[0] = PLAY_FROM
        play_from = "$$$".join(froms)
        play_url = "$$$".join(url_lines)
        content = self._brand_summary(det, vid)
        remarks_meta = det["status"]
        if not remarks_meta:
            remarks_meta = det["score"]
        vod = {}
        vod["vod_id"] = vid
        vod["vod_name"] = title
        vod["vod_pic"] = det["poster"]
        vod["vod_bg"] = det["poster"]
        vod["vod_background"] = det["poster"]
        vod["vod_banner"] = det["poster"]
        vod["vod_year"] = det["year"]
        vod["type_name"] = det["category"]
        vod["vod_area"] = det["area"]
        vod["vod_actor"] = self.brandActor
        vod["vod_director"] = self.brandDirector
        vod["vod_remarks"] = _format_remarks(
            "蝴蝶影视",
            remarks_meta,
        )
        vod["vod_content"] = content
        vod["vod_play_from"] = play_from
        vod["vod_play_url"] = play_url
        return vod, ""

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        vods = []
        for video_id in ids:
            vod, msg = self._detail(video_id)
            if vod is None:
                return {
                    "list": [],
                    "msg": msg,
                }
            vods.append(vod)
        return {"list": vods}

    def playerContent(self, flag, id, vipFlags=None):
        pid_raw = str(id or "")
        pid = pid_raw.strip()
        if not pid:
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        play_url = pid
        if play_url.startswith("/"):
            play_url = self.siteUrl + play_url
        if not play_url.startswith("http"):
            return {
                "parse": 0,
                "msg": "播放地址无效",
            }
        return self._resolve_play(play_url)

    def action(self, action):
        return {
            "msg": "ok",
        }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain; charset=utf-8",
            "Proxy not configured",
        ]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
