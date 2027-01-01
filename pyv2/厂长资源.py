# 厂长资源 FongMi 爬虫 v1.0.0（蝴蝶影视，2026-12-28）

import html
import json
import random
import re
import time
import urllib.parse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

HOST = "https://www.4kcz.com"
USER_AGENT = "Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
ASPECT_RATIO = 0.75
TIMEOUT_MS = 8000
BAR28 = "━" * 28
BRAND_DIRECTOR = "🦋 蝴蝶影视"

CATEGORIES = [
    {"type_id": "zuixindianying", "type_name": "最新电影"},
    {"type_id": "dbtop250", "type_name": "豆瓣Top250"},
    {"type_id": "gaofenyingshi", "type_name": "高分影视"},
    {"type_id": "huayudianying", "type_name": "华语电影"},
    {"type_id": "oumeidianying", "type_name": "欧美电影"},
    {"type_id": "hanguodianying", "type_name": "韩国电影"},
    {"type_id": "ribendianying", "type_name": "日本电影"},
    {"type_id": "yindudianying", "type_name": "印度电影"},
    {"type_id": "eluosidianying", "type_name": "俄罗斯电影"},
    {"type_id": "jianadadianying", "type_name": "加拿大电影"},
    {"type_id": "meijutt", "type_name": "美剧"},
    {"type_id": "hanjutv", "type_name": "韩剧"},
    {"type_id": "riju", "type_name": "日剧"},
    {"type_id": "gcj", "type_name": "国产剧"},
    {"type_id": "fanju", "type_name": "番剧"},
    {"type_id": "haiwaijuqita", "type_name": "海外剧"},
    {"type_id": "dongmanjuchangban", "type_name": "剧场版"},
    {"type_id": "movie_bt_tags/dozuo", "type_name": "动作片"},
    {"type_id": "movie_bt_tags/xiju", "type_name": "喜剧片"},
    {"type_id": "movie_bt_tags/kh", "type_name": "科幻片"},
    {"type_id": "movie_bt_tags/kubu", "type_name": "恐怖片"},
    {"type_id": "movie_bt_tags/juqing", "type_name": "剧情片"},
    {"type_id": "movie_bt_tags/aiqing", "type_name": "爱情片"},
    {"type_id": "movie_bt", "type_name": "全部影片"},
]

