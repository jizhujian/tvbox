# 金牌影视 FongMi 爬虫 v1.0.0（蝴蝶影视，2026-12-28）
DEFAULT_EXT = {'_site': '金牌影视',
 'adapter': 'jpys',
 'url': 'https://www.sunnafh.com,https://m.sizhengxt.com,https://m.jiabaide.cn,https://www.lwdys.com'}
import hashlib


import json


import re


import time


from urllib.parse import quote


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


ADAPTERS = {'jpys': 'jpys'}


SITE_NAMES = {'jpys': '金牌影视'}


RATIOS = {'jpys': 0.68}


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


def enc_uri(value):
    return quote(str(value), safe="-_.!~*'()")


def trim_slash(value):
    return re.sub(r"/+$", "", str(value or ""))


def now_ms():
    return int(time.time() * 1000)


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
        host = self.state.get('jpys_host')
        if host:
            return host
        raw = str(self.settings.get('site') or self.settings.get('url') or self.settings.get('host') or 'https://www.sunnafh.com')
        return trim_slash(raw.split(',')[0])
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
        result = {'class': [{'type_id': str(index + 1),
            'type_name': name} for index,
            name in enumerate(['电影',
            '电视剧',
            '综艺',
            '动漫'])],
            'filters': {}}
        return {'class': result.get('class', []), 'filters': result.get('filters', {})}

    def homeVideoContent(self):
        self._ensure()
        return {'list': self._jpys_home_vod()}
        return {'list': self._jianpian_home_vod()}

    def categoryContent(self, tid, pg, filter, extend):
        self._ensure()
        page = page_of(pg)
        extend = extend if isinstance(extend, dict) else {}
        tid = str(tid or '')
        return self._jpys_category(tid, page)
        return self._jianpian_category(tid, page, extend)

    def searchContent(self, key, quick, pg='1'):
        self._ensure()
        page = page_of(pg)
        keyword = str(key or '')
        return self._jpys_search(keyword, page)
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
        return self._jpys_detail(vod_id)
        return self._jianpian_detail(vod_id)

    def playerContent(self, flag, id, vipFlags):
        self._ensure()
        value = str(id or '')
        flag = str(flag or '')
        return self._jpys_play(value)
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

    def _jpys_candidates(self):
        raw = str(
            self.settings.get("site")
            or self.settings.get("url")
            or self.settings.get("host")
            or "https://www.sunnafh.com,https://m.sizhengxt.com,"
               "https://m.jiabaide.cn,https://www.lwdys.com"
        )
        return [
            trim_slash(item) for item in raw.split(",") if item
        ]

    def _jpys_host(self):
        if "jpys_host" in self.state:
            return self.state["jpys_host"]
        candidates = self._jpys_candidates()
        host = ""
        for candidate in candidates:
            try:
                response = self._raw_req(
                    candidate, {"User-Agent": UA},
                    redirect=False,
                )
                code = int(response.get("code") or 0)
                if not 200 <= code < 400:
                    continue
                headers = response.get("headers") or {}
                location = (
                    headers.get("Location")
                    or headers.get("location") or ""
                )
                match = re.match(
                    r"(https?://[^/]+)", str(location)
                )
                host = match.group(1) if match else candidate
                break
            except Exception:
                continue
        if not host:
            host = candidates[0] if candidates else ""
        if not host:
            raise RuntimeError("Jpys ext 缺少 site/host")
        self.state["jpys_host"] = host
        return host

    def _jpys_api(self, path, sign_source):
        host = self._jpys_host()
        stamp = str(now_ms())
        source = sign_source.replace("{t}", stamp)
        signature = hashlib.sha1(
            md5_hex(source).encode("utf-8")
        ).hexdigest()
        return self._json(host + path, {
            "User-Agent": UA,
            "Accept": "application/json, text/plain, */*",
            "deviceId": "63ffad23-a598-4f96-85d7-7bf5f3e4a0a2",
            "Referer": host + "/",
            "Origin": host,
            "t": stamp,
            "sign": signature,
        })

    def _jpys_home_vod(self):
        result = self._jpys_api(
            "/api/mw-movie/anonymous/home/banner?clientType=3",
            "clientType=3"
            "&key=cb808529bae6b6be45ecfab29a4889bc&t={t}",
        )
        rows = []
        for item in result.get("data") or []:
            if item.get("isAd") == 1 or not item.get("videoData"):
                continue
            rows.append(self._card_row(
                item["videoData"], "vodId", self._jpys_host()
            ))
        return rows

    def _jpys_category(self, tid, pg):
        query = (
            "pageNum=" + str(pg)
            + "&pageSize=30&sort=1&sortBy=1&type1=" + tid
        )
        result = self._jpys_api(
            "/api/mw-movie/anonymous/video/list?" + query,
            query
            + "&key=cb808529bae6b6be45ecfab29a4889bc&t={t}",
        )
        data = result.get("data") or {}
        total = data.get("totalCount") or 0
        size = data.get("pageSize") or 30
        pagecount = -(-int(total) // int(size)) if total else 1
        return self._page(
            [self._card_row(row, "vodId", self._jpys_host())
             for row in data.get("list") or []],
            pg, pagecount=pagecount, limit=size, total=total,
        )

    def _jpys_detail(self, vod_id):
        result = self._jpys_api(
            "/api/mw-movie/anonymous/video/detail?id=" + vod_id,
            "id=" + vod_id
            + "&key=cb808529bae6b6be45ecfab29a4889bc&t={t}",
        )
        data = result.get("data") or {}
        if not data:
            raise RuntimeError("详情不存在: " + vod_id)
        episodes = []
        for episode in data.get("episodeList") or []:
            episodes.append(
                episode_name(episode.get("name"))
                + "$" + vod_id + "|" + str(episode.get("nid"))
            )
        return self._detail_row(
            data, vod_id, "蝴蝶专线", "#".join(episodes),
            referer=self._jpys_host(),
        )

    def _jpys_search(self, keyword, pg):
        path = (
            "/api/mw-movie/anonymous/video/searchByWordPageable"
            "?keyword=" + enc_uri(keyword)
            + "&pageNum=" + str(pg)
            + "&pageSize=12&type=false"
        )
        result = self._jpys_api(
            path,
            "keyword=" + keyword + "&pageNum=" + str(pg)
            + "&pageSize=12&type=false"
            + "&key=cb808529bae6b6be45ecfab29a4889bc&t={t}",
        )
        data = result.get("data") or {}
        rows = [
            self._card_row(row, "vodId", self._jpys_host())
            for row in data.get("list") or []
        ]
        return self._page(
            rows, pg,
            pagecount=pg + (1 if len(rows) == 12 else 0),
            limit=12,
        )

    def _jpys_play(self, raw):
        parts = str(raw).split("|")
        vod_id = parts[0] if parts else ""
        nid = parts[1] if len(parts) > 1 else ""
        result = self._jpys_api(
            "/api/mw-movie/anonymous/v2/video/episode/url"
            "?clientType=1&id=" + vod_id + "&nid=" + nid,
            "clientType=1&id=" + vod_id + "&nid=" + nid
            + "&key=cb808529bae6b6be45ecfab29a4889bc&t={t}",
        )
        rows = (result.get("data") or {}).get("list") or []
        values = []
        for row in rows:
            url = str(row.get("url") or "")
            if re.match(r"https?://", url, re.I):
                values.append({
                    "n": row.get("resolutionName") or "播放",
                    "v": url,
                })
        if not values:
            raise RuntimeError("Jpys 播放接口未返回 URL")
        host = self._jpys_host()
        played = self._player(values[0]["v"], {
            "User-Agent": UA,
            "Referer": host + "/",
            "Origin": host,
        })
        played["quality"] = {"values": values, "position": 0}
        return played
