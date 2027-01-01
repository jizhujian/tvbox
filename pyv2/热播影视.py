# 热播影视 FongMi 爬虫 v1.0.0（蝴蝶影视，2026-12-28）
DEFAULT_EXT = {'_site': '热播影视', 'adapter': 'apprj', 'url': 'http://v.rbotv.cn'}
import hashlib


import json


import random


import re


import time


try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


UA = (
    "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/158.0.0.0 Mobile Safari/537.36"
)


BRAND = "蝴蝶影视"


ADAPTERS = {'apprj': 'apprj'}


SITE_NAMES = {'apprj': '热播影视'}


RATIOS = {'apprj': 0.75}


MEDIA_RE = re.compile(
    r"\.(?:m3u8|mp4|flv|mkv|ts|mov|avi|webm|m4s|mpd)(?:[?#]|$)",
    re.I,
)


def clean(value):
    text = str(value or "")
    text = re.sub(r"<script[\s\S]*?</script>", "", text, flags=re.I)
    text = re.sub(r"<style[\s\S]*?</style>", "", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("&nbsp;", " ").replace("&amp;", "&")
    text = text.replace("&quot;", '"').replace("&#39;", "'")
    return re.sub(r"\s+", " ", text).strip()


def remarks(meta):
    text = clean(meta)
    if text:
        return BRAND + " | " + text
    return BRAND


def episode_name(value):
    name = clean(value).replace("$", "").replace("#", "")
    return name or "正片"


def page_of(value):
    try:
        number = int(str(value))
    except Exception:
        number = 1
    return number if number > 0 else 1


def trim_slash(value):
    return re.sub(r"/+$", "", str(value or ""))


def random_hex(length):
    return "".join(
        random.choice("0123456789abcdef") for _ in range(length)
    )


def md5_hex(value):
    if isinstance(value, bytes):
        data = value
    else:
        data = str(value).encode("utf-8")
    return hashlib.md5(data).hexdigest()


def json_text(value):
    return json.dumps(
        value, ensure_ascii=False, separators=(",", ":")
    )


def first_value(row, keys):
    for key in keys:
        value = (row or {}).get(key)
        if value is not None:
            return value
    return ""


def card_fields(row, id_key="vod_id"):
    row = row or {}
    vod_id = first_value(row, [
        id_key, "vod_id", "vodId", "id", "sid", "video_id",
        "videoId", "content_id", "contentId", "subject_id",
        "subjectId",
    ])
    return {
        "vod_id": str(vod_id),
        "vod_name": str(first_value(
            row, ["vod_name", "vodName", "name", "title"])),
        "vod_pic": str(first_value(row, [
            "vod_pic", "vodPic", "pic", "coverImg", "poster_url"])),
        "vod_remarks": str(first_value(row, [
            "vod_remarks", "remarks", "remark", "updateRemark"])),
    }


def vod_fields(row):
    row = row or {}
    result = card_fields(row)
    result.update({
        "vod_year": str(first_value(row, ["vod_year", "year"])),
        "vod_area": str(first_value(row, ["vod_area", "area"])),
        "vod_actor": str(first_value(row, ["vod_actor", "actor"])),
        "vod_director": str(first_value(
            row, ["vod_director", "director"])),
        "vod_content": str(first_value(row, [
            "vod_content", "content", "intro", "description"])),
        "vod_class": str(first_value(row, ["vod_class", "class", "tag"])),
    })
    return result


class Spider(BaseSpider):
    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass
        self.adapter = ""
        self.settings = {}
        self.site_name = BRAND
        self.state = {}

    def init(self, extend=""):
        self.settings = self._parse_settings(extend) or dict(DEFAULT_EXT)
        raw = str(
            self.settings.get("adapter")
            or self.settings.get("provider")
            or self.settings.get("name")
            or ""
        )
        name = re.sub(r"^csp_", "", raw, flags=re.I)
        name = re.sub(r"[^a-z0-9]", "", name, flags=re.I).lower()
        self.adapter = ADAPTERS.get(name, "")
        if not self.adapter:
            raise RuntimeError(
                "不支持 ext.adapter: "
                + (name or "(空)")
            )
        self.site_name = str(
            self.settings.get("_site")
            or SITE_NAMES.get(self.adapter, BRAND)
        )
        self.state = {}
        return None

    def _parse_settings(self, extend):
        if isinstance(extend, dict):
            return dict(extend)
        text = str(extend or "").strip()
        if not text:
            return {}
        try:
            value = json.loads(text)
        except Exception:
            return {"site": text}
        if isinstance(value, dict):
            return value
        return {"site": text}

    def _ensure(self):
        if not self.adapter:
            raise RuntimeError("蜘蛛尚未 init")

    def _raw_req(self, url, headers=None, method="GET", data=None,
                 buffer=0, redirect=True):
        options = {
            "headers": headers or {"User-Agent": UA},
            "timeout": 8000,
        }
        if not redirect:
            options["redirect"] = 0
        if method != "GET":
            options["method"] = method
        if data is not None:
            if isinstance(data, (bytes, bytearray)):
                options["body"] = list(bytes(data))
            else:
                options["body"] = data
        if buffer:
            options["buffer"] = buffer
        return self.net.req(url, options)

    def _req(self, url, headers=None, method="GET", data=None,
             buffer=0):
        response = self._raw_req(url, headers, method, data, buffer)
        if response.get("error"):
            raise RuntimeError(str(response.get("error")))
        code = int(response.get("code") or 200)
        if code < 200 or code >= 400:
            raise RuntimeError("HTTP " + str(code) + ": " + url)
        return response

    def _text(self, url, headers=None, method="GET", data=None):
        response = self._req(url, headers, method, data)
        content = response.get("content")
        if isinstance(content, bytes):
            return content.decode("utf-8", "ignore")
        if isinstance(content, (dict, list)):
            return json_text(content)
        return "" if content is None else str(content)

    def _json(self, url, headers=None, method="GET", data=None):
        raw = self._text(url, headers, method, data)
        try:
            return json.loads(raw)
        except Exception:
            raise RuntimeError("接口未返回 JSON: " + url)

    def _site_host(self):
        return trim_slash(self.settings.get('url') or self.settings.get('host') or '')
        return ''

    def _pic(self, url, referer=""):
        pic = str(url or "").strip()
        if not pic.startswith("http"):
            return pic
        try:
            return self.proxyUrl({
                "type": "img",
                "url": pic,
                "referer": referer or self._site_host(),
            })
        except Exception:
            return pic

    def _card(self, vod_id, name, pic, meta="", referer=""):
        return {
            "vod_id": str(vod_id or ""),
            "vod_name": clean(name),
            "vod_pic": self._pic(pic, referer),
            "vod_remarks": remarks(meta),
            "style": {
                "type": "rect",
                "ratio": RATIOS.get(self.adapter, 0.75),
            },
        }

    def _card_row(self, row, id_key="vod_id", referer=""):
        fields = card_fields(row, id_key)
        return self._card(
            fields["vod_id"], fields["vod_name"],
            fields["vod_pic"], fields["vod_remarks"], referer,
        )

    def _page(self, rows, pg, pagecount=None, limit=None,
              total=None):
        rows = rows or []
        count = pagecount if pagecount is not None else pg
        if count < 1:
            count = 1
        return {
            "list": rows,
            "page": int(pg),
            "pagecount": int(count),
            "limit": int(limit) if limit else (len(rows) or 20),
            "total": int(total) if total is not None else len(rows),
        }

    def _detail_vod(self, vod_id, name, pic, content, play_from,
                    play_url, year="", area="", actor="",
                    meta="", type_name="", referer=""):
        host = referer or self._site_host()
        body = clean(content).replace("导演", "")
        brand_block = "\n".join([
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + str(host or ""),
            "━" * 28,
        ])
        if body:
            vod_content = brand_block + "\n" + body[:2000]
        else:
            vod_content = "\n".join([
                brand_block,
                "标题: " + clean(name),
                "分类: " + self.site_name,
                "片源: " + self.site_name,
                "编号: " + str(vod_id or "")[:120],
            ])
        actor_text = clean(actor)
        if actor_text:
            vod_actor = actor_text + " 🦋 TG群: @tvshare23"
        else:
            vod_actor = "🦋 TG群: @tvshare23"
        pure_pic = str(pic or "")
        return {
            "vod_id": str(vod_id or ""),
            "vod_name": clean(name),
            "vod_pic": self._pic(pure_pic, host),
            "vod_bg": pure_pic,
            "vod_background": pure_pic,
            "vod_banner": pure_pic,
            "vod_year": str(year or ""),
            "vod_area": clean(area),
            "vod_actor": vod_actor,
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": vod_content,
            "vod_remarks": remarks(meta or self.site_name),
            "type_name": clean(type_name) or self.site_name,
            "vod_play_from": play_from,
            "vod_play_url": play_url,
            "style": {
                "type": "rect",
                "ratio": RATIOS.get(self.adapter, 0.75),
            },
        }

    def _detail_row(self, row, vod_id, play_from, play_url,
                    referer=""):
        fields = vod_fields(row)
        return self._detail_vod(
            vod_id, fields["vod_name"], fields["vod_pic"],
            fields["vod_content"], play_from, play_url,
            year=fields["vod_year"], area=fields["vod_area"],
            actor=fields["vod_actor"],
            meta=fields["vod_remarks"],
            type_name=fields["vod_class"], referer=referer,
        )

    def _player(self, url, headers=None):
        value = str(url or "")
        if not re.match(r"https?://", value, re.I):
            raise RuntimeError("播放地址不是有效 HTTP URL")
        result = {
            "parse": 0,
            "url": value,
            "header": headers or {"User-Agent": UA},
        }
        if not MEDIA_RE.search(value):
            joiner = "&" if "?" in value else "?"
            result["url"] = value + joiner + "format=.m3u8"
        return result

    def homeContent(self, filter):
        self._ensure()
        result = self._apprj_home()
        return {'class': result.get('class', []), 'filters': result.get('filters', {})}

    def homeVideoContent(self):
        self._ensure()
        return {'list': []}
        return {'list': self._jianpian_home_vod()}

    def categoryContent(self, tid, pg, filter, extend):
        self._ensure()
        page = page_of(pg)
        extend = extend if isinstance(extend, dict) else {}
        tid = str(tid or '')
        return self._apprj_category(tid, page, extend)
        return self._jianpian_category(tid, page, extend)

    def searchContent(self, key, quick, pg='1'):
        self._ensure()
        page = page_of(pg)
        keyword = str(key or '')
        return self._apprj_search(keyword, page)
        return self._jianpian_search(keyword, page)

    def detailContent(self, ids):
        self._ensure()
        if not ids:
            return {"list": []}
        try:
            items = []
            for vod_id in ids:
                item = self._detail_one(str(vod_id or ""))
                if not item:
                    raise RuntimeError(
                        "详情不存在: " + str(vod_id or "")
                    )
                items.append(item)
            return {"list": items}
        except Exception as error:
            return {"list": [], "msg": str(error)}

    def _detail_one(self, vod_id):
        return self._apprj_detail(vod_id)
        return self._jianpian_detail(vod_id)

    def playerContent(self, flag, id, vipFlags):
        self._ensure()
        value = str(id or '')
        flag = str(flag or '')
        return self._apprj_play(value)
        return self._jianpian_play(value)

    def proxy(self, params):
        url = str((params or {}).get("url") or "")
        referer = str((params or {}).get("referer") or "")
        if not url.startswith("http"):
            return [404, "text/plain", b"", {}]
        headers = {"User-Agent": UA}
        if referer:
            headers["Referer"] = referer
        try:
            response = self.net.req(url, {
                "headers": headers,
                "timeout": 8000,
                "buffer": 3,
            })
        except Exception as error:
            return [502, "text/plain",
                    str(error).encode("utf-8"), {}]
        if response.get("error"):
            return [502, "text/plain",
                    str(response.get("error")).encode("utf-8"), {}]
        code = int(response.get("code") or 200)
        body = response.get("content") or b""
        if isinstance(body, str):
            body = body.encode("utf-8", "ignore")
        if code >= 400 or not body:
            return [code if code >= 400 else 502,
                    "text/plain", body, {}]
        if len(body) > 20 * 1024 * 1024:
            return [413, "text/plain", b"", {}]
        mime = ""
        if body[:3] == b"\xff\xd8\xff":
            mime = "image/jpeg"
        elif body[:8] == b"\x89PNG\r\n\x1a\n":
            mime = "image/png"
        elif body[:4] == b"GIF8":
            mime = "image/gif"
        elif body[:4] == b"RIFF" and body[8:12] == b"WEBP":
            mime = "image/webp"
        elif body[4:8] == b"ftyp":
            mime = "image/heic"
        if not mime:
            return [502, "text/plain", b"", {}]
        return [200, mime, body, {}]

    def isVideoFormat(self, url):
        return bool(MEDIA_RE.search(str(url or "")))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def _apprj_host(self):
        host = trim_slash(
            self.settings.get("url")
            or self.settings.get("host") or ""
        )
        if not host:
            raise RuntimeError("AppRJ ext 缺少 url/host")
        return host

    def _apprj_request(self, path, data=None):
        stamp = str(int(time.time()))
        params = {
            "timestamp": stamp,
            "sign": md5_hex(
                "7gp0bnd2sr85ydii2j32pcypscoc4w6c7g5spl" + stamp
            ),
        }
        params.update(data or {})
        boundary = "----QuickJS" + random_hex(24)
        parts = []
        for key in params:
            parts.append(
                "--" + boundary + "\r\n"
                + 'Content-Disposition: form-data; name="'
                + key + '"\r\n\r\n' + str(params[key]) + "\r\n"
            )
        body = "".join(parts) + "--" + boundary + "--\r\n"
        raw = self._text(
            self._apprj_host() + path,
            {
                "User-Agent": "okhttp-okgo/jeasonlzy",
                "Content-Type":
                    "multipart/form-data; boundary=" + boundary,
            },
            method="POST",
            data=body,
        )
        parsed = json.loads(raw)
        return parsed.get("data") or {}

    def _apprj_home(self):
        rows = self._apprj_request("/v3/type/top_type").get(
            "list") or []
        classes = []
        filters = {}
        for row in rows:
            classes.append({
                "type_id": str(row.get("type_id")),
                "type_name": row.get("type_name"),
            })
            groups = []
            for key, name in [
                ["extend", "类型"], ["area", "地区"],
                ["year", "年份"], ["lang", "语言"],
            ]:
                values = row.get(key)
                if isinstance(values, list) and len(values) > 1:
                    groups.append({
                        "key": "class" if key == "extend" else key,
                        "name": name,
                        "value": [
                            {"n": str(item), "v": str(item)}
                            for item in values
                            if len(str(item)) > 1
                        ],
                    })
            filters[str(row.get("type_id"))] = groups
        return {"class": classes, "filters": filters}

    def _apprj_category(self, tid, pg, extend):
        data = {"type_id": tid, "limit": "12", "page": str(pg)}
        data.update(extend or {})
        result = self._apprj_request("/v3/home/type_search", data)
        rows = result.get("list") or []
        return self._page(
            [self._card_row(row) for row in rows],
            pg,
            pagecount=pg + (1 if len(rows) == 12 else 0),
            limit=12,
        )

    def _apprj_detail(self, vod_id):
        data = self._apprj_request(
            "/v3/home/vod_details", {"vod_id": vod_id}
        )
        if not data.get("vod_name"):
            raise RuntimeError("详情不存在: " + vod_id)
        play_from = []
        play_url = []
        for source in data.get("vod_play_list") or []:
            parsers = "@".join(
                item for item in (source.get("parse_urls") or [])
                if item
            )
            episodes = []
            for episode in source.get("urls") or []:
                value = "|".join([
                    parsers,
                    str(episode.get("url") or ""),
                    str(source.get("ua") or ""),
                    str(data.get("vod_name") or ""),
                    str(episode.get("nid") or ""),
                ])
                episodes.append(
                    episode_name(episode.get("name"))
                    + "$" + value
                )
            play_from.append(str(source.get("name") or ""))
            play_url.append("#".join(episodes))
        return self._detail_row(
            data, vod_id,
            "$$$".join(play_from), "$$$".join(play_url),
        )

    def _apprj_search(self, keyword, pg):
        data = self._apprj_request("/v3/home/search", {
            "keyword": keyword, "limit": "12", "page": str(pg),
        })
        rows = data.get("list") or []
        return self._page(
            [self._card_row(row) for row in rows],
            pg,
            pagecount=pg + (1 if len(rows) == 12 else 0),
            limit=12,
        )

    def _apprj_play(self, raw):
        parts = str(raw).split("|")
        parser = parts[0] if parts else ""
        url = parts[1] if len(parts) > 1 else ""
        ua = parts[2] if len(parts) > 2 else ""
        headers = {"User-Agent": "okhttp-okgo/jeasonlzy"}
        for item in parser.split("@"):
            if not item:
                continue
            stamp = str(int(time.time()))
            result = self._json(
                item + url + "&sign=" + md5_hex(
                    "7gp0bnd2sr85ydii2j32pcypscoc4w6c7g5spl"
                    + stamp
                ) + "&timestamp=" + stamp,
                headers,
            )
            url = result.get("url") or url
            ua = result.get("UA") or ua
            if re.match(r"https?:", str(url)):
                break
        return self._player(
            url, {"User-Agent": ua} if ua else headers
        )
