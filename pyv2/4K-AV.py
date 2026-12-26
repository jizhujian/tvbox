# 4KAV FongMi 爬虫 v1.0.2（Roman 代修，原作者未知（待认领），2026-12-18）
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
import json
import re
import urllib.parse
from urllib.parse import quote
from urllib.parse import unquote

from lxml import etree

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(brand, info=""):
    text = str(info or "").strip()
    if not text:
        return str(brand or "")
    return "%s · %s" % (brand, text)


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.site_url = "https://4k-av.com"
        self._ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
        self.header = {
            "User-Agent": self._ua,
            "Accept": (
                "text/html,application/xhtml+xml,application/xml;"
                "q=0.9,image/avif,image/webp,*/*;q=0.8"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive",
        }
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                self.options = json.loads(extend)
            except Exception:
                self.options = {}
        if isinstance(self.options, dict) and self.options.get("siteUrl"):
            self.site_url = str(self.options["siteUrl"]).rstrip("/")
        return None

    def isVideoFormat(self, url):
        low = (url or "").lower()
        return any(k in low for k in (".m3u8", ".mp4", ".flv", ".mkv", ".ts"))
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍

    def manualVideoCheck(self):
        return False

    def isSearchable(self):
        return True

    def action(self, action):
        return {"msg": "ok"}

    def destroy(self):
        self.options = {}
        return None

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain", b""]

    def _headers(self, referer=""):
        headers = dict(self.header)
        headers["Referer"] = referer if referer else (self.site_url + "/")
        return headers

    def _get_html(self, url, referer=""):
        target = url
        if target.startswith("//"):
            target = "https:" + target
        elif target.startswith("/"):
            target = self.site_url + target
        response = self.net.req(target, {
            "headers": self._headers(referer),
            "timeout": 8000,
        })
        if response.get("error"):
            raise RuntimeError(str(response["error"]))
        code = int(response.get("code") or 0)
        if not 200 <= code < 300:
            error = RuntimeError("HTTP %s" % code)
            error.code = code
            raise error
        return response.get("content") or ""

    def _root(self, html_text):
        root = etree.HTML(html_text or "")
        if root is None:
            raise RuntimeError("empty html")
        return root

    def _clean(self, text):
        value = str(text or "")
        value = re.sub(r"\s+", " ", value)
        return value.strip()

    def _page_of(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _abs(self, url):
        value = str(url or "").strip()
        if value.startswith("//"):
            return "https:" + value
        if value.startswith("/"):
            return self.site_url + value
        return value

    def _image_of(self, anchor, href):
        for attr in ("data-src", "data-original", "data-lazy", "src"):
            for img in anchor.iter("img"):
                value = str(img.get(attr) or "").strip()
                if value and not value.startswith("data:image"):
                    return self._abs(value)
        style = str(anchor.get("style") or "")
        match = re.search(r"url\(['\"]?([^'\")]+)", style)
        if match:
            return self._abs(match.group(1).strip())
        if href.startswith(("/tv/", "/movie/")):
            return "%s%s/poster_nail.jpg" % (self.site_url, href.rstrip("/"))
        return ""

    def _cards(self, root, from_recomm, remarks):
        cards = {}
        ordered = []
        has_recomm = False
        for element in root.iter():
            if element.get("id") == "recomm":
                has_recomm = True
                break
        seen_recomm = not from_recomm or not has_recomm
        for element in root.iter():
            if from_recomm and element.get("id") == "recomm":
                seen_recomm = True
            if not seen_recomm or element.tag != "a":
                continue
            href = str(element.get("href") or "").strip()
            if href in ("/tv/", "/movie/", "/av/"):
                continue
            if not re.match(r"^/(tv|movie)/.+", href):
                continue
            if re.search(r"page-\d+\.html", href):
                continue
            if href not in cards:
                cards[href] = {
                    "vod_id": href,
                    "vod_name": "",
                    "vod_pic": "",
                    "vod_remarks": remarks,
                    "style": {"type": "rect", "ratio": 0.75},
                }
                ordered.append(href)
            card = cards[href]
            if not card["vod_pic"]:
                card["vod_pic"] = self._image_of(element, href)
            if not card["vod_name"]:
                candidate = ""
                for img in element.iter("img"):
                    if img.get("alt"):
                        candidate = self._clean(img.get("alt"))
                        break
                if not candidate:
                    candidate = self._clean(element.get("title"))
                candidate = re.sub(r"\s*(?:电影海报|电视剧海报|海报)$", "", candidate)
                if candidate:
                    card["vod_name"] = candidate.strip()
            if not card["vod_name"]:
                for heading in element.iter("h2"):
                    card["vod_name"] = self._clean("".join(heading.itertext()))
                    break
        items = []
        for href in ordered:
            item = cards[href]
            if not item["vod_name"]:
                slug = href.strip("/").split("/")[-1]
                parts = slug.split("-", 1)
                item["vod_name"] = parts[1] if len(parts) > 1 else slug
            if not item["vod_pic"]:
                item["vod_pic"] = "%s%s/poster_nail.jpg" % (
                    self.site_url,
                    href.rstrip("/"),
                )
            items.append(item)
        return items
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍

    def _page_total(self, root):
        for element in root.iter():
            if "page-number" in str(element.get("class") or ""):
                text = "".join(element.itertext())
                match = re.search(r"(\d+)\s*/\s*(\d+)", text)
                if match:
                    return int(match.group(2))
        return 0

    def _paged(self, items, page, pagecount, total=None):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": pagecount if pagecount >= 1 else 1,
                "limit": 20,
                "total": int(total) if total is not None else 0,
            }
        limit = len(items)
        if pagecount < page:
            pagecount = page
        if total is None:
            if page < pagecount:
                total = page * limit
            else:
                total = (page - 1) * limit + len(items)
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": limit,
            "total": int(total),
        }

    def homeContent(self, filter):
        classes = [
            {"type_id": "home", "type_name": "4K精选"},
            {"type_id": "tv", "type_name": "电视剧"},
            {"type_id": "movie", "type_name": "电影"},
            {"type_id": "tag_guocanju", "type_name": "国产剧"},
            {"type_id": "tag_hanju", "type_name": "韩剧"},
            {"type_id": "tag_dongzuo", "type_name": "动作"},
            {"type_id": "tag_juqing", "type_name": "剧情"},
            {"type_id": "tag_kehuan", "type_name": "科幻"},
            {"type_id": "tag_xiju", "type_name": "喜剧"},
            {"type_id": "tag_kongbu", "type_name": "恐怖"},
            {"type_id": "tag_zhanzheng", "type_name": "战争"},
            {"type_id": "tag_maoxian", "type_name": "冒险"},
            {"type_id": "tag_donghua", "type_name": "动画"},
            {"type_id": "tag_fanzui", "type_name": "犯罪"},
            {"type_id": "tag_jilupian", "type_name": "纪录片"},
        ]
        return {"class": classes, "filters": {}}

    def homeVideoContent(self):
        return {"list": []}

    def _target_path(self, tid):
        tag_map = {
            "home": "/",
            "tv": "/tv/",
            "movie": "/movie/",
            "tag_guocanju": "/tag/%s/" % quote("国产剧"),
            "tag_hanju": "/tag/%s/" % quote("韩剧"),
            "tag_dongzuo": "/tag/%s/" % quote("动作"),
            "tag_juqing": "/tag/%s/" % quote("剧情"),
            "tag_kehuan": "/tag/%s/" % quote("科幻"),
            "tag_xiju": "/tag/%s/" % quote("喜剧"),
            "tag_kongbu": "/tag/%s/" % quote("恐怖"),
            "tag_zhanzheng": "/tag/%s/" % quote("战争"),
            "tag_maoxian": "/tag/%s/" % quote("冒险"),
            "tag_donghua": "/tag/%s/" % quote("动画"),
            "tag_fanzui": "/tag/%s/" % quote("犯罪"),
            "tag_jilupian": "/tag/%s/" % quote("纪录片"),
        }
        return tag_map.get(tid, "/tv/")

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_of(pg)
        base_path = self._target_path(tid)
        remarks = format_remarks("蝴蝶影视", "4K超清")
        first_html = self._get_html(self.site_url + base_path)
        first_root = self._root(first_html)
        total_pages = self._page_total(first_root) or 1
        if page <= 1:
            items = self._cards(first_root, True, remarks)
            return self._paged(items, page, total_pages)
        site_page = total_pages - page + 1
        if site_page < 1:
            return {
                "list": [],
                "page": page,
                "pagecount": total_pages,
                "limit": 20,
                "total": 0,
            }
        url = "%s%s/page-%d.html" % (
            self.site_url,
            base_path.rstrip("/"),
            site_page,
        )
        try:
            html_text = self._get_html(url)
        except RuntimeError as error:
            if getattr(error, "code", 0) == 404:
                return {
                    "list": [],
                    "page": page,
                    "pagecount": total_pages,
                    "limit": 20,
                    "total": 0,
                }
            raise
        root = self._root(html_text)
        items = self._cards(root, True, remarks)
        return self._paged(items, page, total_pages)

    def _episodes(self, root, vod_id):
        current_slug = vod_id.strip("/").split("/")[-1]
        raw_core = re.sub(r"^\d+-", "", current_slug)
        core_slug = re.sub(
            r"-(?:s\d+)?(?:e\d+|ep\d+|p\d+).*$",
            "",
            raw_core,
            flags=re.I,
        ).strip("-")
        episodes = {}
        for block in root.iter("div"):
            if "screenshot" not in str(block.get("class") or ""):
                continue
            anchor = None
            for node in block.iter("a"):
                if str(node.get("href") or "").startswith("/tv/"):
                    anchor = node
                    break
            if anchor is None:
                continue
            href = str(anchor.get("href")).strip()
            target_slug = href.strip("/").split("/")[-1]
            if core_slug and core_slug not in target_slug:
                continue
            raw_title = self._clean(anchor.get("title"))
            if not raw_title:
                for img in block.iter("img"):
                    if img.get("alt"):
                        raw_title = self._clean(img.get("alt"))
                        break
            raw_tag = ""
            for span in block.iter("span"):
                if "stitle" in str(span.get("class") or ""):
                    raw_tag = self._clean("".join(span.itertext()))
                    break
            if not raw_tag:
                for span in block.iter("span"):
                    raw_tag = self._clean("".join(span.itertext()))
                    break
            ep_num = 0
            match = re.search(r"ep(\d+)", target_slug, re.I)
            if match:
                ep_num = int(match.group(1))
            else:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                match = re.search(r"(\d+)", raw_tag)
                if match:
                    ep_num = int(match.group(1))
            sub_title = ""
            if raw_title:
                sub_clean = re.sub(r"^.*?第\s*\d+\s*集\s*", "", raw_title).strip()
                if sub_clean and sub_clean != raw_title:
                    sub_title = sub_clean
            if ep_num > 0:
                label = "第%02d集" % ep_num
            else:
                label = raw_tag if raw_tag else "正片"
            if sub_title:
                label = "%s · %s" % (label, sub_title)
            if href not in episodes:
                episodes[href] = {
                    "order": ep_num,
                    "label": label,
                    "href": href,
                }
        if not episodes:
            for anchor in root.iter("a"):
                href = str(anchor.get("href") or "").strip()
                if not href.startswith("/tv/"):
                    continue
                if href in ("/tv/", "/tv/page-1.html") or "page-" in href:
                    continue
                target_slug = href.strip("/").split("/")[-1]
                if core_slug and core_slug in target_slug:
                    ep_num = 0
                    match = re.search(r"ep(\d+)", target_slug, re.I)
                    if match:
                        ep_num = int(match.group(1))
                    label = "第%02d集" % ep_num if ep_num > 0 else "正片"
                    if href not in episodes:
                        episodes[href] = {
                            "order": ep_num,
                            "label": label,
                            "href": href,
                        }
        if vod_id not in episodes:
            match = re.search(r"(?:s(\d+))?e(?:p)?(\d+)", current_slug, re.I)
            self_order = int(match.group(2)) if match else 1
            episodes[vod_id] = {
                "order": self_order,
                "label": "第%02d集" % self_order,
                "href": vod_id,
            }
        result = list(episodes.values())
        result.sort(key=lambda item: item["order"])
        return result

    def _recommendations(self, root, current_vod_id):
        result = []
        seen = set([current_vod_id, current_vod_id.rstrip("/")])
        sidebar = None
        for element in root.iter():
            if element.get("id") == "MainContent_sidebar":
                sidebar = element
                break
        if sidebar is None:
            for element in root.iter():
                if element.get("id") == "recommlist":
                    sidebar = element
                    break
        if sidebar is None:
            return result
        for item in sidebar.iter("div"):
            if "RTMitem" not in str(item.get("class") or ""):
                continue
            href = ""
            raw_title = ""
            for node in item.iter("div"):
                if str(node.get("class") or "") == "title":
                    for anchor in node.iter("a"):
                        href = str(anchor.get("href") or "").strip()
                        for heading in anchor.iter("h2"):
                            raw_title = self._clean(
                                "".join(heading.itertext())
                            )
                            break
                        break
                    break
            if not href:
                for anchor in item.iter("a"):
                    if anchor.get("title"):
                        href = str(anchor.get("href") or "").strip()
                        raw_title = self._clean(anchor.get("title"))
                        break
            if not href or not raw_title or href in seen:
                continue
            raw_tag = ""
            for node in item.iter("div"):
                if str(node.get("class") or "") == "poster":
                    for span in node.iter("span"):
                        raw_tag = self._clean("".join(span.itertext()))
                        break
                    break
            clean_title = raw_title.replace("$", "_").replace("#", "_")
            label = clean_title
            if raw_tag:
                label = "%s (%s)" % (clean_title, raw_tag)
            result.append({
                "title": clean_title,
                "label": label[:24],
                "payload": "%s@@@%s" % (href, quote(raw_title)),
            })
            seen.add(href)
            if len(result) >= 24:
                break
        return result

    def _summary(self, vod_name, type_name, vod_id, desc, recommendations):
        brand_lines = [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: " + self.site_url,
            "".join("━" for _ in range(28)),
        ]
        body = self._clean(desc).replace("导演", "导·演")
        counting = re.search(
            r"共\s*\d+\s*(?:集|部|首|个片段)|已为您解析|解析汇聚",
            body,
        )
        if not body or counting or "━" in body:
            elements = [vod_name, type_name, self.site_url, vod_id]
            for item in recommendations[:6]:
                elements.append(item["title"])
            cleaned = []
            for element in elements:
                value = self._clean(element).replace("导演", "导·演")
                if value:
                    cleaned.append(value)
            body = " · ".join(cleaned)
            if re.search(r"共\s*\d+\s*(?:集|部|首)", body):
                body = " · ".join(cleaned[:4])
        return "\n".join(brand_lines + [body])

    def _detail(self, raw_id):
        vod_id = str(raw_id).split("@@@")[0].strip()
        url = self.site_url + vod_id if vod_id.startswith("/") else vod_id
        html_text = self._get_html(url)
        root = self._root(html_text)
        vod_name = ""
        for heading in root.iter("h1"):
            vod_name = self._clean("".join(heading.itertext()))
            break
        if not vod_name:
            slug = vod_id.strip("/").split("/")[-1]
            parts = slug.split("-", 1)
            vod_name = parts[1] if len(parts) > 1 else slug
        vod_pic = ""
        for element in root.iter():
            if element.get("id") in (
                "MainContent_poster",
                "poster",
                "cover",
                "pic",
            ):
                for img in element.iter("img"):
                    if img.get("src"):
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                        vod_pic = self._abs(img.get("src"))
                        break
                break
        if not vod_pic:
            vod_pic = "%s%s/poster_nail.jpg" % (
                self.site_url,
                vod_id.rstrip("/"),
            )
        desc = ""
        for meta in root.iter("meta"):
            if meta.get("name") == "description" and meta.get("content"):
                desc = str(meta.get("content")).strip()
                break
        if not desc:
            for element in root.iter():
                if element.get("id") == "MainContent_videodesc":
                    desc = self._clean("".join(element.itertext()))
                    break
        type_name = ""
        for element in root.iter():
            if element.get("id") == "MainContent_tags":
                tags = []
                for anchor in element.iter("a"):
                    value = self._clean("".join(anchor.itertext()))
                    if value:
                        tags.append(value)
                if tags:
                    type_name = tags[0]
                break
        vod_year = ""
        for element in root.iter():
            if element.get("id") == "MainContent_videodetail":
                detail_text = self._clean("".join(element.itertext()))
                match = re.search(r"年份[:：]?\s*(\d{4})", detail_text)
                if match:
                    vod_year = match.group(1)
                break
        episodes = self._episodes(root, vod_id)
        recommendations = self._recommendations(root, vod_id)
        play_froms = []
        play_urls = []
        if len(episodes) <= 1:
            main_label = vod_name.replace("$", "_").replace("#", "_")
            main_href = episodes[0]["href"] if episodes else vod_id
            line = ["%s$%s" % (main_label, main_href)]
            for index, item in enumerate(recommendations):
                label = item["title"]
                line.append("%s$%s" % (label, item["payload"]))
            play_froms.append("正片")
            play_urls.append("#".join(line))
        else:
            line = []
            for item in episodes:
                label = item["label"].replace("$", "_").replace("#", "_")
                line.append("%s$%s" % (label, item["href"]))
            play_froms.append("正片")
            play_urls.append("#".join(line))
            if recommendations:
                rec_line = []
                for index, item in enumerate(recommendations):
                    label = "▶推荐%02d · %s" % (index + 1, item["label"])
                    rec_line.append("%s$%s" % (label, item["payload"]))
                play_froms.append("相关推荐")
                play_urls.append("#".join(rec_line))
        if len(episodes) > 1:
            remarks = format_remarks(
                "蝴蝶影视",
                "全%d集" % len(episodes),
            )
        else:
            remarks = format_remarks("蝴蝶影视", "4K超清")
        vod = {
            "vod_id": vod_id,
            "vod_name": vod_name,
            "vod_pic": vod_pic,
            "vod_bg": vod_pic,
            "vod_background": vod_pic,
            "vod_banner": vod_pic,
            "type_name": type_name,
            "vod_year": vod_year,
            "vod_area": "",
            "vod_remarks": remarks,
            "vod_actor": "",
            "vod_director": "",
            "vod_content": self._summary(
                vod_name,
                type_name,
                vod_id,
                desc,
                recommendations,
            ),
            "vod_play_from": "$$$".join(play_froms),
            "vod_play_url": "$$$".join(play_urls),
            "style": {"type": "rect", "ratio": 0.75},
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as error:
            return {"list": [], "msg": str(error)}
        merged = []
        for response in responses:
            merged.extend(response["list"])
        return {"list": merged}

    def playerContent(self, flag, id, vipFlags):
        raw_value = str(id).strip()
        desc_title = ""
        if "@@@" in raw_value:
            target_path, encoded_title = raw_value.split("@@@", 1)
            target_url = self._abs(target_path)
            desc_title = unquote(encoded_title)
        else:
            target_url = self._abs(raw_value)
        html_text = self._get_html(target_url)
        root = self._root(html_text)
        play_url = ""
        for source in root.iter("source"):
            value = str(source.get("src") or "").strip()
            if ".m3u8" in value.lower():
                play_url = value
                break
        if not play_url:
            match = re.search(
                r"[\"'](https?://[^\"']+\.m3u8[^\"']*)[\"']",
                html_text,
                re.I,
            )
            if match:
                play_url = match.group(1).strip()
        play_url = self._abs(play_url)
        result = {
            "parse": 0,
            "playUrl": "",
            "url": play_url,
            "header": {
                "User-Agent": self.header["User-Agent"],
                "Referer": target_url,
            },
        }
        if not play_url:
            result["msg"] = "未找到播放地址"
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
        elif ".m3u8" not in play_url.lower():
            known = (".mp4", ".flv", ".mkv", ".ts")
            if not any(k in play_url.lower() for k in known):
                separator = "&" if "?" in play_url else "?"
                result["url"] = play_url + separator + "format=.m3u8"
        if desc_title:
            result["desc"] = desc_title
        return result

    def searchContent(self, key, quick, pg="1"):
        page = self._page_of(pg)
        params = {"u": str(key)}
        if page > 1:
            params["page"] = str(page - 1)
        query = urllib.parse.urlencode(params)
        url = "%s/s?%s" % (self.site_url, query)
        try:
            html_text = self._get_html(url)
        except RuntimeError as error:
            if getattr(error, "code", 0) == 404 and page > 1:
                return {
                    "list": [],
                    "page": page,
                    "pagecount": page - 1,
                    "limit": 20,
                    "total": 0,
                }
            raise
        root = self._root(html_text)
        scope = None
        for element in root.iter():
            if element.get("id") == "MainContent_newestlist":
                scope = element
                break
        if scope is None:
            raise RuntimeError("search result list not found")
        remarks = format_remarks("蝴蝶影视")
        items = self._cards(scope, False, remarks)
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": 20,
                "total": 0,
            }
        total = None
        for title in root.iter("title"):
            match = re.search(
                r"(\d+)\s*条搜索结果",
                "".join(title.itertext()),
            )
            if match:
                total = int(match.group(1))
                break
        pagecount = self._page_total(root) or page
        return self._paged(items, page, pagecount, total)

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
