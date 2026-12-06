# 看看鸭 Python蜘蛛 v1.1.0 作者：未知 日期：2026-12-03
import base64
import json
import random
import re
import time
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        pass

BRAND_NAME = "蝴蝶影视"
BRAND_ACTOR = "🦋 TG群: @tvshare23"
BRAND_DIRECTOR = "🦋 蝴蝶影视"
TG_GROUP = "https://t.me/tvshare23"
BASE = "https://www.kankanya.me"
HOST = "www.kankanya.me"
UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_1_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.1 Mobile/15E148 Safari/604.1"
VERIFY_CHARS = "PXhw7UT1B0a9kQDKZsjIASmOezxYG4CHo5Jyfg2b8FLpEvRr3WtVnlqMidu6cN"
PAGE_SIZE = 40
SEARCH_PAGE_SIZE = 16
TIMEOUT_MS = 8000

CLASSES = [
    {
        "type_id": "dianying",
        "type_name": "电影"
    },
    {
        "type_id": "juji",
        "type_name": "剧集"
    },
    {
        "type_id": "zongyi",
        "type_name": "综艺"
    },
    {
        "type_id": "dongman",
        "type_name": "动漫"
    },
]

FILTER_DATA = {
    "dianying": {
        "area": [
            "大陆",
            "香港",
            "台湾",
            "美国",
            "日本",
            "韩国",
            "英国",
            "法国",
            "德国",
            "泰国",
            "印度",
            "意大利",
            "西班牙",
            "加拿大",
            "其他"
        ],
        "class": [
            "剧情",
            "喜剧",
            "动作",
            "爱情",
            "科幻",
            "悬疑",
            "惊悚",
            "恐怖",
            "犯罪",
            "古装",
            "武侠",
            "战争",
            "历史",
            "奇幻",
            "动画",
            "冒险",
            "儿童",
            "文艺",
            "青春",
            "运动",
            "农村",
            "警匪",
            "枪战",
            "网络电影",
            "微电影",
            "经典"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "法语",
            "德语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2010"
        ],
    },
    "juji": {
        "area": [
            "内地",
            "香港",
            "台湾",
            "日本",
            "韩国",
            "美国",
            "英国",
            "泰国",
            "新加坡",
            "其他"
        ],
        "class": [
            "剧情",
            "喜剧",
            "古装",
            "动作",
            "奇幻",
            "犯罪",
            "家庭",
            "战争",
            "历史",
            "商战",
            "情景",
            "乡村",
            "网剧",
            "青春偶像",
            "经典",
            "其他"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2006",
            "2005",
            "2004"
        ],
    },
    "zongyi": {
        "area": [
            "内地",
            "港台",
            "日韩",
            "欧美"
        ],
        "class": [
            "音乐",
            "选秀",
            "访谈",
            "纪实",
            "美食",
            "旅游",
            "生活",
            "游戏互动",
            "求职",
            "情感",
            "财经",
            "曲艺",
            "播报"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2004"
        ],
    },
    "dongman": {
        "area": [
            "国产",
            "日本",
            "欧美",
            "其他"
        ],
        "class": [
            "热血",
            "科幻",
            "搞笑",
            "校园",
            "少年",
            "少女",
            "冒险",
            "动作",
            "推理",
            "机战",
            "战争",
            "情感",
            "励志",
            "亲子",
            "益智",
            "运动",
            "社会",
            "原创",
            "萝莉",
            "其他"
        ],
        "lang": [
            "国语",
            "粤语",
            "英语",
            "日语",
            "韩语",
            "闽南语",
            "其它"
        ],
        "year": [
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
            "2004"
        ],
    },
}

SLOT_OF = {
    "area": 1,
    "by": 2,
    "class": 3,
    "lang": 4,
    "year": 11
}
FILTER_TITLES = {
    "class": "类型",
    "area": "地区",
    "lang": "语言",
    "year": "年份",
    "by": "排序"
}
BY_OPTIONS = [
    ("", "默认"),
    ("time", "最新"),
    ("hits", "人气"),
    ("score", "评分")
]