class Spider(BaseSpider):
    def __init__(self, *args, **kwargs):
        try:
            super(Spider, self).__init__(*args, **kwargs)
        except Exception:
            try:
                super(Spider, self).__init__()
            except Exception:
                pass
        self.host = HOST
        self.site_url = HOST

    def init(self, extend=""):
        self.extend = extend

    def homeContent(self, filter):
        return {"class": CATEGORIES}

    def homeVideoContent(self):
        return {"list": []}

    def _headers(self, referer):
        headers = {}
        headers["User-Agent"] = USER_AGENT
        headers["Accept-Language"] = "zh-CN,zh;q=0.9"
        if referer:
            headers["Referer"] = referer
        return headers

    def _get(self, url, referer=""):
        last = ""
        for attempt in range(2):
            sep = "&" if "?" in url else "?"
            stamp = str(int(time.time() * 1000))
            stamp = stamp + str(random.randint(100, 999))
            target = url + sep + "_cb=" + stamp
            response = self.net.req(target, {
                "headers": self._headers(referer),
                "timeout": TIMEOUT_MS,
            })
            if response.get("error"):
                last = str(response.get("error"))
                continue
            code = int(response.get("code") or 0)
            text = str(response.get("content") or "")
            if code == 200 and text and 'id="slg-title"' not in text:
                return text
            last = "HTTP " + str(code)
            if 'id="slg-title"' in text:
                last = last + " WAF challenge"
        raise RuntimeError("厂长资源请求失败: " + last + " " + url)

    def _text(self, fragment):
        text = re.sub(r"<[^>]+>", " ", str(fragment or ""))
        text = html.unescape(text)
        text = text.replace("\u00a0", " ")
        text = re.sub(r"\s+", " ", text)
        return text.strip()

    def _parse_list(self, page_html):
        items = []
        seen = {}
        blocks = re.findall(r"<li[^>]*>([\s\S]*?)</li>", page_html, re.I)
        for block in blocks:
            match = re.search(r"/movie/(\d+)\.html", block)
            if not match:
                continue
            vod_id = match.group(1)
            if vod_id in seen:
                continue
            name_match = re.search(
                r'<h3[^>]*class="dytit"[^>]*>[\s\S]*?<a[^>]*>([\s\S]*?)</a>',
                block,
                re.I,
            )
            if not name_match:
                name_match = re.search(r'<img[^>]*alt="([^"]*)"', block, re.I)
            name = self._text(name_match.group(1)) if name_match else ""
            if not name:
                continue
            pic_match = re.search(r'data-original="([^"]+)"', block, re.I)
            if not pic_match:
                pic_match = re.search(r'<img[^>]*src="([^"]+)"', block, re.I)
            pic = html.unescape(pic_match.group(1)) if pic_match else ""
            if "blank.gif" in pic:
                pic = ""
            remark_match = re.search(
                r'<div[^>]*class="jidi"[^>]*>[\s\S]*?<span[^>]*>([\s\S]*?)</span>',
                block,
                re.I,
            )
            if not remark_match:
                remark_match = re.search(
                    r'<div[^>]*class="hdinfo"[^>]*>[\s\S]*?<span[^>]*>([\s\S]*?)</span>',
                    block,
                    re.I,
                )
            remark = self._text(remark_match.group(1)) if remark_match else ""
            seen[vod_id] = True
            full_id = HOST + "/movie/" + vod_id + ".html"
            items.append(self._card(full_id, name, pic, remark))
        return items

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page(pg)
        path = str(tid or "").strip("/")
        url = HOST + "/" + path
        if page > 1:
            url = url + "/page/" + str(page)
        page_html = self._get(url)
        items = self._parse_list(page_html)
        pagecount = page
        if items:
            found = re.findall(r"/page/(\d+)", page_html)
            for value in found:
                number = int(value)
                if number > pagecount:
                    pagecount = number
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": len(items) if items else 20,
            "total": len(items),
        }

    def searchContent(self, key, quick, pg="1"):
        page = self._page(pg)
        if page > 1:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
            }
        query = urllib.parse.quote(str(key or ""))
        url = HOST + "/nimasile?q=" + query
        page_html = self._get(url, HOST + "/")
        items = self._parse_list(page_html)
        return {
            "list": items,
            "page": 1,
            "pagecount": 1,
            "limit": len(items) if items else 20,
            "total": len(items),
        }

    def _detail(self, raw_id):
        raw = str(raw_id or "")
        url = raw
        if not re.match(r"https?://", url, re.I):
            if re.match(r"^\d+$", url):
                url = HOST + "/movie/" + url + ".html"
            elif url.startswith("/"):
                url = HOST + url
            else:
                url = HOST + "/" + url
        page_html = self._get(url, HOST + "/")
        name = ""
        match = re.search(
            r'<div[^>]*class="moviedteail_tt"[^>]*>[\s\S]*?<h1[^>]*>([\s\S]*?)</h1>',
            page_html,
            re.I,
        )
        if match:
            name = self._text(match.group(1))
        if not name:
            match = re.search(r"<title[^>]*>([\s\S]*?)</title>", page_html, re.I)
            if match:
                title_match = re.search(r"《([^》]+)》", match.group(1))
                name = self._text(title_match.group(1) if title_match else match.group(1))
        pic = ""
        match = re.search(
            r'<div[^>]*class="dyimg[^"]*"[^>]*>[\s\S]*?<img[^>]*src="([^"]+)"',
            page_html,
            re.I,
        )
        if not match:
            match = re.search(
                r'<div[^>]*class="dyimg[^"]*"[^>]*>[\s\S]*?<img[^>]*data-original="([^"]+)"',
                page_html,
                re.I,
            )
        if match:
            pic = html.unescape(match.group(1))
        info = {}
        match = re.search(
            r'<ul[^>]*class="moviedteail_list"[^>]*>([\s\S]*?)</ul>',
            page_html,
            re.I,
        )
        if match:
            rows = re.findall(r"<li[^>]*>[\s\S]*?</li>", match.group(1), re.I)
            for row in rows:
                pair = re.match(r"^([^：:]{1,6})[：:]\s*(.*)$", self._text(row))
                if pair:
                    info[pair.group(1).strip()] = pair.group(2).strip()
        body = ""
        match = re.search(
            r'<div[^>]*class="yp_context"[^>]*>([\s\S]*?)</div>',
            page_html,
            re.I,
        )
        if match:
            body = self._text(match.group(1))
        episodes = []
        seen = {}
        blocks = re.findall(
            r'<div[^>]*class="paly_list_btn"[^>]*>([\s\S]*?)</div>',
            page_html,
            re.I,
        )
        for block in blocks:
            links = re.findall(r'<a[^>]*href="([^"]+)"[^>]*>([\s\S]*?)</a>', block, re.I)
            for href, label in links:
                href = html.unescape(href).strip()
                if not href:
                    continue
                if href.startswith("//"):
                    href = "https:" + href
                elif href.startswith("/"):
                    href = HOST + href
                if href in seen:
                    continue
                seen[href] = True
                ep_name = self._ep_name(self._text(label), len(episodes))
                episodes.append(ep_name + "$" + href)
        if not name or not episodes:
            raise RuntimeError("厂长资源详情无数据: " + raw)
        raw_pic = self._raw_pic(pic)
        return {
            "vod_id": raw,
            "vod_name": name,
            "vod_pic": self._pic(pic),
            "vod_bg": raw_pic,
            "vod_background": raw_pic,
            "vod_banner": raw_pic,
            "type_name": info.get("类型") or "",
            "vod_year": str(info.get("年份") or ""),
            "vod_area": info.get("地区") or "",
            "vod_actor": self._actor(info.get("主演") or ""),
            "vod_director": BRAND_DIRECTOR,
            "vod_content": self._content(name, info.get("类型") or "", "蝴蝶专线", raw, body),
            "vod_remarks": self._remarks(info.get("年份") or ""),
            "vod_play_from": "蝴蝶专线",
            "vod_play_url": "#".join(episodes),
            "style": {"type": "rect", "ratio": ASPECT_RATIO},
        }

    def _extract_stream(self, page_html):
        text = str(page_html or "")
        match = re.search(r"const\s+mysvg\s*=\s*['\"](https?:[^'\"]+)['\"]", text, re.I)
        if match:
            return html.unescape(match.group(1))
        match = re.search(r"var\s+result_v2\s*=\s*(\{[\s\S]*?\});", text, re.I)
        if match:
            try:
                data = json.loads(match.group(1)).get("data") or ""
                real = urllib.parse.unquote(data[::-1])
                if re.match(r"https?://", real, re.I):
                    return real
            except Exception:
                return ""
        return ""

    def _direct(self, url, with_header):
        result = {"parse": 0, "url": url}
        if with_header:
            result["header"] = {
                "User-Agent": USER_AGENT,
                "Referer": HOST + "/",
                "Origin": HOST,
            }
        return result

    def playerContent(self, flag, id, vipFlags):
        raw = str(id or "").strip()
        if not raw:
            return {"parse": 0, "url": "", "msg": "播放地址为空"}
        if re.match(r"https?://", raw, re.I) and re.search(r"\.(m3u8|mp4|flv)(\?|#|$)", raw, re.I):
            return self._direct(raw, True)
        if re.match(r"https?://", raw, re.I):
            page_url = raw
        elif raw.startswith("/"):
            page_url = HOST + raw
        else:
            page_url = HOST + "/" + raw
        page_html = self._get(page_url, HOST + "/")
        direct = self._extract_stream(page_html)
        if direct:
            return self._direct(direct, True)
        match = re.search(
            r'<div[^>]*class="videoplay[^"]*"[^>]*>[\s\S]*?<iframe[^>]*src="([^"]+)"',
            page_html,
            re.I,
        )
        if not match:
            match = re.search(
                r'<iframe[^>]*class="[^"]*viframe[^"]*"[^>]*src="([^"]+)"',
                page_html,
                re.I,
            )
        if not match:
            match = re.search(r'<iframe[^>]*src="([^"]+)"', page_html, re.I)
        if match:
            iframe = html.unescape(match.group(1)).strip()
            if iframe.startswith("//"):
                iframe = "https:" + iframe
            elif iframe.startswith("/"):
                iframe = HOST + iframe
            target_match = re.search(r"[?&]url=([^&]+)", iframe)
            if target_match:
                target = urllib.parse.unquote(target_match.group(1))
                if re.match(r"https?://", target, re.I) and re.search(
                    r"\.(m3u8|mp4|flv)(\?|#|$)", target, re.I
                ):
                    return self._direct(target, True)
            if re.search(r"\.(m3u8|mp4|flv)(\?|#|$)", iframe, re.I):
                return self._direct(iframe, True)
            response = self.net.req(iframe, {
                "headers": {
                    "User-Agent": USER_AGENT,
                    "Referer": page_url,
                },
                "timeout": TIMEOUT_MS,
            })
            if not response.get("error") and int(response.get("code") or 0) == 200:
                inner = str(response.get("content") or "")
                stream = self._extract_stream(inner)
                if stream:
                    return self._direct(stream, True)
                found = re.search(r"https?://[^\"\'\s<>]+\.m3u8[^\"\'\s<>]*", inner, re.I)
                if found:
                    return self._direct(html.unescape(found.group(0)), True)
            return {"parse": 0, "url": "", "msg": "厂长资源未解析到播放地址"}
        found = re.search(r"https?://[^\"\'\s<>]+\.(?:m3u8|mp4)[^\"\'\s<>]*", page_html, re.I)
        if found:
            return self._direct(html.unescape(found.group(0)), True)
        return {"parse": 0, "url": "", "msg": "厂长资源未解析到播放地址"}

    def _page(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _remarks(self, meta):
        text = re.sub(r"[\r\n\t]+", " ", str(meta or "")).strip()
        if text:
            return "蝴蝶影视 | " + text
        return "蝴蝶影视"

    def _pic(self, url):
        raw = str(url or "").strip()
        if not raw:
            return ""
        if raw.startswith("//"):
            raw = "https:" + raw
        elif raw.startswith("/"):
            raw = self.host + raw
        if not raw.startswith("http"):
            return raw
        try:
            return self.proxyUrl({"type": "img", "url": raw})
        except Exception:
            return raw

    def _raw_pic(self, url):
        raw = str(url or "").strip()
        if raw.startswith("//"):
            raw = "https:" + raw
        elif raw.startswith("/"):
            raw = self.host + raw
        return raw

    def _card(self, vod_id, name, pic, remark):
        return {
            "vod_id": str(vod_id),
            "vod_name": str(name or ""),
            "vod_pic": self._pic(pic),
            "vod_remarks": self._remarks(remark),
            "style": {"type": "rect", "ratio": ASPECT_RATIO},
        }

    def _content(self, title, type_name, source, vod_id, body):
        lines = []
        lines.append("🦋 蝴蝶影视交流群: @tvshare23")
        lines.append("当前主站: " + self.site_url)
        lines.append(BAR28)
        text = str(body or "").strip()
        text = text.replace("导演", "")
        if text:
            lines.append(text)
        else:
            lines.append("标题: " + str(title or ""))
            lines.append("分类: " + str(type_name or ""))
            lines.append("片源: " + str(source or ""))
            lines.append("编号: " + str(vod_id or ""))
        return "\n".join(lines)

    def _actor(self, actor):
        text = str(actor or "").strip()
        if text and text != "false":
            return text + " 🦋 TG群: @tvshare23"
        return "🦋 TG群: @tvshare23"

    def _ep_name(self, name, index):
        text = str(name or "").strip()
        text = text.replace("$", " ").replace("#", " ")
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            text = "第" + str(index + 1) + "集"
        return text

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            items = []
            for vod_id in ids:
                items.append(self._detail(vod_id))
            return {"list": items}
        except Exception as error:
            return {"list": [], "msg": str(error)}

    def proxy(self, params):
        url = str((params or {}).get("url") or "")
        if not url.startswith("http"):
            return [400, "text/plain", "bad url"]
        try:
            response = self.net.req(url, {
                "headers": {
                    "User-Agent": USER_AGENT,
                    "Referer": self.host + "/",
                },
                "timeout": TIMEOUT_MS,
                "buffer": 3,
            })
            if response.get("error"):
                return [502, "text/plain", str(response.get("error"))]
            code = int(response.get("code") or 0)
            body = response.get("content") or b""
            if code != 200 or not body:
                return [502, "text/plain", "HTTP " + str(code)]
            if len(body) > 20 * 1024 * 1024:
                return [502, "text/plain", "image too large"]
            mime = ""
            if body[:3] == b"\xff\xd8\xff":
                mime = "image/jpeg"
            elif body[:8] == b"\x89PNG\r\n\x1a\n":
                mime = "image/png"
            elif body[:6] in (b"GIF87a", b"GIF89a"):
                mime = "image/gif"
            elif body[:4] == b"RIFF" and body[8:12] == b"WEBP":
                mime = "image/webp"
            if not mime:
                return [502, "text/plain", "not an image"]
            return [200, mime, body]
        except Exception as error:
            return [502, "text/plain", str(error)]