def _encrypt(text):
    out = []
    for ch in text:
        idx = VERIFY_CHARS.find(ch)
        code = VERIFY_CHARS[(idx + 3) % 62] if idx >= 0 else ch
        out.append(VERIFY_CHARS[random.randrange(62)] + code + VERIFY_CHARS[random.randrange(62)])
    return base64.b64encode("".join(out).encode("utf-8")).decode("utf-8")


def _clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"').replace("&#39;", "'")
    return re.sub(r"\s+", " ", text).strip()


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def _brand_content(site_url, body):
    lines = [
        "🦋 蝴蝶影视官方交流群：@tvshare23",
        "当前主站：" + site_url,
        "━" * 28,
        "━" * 7,
    ]
    if body:
        lines.append(body)
    return "\n".join(lines)


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self._cache = {}

    def init(self, extend=""):
        self.extend = extend
        return None

    def _cookie_header(self):
        try:
            return self.net.getCookie(BASE + "/")
        except Exception:
            return ""

    def _raw(self, url, data=None, referer=None):
        headers = {
            "User-Agent": UA,
            "Accept": "text/html,application/xhtml+xml,*/*"
        }
        if referer:
            headers["Referer"] = referer
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "cookie": True
        }
        if data is not None:
            options["method"] = "POST"
            options["postType"] = "form"
            options["data"] = data
        resp = self.net.req(url, options)
        if resp.get("error"):
            raise RuntimeError(str(resp.get("error")))
        code = resp.get("code", 0)
        content = resp.get("content", "")
        if isinstance(content, bytes):
            content = content.decode("utf-8", "replace")
        return code, url, content

    def _is_verify(self, text):
        return "robot.php" in text and bool(re.findall(r'encrypt\("([^"]+)"\)', text))

    def _cached(self, url, ttl):
        now = time.time()
        hit = self._cache.get(url)
        if hit and now - hit[1] < ttl:
            return hit[0], hit[2], hit[3]
        status, final, text = self._fetch(url)
        self._cache[url] = (status, now, final, text)
        return status, final, text

    def _fetch(self, url):
        try:
            status, final, text = self._raw(url)
        except Exception:
            status, final, text = self._raw(url)
        if self._is_verify(text):
            seeds = re.findall(r'encrypt\("([^"]+)"\)', text)
            payload = {
                "value": _encrypt(final),
                "token": _encrypt(seeds[-1])
            }
            self._raw(BASE + "/robot.php", data=payload, referer=final)
            status, final, text = self._raw(url)
            if self._is_verify(text):
                raise RuntimeError("站点人机验证未通过")
        return status, final, text

    def _parse_cards(self, text):
        items = []
        seen = set()
        for m in re.finditer(r'<a[^>]+href="(/detail/[^"]+\.html)"[^>]*>(.*?)</a>', text, re.S):
            path, block = m.group(1), m.group(2)
            if path in seen:
                continue
            img = re.search(r'data-original="([^"]+)"', block)
            if not img:
                continue
            seen.add(path)
            anchor = m.group(0)
            title = re.search(r'title="([^"]+)"', anchor)
            name = title.group(1) if title else ""
            if not name:
                alt = re.search(r'alt="([^"]+)"', block)
                name = alt.group(1) if alt else ""
            note = re.search(r'module-item-note">([^<]*)<', block)
            items.append({
                "vod_id": path,
                "vod_name": name,
                "vod_pic": img.group(1),
                "vod_remarks": format_remarks("蝴蝶影视", note.group(1).strip() if note else ""),
                "style": {
                    "type": "rect",
                    "ratio": 0.75
                }
            })
        return items

    def _filters_for(self, slug):
        data = FILTER_DATA.get(slug)
        if not data:
            return []
        groups = []
        for key in ("class", "area", "lang", "year"):
            values = [{"n": "全部", "v": ""}]
            for v in data[key]:
                values.append({"n": v, "v": v})
            groups.append({
                "key": key,
                "name": FILTER_TITLES[key],
                "value": values
            })
        by_values = [{"n": n, "v": v} for v, n in BY_OPTIONS]
        groups.append({
            "key": "by",
            "name": FILTER_TITLES["by"],
            "value": by_values
        })
        return groups

    def homeContent(self, filter):
        classes = [dict(c) for c in CLASSES]
        result = {"class": classes}
        if filter:
            filters = {}
            for cls in CLASSES:
                filters[cls["type_id"]] = self._filters_for(cls["type_id"])
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        try:
            status, final, text = self._fetch(BASE + "/")
            return {"list": self._parse_cards(text)[:36]}
        except Exception as err:
            return {"list": [], "msg": "首页加载失败：%s" % err}

    def _clean_filter(self, slug, filt):
        data = FILTER_DATA.get(slug) or {}
        allowed = {}
        for key in ("class", "area", "lang", "year"):
            allowed[key] = set(data.get(key) or [])
        allowed["by"] = set(v for v, n in BY_OPTIONS)
        name2value = {}
        for key, values in allowed.items():
            for v in values:
                name2value[(key, v)] = v
        for v, n in BY_OPTIONS:
            name2value[("by", n)] = v
        clean = {}
        for key, value in (filt or {}).items():
            value = str(value or "")
            if not value:
                continue
            if value in allowed.get(key, set()):
                clean[key] = value
            elif (key, value) in name2value:
                clean[key] = name2value[(key, value)]
        return clean

    def _show_url(self, slug, page, filt):
        parts = [slug] + [""] * 11
        for key, slot in SLOT_OF.items():
            value = str((filt or {}).get(key) or "")
            if value:
                parts[slot] = value
        if int(page or 1) > 1:
            parts[8] = str(page)
        return BASE + "/show/" + "-".join(urllib.parse.quote(p, safe="") for p in parts) + ".html"

    def _pagecount(self, text, slug):
        best = 1
        for href in re.findall(r'href="(/show/[^"]+)"', text):
            parts = urllib.parse.unquote(href)[len("/show/"):-len(".html")].split("-")
            if len(parts) == 12 and parts[0] == slug and parts[8].isdigit():
                best = max(best, int(parts[8]))
        return best

    def _search_pagecount(self, text, keyword):
        best = 1
        enc = urllib.parse.quote(str(keyword or ""))
        prefix = "/search/" + enc + "-"
        for href in re.findall(r'href="(/search/[^"]+)"', text):
            if not href.startswith(prefix):
                continue
            m = re.search(r"-(\d+)-+\.html$", href)
            if m:
                best = max(best, int(m.group(1)))
        return best

    def _page_result(self, items, page, page_size, pagecount=0):
        count = len(items)
        if count == 0:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": page_size,
                "total": 0
            }
        known = pagecount if pagecount and pagecount >= 1 else 0
        if count >= page_size:
            if known:
                pc = known
                total = 0
            else:
                pc = page + 1
                total = 0
        else:
            if known and known >= page:
                pc = known
            else:
                pc = page
            if pc == page:
                total = (page - 1) * page_size + count
            else:
                total = 0
        return {
            "list": items,
            "page": page,
            "pagecount": pc,
            "limit": page_size,
            "total": total
        }

    def categoryContent(self, tid, pg, filter, extend):
        slug = str(tid or "")
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        try:
            ext = extend if isinstance(extend, dict) else {}
            merged = dict(ext) if ext else (filter if isinstance(filter, dict) else {})
            status, final, text = self._cached(self._show_url(slug, page, self._clean_filter(slug, merged)), 300)
            items = self._parse_cards(text)
            pagecount = self._pagecount(text, slug)
            if page > pagecount:
                pagecount = page
            return self._page_result(items, page, PAGE_SIZE, pagecount)
        except Exception as err:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0,
                "msg": "分类加载失败：%s" % err
            }

    def searchContent(self, key, quick, pg="1"):
        keyword = str(key or "").strip()
        try:
            page = int(str(pg))
        except Exception:
            page = 1
        if page < 1:
            page = 1
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0
            }
        try:
            url = BASE + "/search/" + urllib.parse.quote(keyword) + "-" * 10 + str(page) + "-" * 3 + ".html"
            status, final, text = self._fetch(url)
            items = self._parse_cards(text)
            pagecount = self._search_pagecount(text, keyword)
            if page > pagecount:
                pagecount = page
            return self._page_result(items, page, SEARCH_PAGE_SIZE, pagecount)
        except Exception as err:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": SEARCH_PAGE_SIZE,
                "total": 0,
                "msg": "搜索失败：%s" % err
            }

    def _detail(self, video_id):
        cid = str(video_id or "").strip()
        if not cid:
            raise RuntimeError("内容标识无效")
        url = cid if cid.startswith("http") else BASE + (cid if cid.startswith("/") else "/" + cid)
        status, final, text = self._cached(url, 600)
        h1 = re.search(r"<h1[^>]*>([^<]+)</h1>", text)
        if h1:
            name = h1.group(1).strip()
        else:
            t = re.search(r"<title>([^<]+)</title>", text)
            name = re.split(r"详情介绍|在线观看|[-_]", t.group(1))[0].strip() if t else ""
        poster = ""
        pm = re.search(r'module-info-poster.*?<img[^>]+data-original="([^"]+)"', text, re.S)
        if pm:
            poster = pm.group(1)
        meta = {}
        for m in re.finditer(r'module-info-item-title">([^<]+)</span>\s*<div class="module-info-item-content">(.*?)</div>', text, re.S):
            meta[m.group(1).replace("：", "").strip()] = _clean(m.group(2)).rstrip("/").strip()
        synopsis = ""
        for m in re.finditer(r'<div class="module-info-content">(.*?)</div>', text, re.S):
            block = _clean(m.group(1))
            if len(block) > len(synopsis):
                synopsis = block
        groups = {}
        order = []
        for m in re.finditer(r'<a[^>]+href="(/play/[^"]+\.html)"[^>]*>(.*?)</a>', text, re.S):
            path, inner = m.group(1), m.group(2)
            seg = re.search(r'-(\d+)-(\d+)\.html$', path)
            if not seg:
                continue
            sid = seg.group(1)
            ep_name = _clean(inner) or ("第%s集" % seg.group(2))
            ep_name = re.sub(r"[$#]", "", ep_name).strip() or ("第%s集" % seg.group(2))
            if sid not in groups:
                groups[sid] = []
                order.append(sid)
            if not any(e["id"] == path for e in groups[sid]):
                groups[sid].append({"name": ep_name, "id": path})
        if not order:
            raise RuntimeError("详情页未找到播放地址")
        related = []
        rel_block = ""
        m = re.search(r'<h2 class="module-title">相关推荐</h2>(.*?)</div>\s*</div>\s*</div>', text, re.S)
        if m:
            rel_block = m.group(1)
        else:
            i = text.find("相关推荐")
            if i >= 0:
                rel_block = text[i:i + 6000]
        for path, title in re.findall(r'<a href="(/detail/[^"]+\.html)" title="([^"]+)"', rel_block):
            clean = re.sub(r"[$#]", "", title).strip()
            if not clean:
                clean = path.rsplit("/", 1)[-1]
            if not any(p == path for _t, p in related):
                related.append((clean, path))
        froms = []
        urls = []
        for sid in order:
            froms.append("蝴蝶专线")
            urls.append("#".join("%s$%s" % (e["name"], e["id"]) for e in groups[sid]))
        if related:
            froms.append("相关推荐")
            urls.append("#".join("%s$%s" % (title, path) for title, path in related))
        if synopsis:
            content = _brand_content(BASE, synopsis)
        else:
            body_lines = [
                "标题：" + name,
                "分类：" + str(meta.get("类型", "")),
                "片源：" + BASE,
                "编号：" + cid,
            ]
            for title, _path in related[:6]:
                body_lines.append(title)
            content = _brand_content(BASE, "\n".join(body_lines))
        vod = {
            "vod_id": cid,
            "vod_name": name,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_remarks": format_remarks("蝴蝶影视", meta.get("集数", "")),
            "type_name": meta.get("类型", ""),
            "vod_actor": BRAND_ACTOR,
            "vod_director": BRAND_DIRECTOR,
            "vod_content": content,
            "vod_play_from": "$$$".join(froms),
            "vod_play_url": "$$$".join(urls),
            "style": {
                "type": "rect",
                "ratio": 0.75
            }
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        responses = []
        for video_id in ids:
            try:
                response = self._detail(video_id)
            except Exception as e:
                return {
                    "list": [],
                    "msg": str(e) or "详情获取失败"
                }
            responses.append(response)
        merged = []
        for response in responses:
            merged.extend(response.get("list") or [])
        return {**responses[0], "list": merged}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        pid = str(id or "").strip()
        if not pid:
            return {"parse": 0, "url": "", "msg": "播放标识无效"}
        if "/detail/" in pid:
            try:
                durl = pid if pid.startswith("http") else BASE + (pid if pid.startswith("/") else "/" + pid)
                _st, _fin, dtext = self._fetch(durl)
            except Exception as err:
                return {"parse": 0, "url": "", "msg": "详情加载失败：%s" % err}
            first = re.search(r'href="(/play/[^"]+\.html)"', dtext)
            if not first:
                return {"parse": 0, "url": "", "msg": "未找到播放地址"}
            pid = first.group(1)
        url = pid if pid.startswith("http") else BASE + (pid if pid.startswith("/") else "/" + pid)
        try:
            status, final, text = self._fetch(url)
        except Exception as err:
            return {"parse": 0, "url": "", "msg": "播放页加载失败：%s" % err}
        m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*</script>", text, re.S)
        if not m:
            return {"parse": 0, "url": "", "msg": "未找到播放数据"}
        try:
            data = json.loads(m.group(1))
        except Exception as err:
            return {"parse": 0, "url": "", "msg": "播放数据解析失败：%s" % err}
        raw = str(data.get("url") or "")
        if not raw:
            return {"parse": 0, "url": "", "msg": "播放地址为空"}
        if raw.startswith("http") and (".m3u8" in raw or ".mp4" in raw):
            return {"parse": 0, "url": raw, "header": {"User-Agent": UA, "Referer": BASE + "/"}}
        real = self._decode_vid(raw)
        if "baidu.com/404" in real or real.endswith("/404.mp4"):
            real = ""
        if real.startswith("http") and ".m3u8" not in real.lower():
            return {"parse": 0, "url": real, "header": {"User-Agent": UA, "Referer": BASE + "/"}}
        if real.startswith("http"):
            tok = self._b64url(real)
            return {
                "parse": 0,
                "url": self.proxyUrl({
                    "act": "pl",
                    "u": tok
                }),
                "header": {"User-Agent": UA}
            }
        relay = self._page_relay(raw)
        page_url = relay or (BASE + "/kkyplayer/index.php?vid=" + urllib.parse.quote(raw, safe=""))
        hdr = {"User-Agent": UA, "Referer": final}
        ck = self._cookie_header()
        if ck:
            hdr["Cookie"] = ck
        return {"parse": 1, "url": page_url, "header": hdr}

    def _page_relay(self, enc):
        return self.proxyUrl({
            "act": "kky",
            "vid": str(enc)
        })

    def _b64url(self, text):
        return base64.urlsafe_b64encode(str(text).encode("utf-8")).decode("ascii").rstrip("=")

    def _b64url_decode(self, token):
        pad = "=" * (-len(str(token)) % 4)
        return base64.urlsafe_b64decode(str(token) + pad).decode("utf-8", "replace")

    def proxy(self, params):
        if not isinstance(params, dict):
            params = {}
        act = str(params.get("act", "") or "")
        if act == "pl":
            return self._proxy_pl(str(params.get("u", "") or ""))
        if act == "sg":
            return self._proxy_sg(str(params.get("u", "") or ""))
        if act == "kky":
            return self._proxy_kky(str(params.get("vid", "") or ""))
        return [404, "text/plain", b""]

    def _proxy_pl(self, token):
        if not token:
            return [400, "text/plain", b"missing u"]
        try:
            target = self._b64url_decode(token)
        except Exception:
            return [400, "text/plain", b"bad u"]
        if not target.startswith("http"):
            return [400, "text/plain", b"bad u"]
        headers = {
            "User-Agent": UA,
            "Referer": BASE + "/"
        }
        try:
            resp = self.net.req(target, {
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "cookie": True
            })
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        if resp.get("error"):
            return [502, "text/plain", b"proxy fetch failed"]
        if not 200 <= resp.get("code", 0) < 300:
            return [502, "text/plain", b"proxy upstream error"]
        text = resp.get("content", "")
        if isinstance(text, bytes):
            text = text.decode("utf-8", "replace")
        if "#EXTM3U" not in text:
            return [502, "text/plain", b"not m3u8"]
        if "#EXT-X-STREAM-INF" in text:
            uris = [x for x in text.splitlines() if x and not x.startswith("#")]
            if uris:
                child = urllib.parse.urljoin(target, uris[0])
                try:
                    resp2 = self.net.req(child, {
                        "headers": headers,
                        "timeout": TIMEOUT_MS,
                        "cookie": True
                    })
                    if resp2.get("code", 0) == 200 and not resp2.get("error"):
                        child_text = resp2.get("content", "")
                        if isinstance(child_text, bytes):
                            child_text = child_text.decode("utf-8", "replace")
                        if "#EXTM3U" in child_text:
                            text = child_text
                            target = child
                except Exception:
                    pass
        lines = []
        for ln in text.splitlines():
            if ln and not ln.startswith("#"):
                full = urllib.parse.urljoin(target, ln)
                tok = self._b64url(full)
                lines.append(self.proxyUrl({
                    "act": "sg",
                    "u": tok
                }))
            else:
                lines.append(ln)
        body = ("\n".join(lines) + "\n").encode("utf-8")
        return [200, "application/vnd.apple.mpegurl", body]

    def _proxy_sg(self, token):
        if not token:
            return [400, "text/plain", b"missing u"]
        try:
            target = self._b64url_decode(token)
        except Exception:
            return [400, "text/plain", b"bad u"]
        if not target.startswith("http"):
            return [400, "text/plain", b"bad u"]
        headers = {
            "User-Agent": UA,
            "Referer": BASE + "/"
        }
        try:
            resp = self.net.req(target, {
                "headers": headers,
                "timeout": TIMEOUT_MS,
                "buffer": 3,
                "cookie": True
            })
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        if resp.get("error"):
            return [502, "text/plain", b"proxy fetch failed"]
        if not 200 <= resp.get("code", 0) < 300:
            return [502, "text/plain", b"proxy upstream error"]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20 * 1024 * 1024:
            return [502, "text/plain", b"body over 20MiB"]
        ctype = "application/octet-stream"
        for key, value in (resp.get("headers") or {}).items():
            if str(key).lower() == "content-type":
                if isinstance(value, list):
                    ctype = value[0] if value else ctype
                else:
                    ctype = str(value)
                break
        return [200, ctype, raw]

    def _proxy_kky(self, enc):
        if not enc:
            return [404, "text/plain", b""]
        try:
            _st, _fin, html = self._fetch(BASE + "/kkyplayer/index.php?vid=" + urllib.parse.quote(enc, safe=""))
        except Exception:
            return [502, "text/plain", b"proxy fetch failed"]
        html = html.replace('src="/', 'src="%s/' % BASE).replace("src='/'", "")
        html = html.replace('href="/', 'href="%s/' % BASE)
        body = html.encode("utf-8")
        return [200, "text/html; charset=utf-8", body]

    def _decode_vid(self, enc):
        key = "vid:" + str(enc)
        hit = self._cache.get(key)
        if hit:
            return hit[0]
        for _attempt in range(2):
            real = self._decode_once(enc)
            if real.startswith("http"):
                self._cache[key] = (real, time.time(), real, real)
                return real
            self.net.sleep(250)
        return ""

    def _decode_once(self, enc):
        try:
            resp = self.net.req(BASE + "/kkyplayer/api.php", {
                "method": "POST",
                "postType": "form",
                "data": {"vid": enc},
                "headers": {
                    "User-Agent": UA,
                    "Referer": BASE + "/"
                },
                "timeout": TIMEOUT_MS,
                "cookie": True
            })
            if resp.get("error"):
                return ""
            data = json.loads(resp.get("content") or "")
            text = str((data.get("data") or {}).get("url") or "")
            if not text:
                return ""
            raw = base64.b64decode(text + "=" * (-len(text) % 4)).decode("utf-8", "replace")
            out = []
            for i in range(0, len(raw) - 2, 3):
                ch = raw[i + 1]
                idx = VERIFY_CHARS.find(ch)
                out.append(VERIFY_CHARS[(idx - 3) % 62] if idx >= 0 else ch)
            return "".join(out)
        except Exception:
            return ""

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
