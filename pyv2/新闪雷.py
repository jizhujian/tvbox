# 新闪雷 FongMi 爬虫 v1.0.0（蝴蝶影视，2026-12-28）
import html as html_lib
import re
from urllib.parse import quote

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

HOST = "http://114.100.48.52:18008"
BASE = "/jdl"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/136.0.0.0 Safari/537.36 Edg/136.0.0.0"
)
CLIENT_IP = "121.16.47.94"
BRAND = "蝴蝶影视"
RATIO = 0.67

CLASSES = [
    {"type_id": "10", "type_name": "电视剧"},
    {"type_id": "20", "type_name": "大陆地区"},
    {"type_id": "21", "type_name": "港台地区"},
    {"type_id": "22", "type_name": "日韩地区"},
    {"type_id": "23", "type_name": "欧美地区"},
    {"type_id": "24", "type_name": "其他地区"},
    {"type_id": "1", "type_name": "动作片"},
    {"type_id": "2", "type_name": "喜剧片"},
    {"type_id": "3", "type_name": "恐怖片"},
    {"type_id": "4", "type_name": "科幻片"},
    {"type_id": "5", "type_name": "战争片"},
    {"type_id": "6", "type_name": "动画片"},
    {"type_id": "7", "type_name": "爱情片"},
    {"type_id": "8", "type_name": "综艺片"},
    {"type_id": "9", "type_name": "剧情片"},
    {"type_id": "12", "type_name": "MTV"},
]


def clean(value):
    text = re.sub(r"<[^>]*>", " ", str(value or ""))
    text = html_lib.unescape(text)
    text = text.replace("\xa0", " ")
    return re.sub(r"\s+", " ", text).strip()


def page_of(value):
    try:
        return max(1, int(value))
    except Exception:
        return 1


def remarks(meta):
    text = clean(meta)
    if text:
        return BRAND + " | " + text
    return BRAND


def brand_block(body_lines):
    lines = [
        "🦋 蝴蝶影视交流群: @tvshare23",
        "当前主站: " + HOST + BASE,
        "━" * 28,
    ]
    return "\n".join(lines + body_lines)


def abs_url(path):
    text = str(path or "").strip()
    if not text:
        return ""
    if re.match(r"^https?://", text, re.I):
        url = text
    elif text.startswith("//"):
        url = "http:" + text
    elif text.startswith("/"):
        url = HOST + text
    elif text.startswith("../"):
        url = HOST + "/" + text[3:]
    elif text.startswith("./"):
        url = HOST + BASE + "/" + text[2:]
    else:
        url = HOST + BASE + "/" + text
    return quote(url, safe=":/?&=#%+@~!$'()*+,;")


class Spider(BaseSpider):
    def __init__(self):
        try:
            super().__init__()
        except Exception:
            pass

    def init(self, extend=""):
        return None

    def _headers(self):
        return {
            "User-Agent": UA,
            "Content-Type": "text/html; charset=gb2312",
            "Referer": HOST + BASE + "/",
        }

    def _get_html(self, url):
        resp = self.net.req(url, {
            "headers": self._headers(),
            "timeout": 8000,
            "buffer": 3,
        })
        if resp.get("error"):
            raise RuntimeError(str(resp.get("error")))
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            raise RuntimeError("HTTP %s" % code)
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            return raw
        return raw.decode("gbk", errors="replace")

    def _list_url(self, tid, page, keyword):
        if keyword:
            word = quote(
                str(keyword).encode("gbk", errors="ignore"), safe=""
            )
        else:
            word = ""
        return (
            HOST + BASE + "/List.asp?classid=" + str(tid)
            + "&searchword=" + word
            + "&page=" + str(page)
        )

    def _parse_list(self, page_html):
        blocks = re.findall(
            r"<DL>(.*?)</DL>", page_html, re.I | re.S
        )
        if not blocks:
            blocks = []
            for block in re.findall(
                r"<li[^>]*>(.*?)</li>", page_html, re.I | re.S
            ):
                if re.search(r"movie\.asp\?classid=", block, re.I):
                    blocks.append(block)
        items = []
        seen = set()
        for block in blocks:
            id_match = re.search(
                r"movie\.asp\?ClassID=(\d+)", block, re.I
            )
            if not id_match:
                continue
            vod_id = id_match.group(1)
            if vod_id in seen:
                continue
            title = ""
            h4 = re.search(
                r'classid="?h4"?[^>]*>.*?<a[^>]*>([^<]+)</a>',
                block,
                re.I | re.S,
            )
            if h4:
                title = clean(h4.group(1))
            if not title:
                title_match = re.search(r'title="([^"]+)"', block, re.I)
                if title_match:
                    title = clean(title_match.group(1))
            title = re.sub(r"\s*在线观看\s*$", "", title).strip()
            if not title:
                continue
            img_match = re.search(
                r'<img[^>]+src="([^"]+)"', block, re.I
            )
            remark = ""
            for span in re.findall(
                r"<span[^>]*>([^<]*)</span>", block, re.I
            ):
                text = clean(span)
                if text:
                    remark = text
            if not remark:
                remark_match = re.search(
                    r"(至\d+集|全\d+集|全集|完结|更新[^<]*)", block
                )
                if remark_match:
                    remark = remark_match.group(1)
            seen.add(vod_id)
            items.append({
                "vod_id": vod_id,
                "vod_name": title,
                "vod_pic": abs_url(
                    img_match.group(1) if img_match else ""
                ),
                "vod_remarks": remarks(remark),
                "style": {"type": "rect", "ratio": RATIO},
            })
        return items

    def homeContent(self, filter):
        return {"class": CLASSES}

    def homeVideoContent(self):
        result = self.categoryContent("10", "1", False, {})
        return {"list": result["list"]}

    def categoryContent(self, tid, pg, filter, extend):
        page = page_of(pg)
        page_html = self._get_html(self._list_url(tid, page, ""))
        cards = self._parse_list(page_html)
        return {
            "page": page,
            "pagecount": page + 1 if cards else page,
            "limit": 14,
            "total": 0,
            "list": cards,
        }

    def searchContent(self, key, quick, pg="1"):
        page = page_of(pg)
        page_html = self._get_html(self._list_url("30", page, key))
        cards = self._parse_list(page_html)
        return {
            "page": page,
            "pagecount": page + 1 if cards else page,
            "limit": 14,
            "total": 0,
            "list": cards,
        }

    def _detail(self, video_id):
        vod_id = str(video_id)
        url = HOST + BASE + "/movie.asp?ClassID=" + quote(
            vod_id, safe=""
        )
        page_html = self._get_html(url)

        title = ""
        match = re.search(
            r'classid="?h4"?[^>]*>([^<]+)<', page_html, re.I
        )
        if match:
            title = clean(match.group(1))
        if not title:
            match = re.search(
                r"font-size:25px[^>]*>\s*<b>([^<]+)</b>",
                page_html,
                re.I,
            )
            if match:
                title = clean(match.group(1))
        if not title:
            match = re.search(
                r"<title>([^<]*)</title>", page_html, re.I
            )
            if match:
                title = clean(match.group(1))

        img_match = re.search(
            r'class=intro[^>]*>.{0,1200}?<img[^>]+src="([^"]+)"',
            page_html,
            re.I | re.S,
        )
        if not img_match:
            pos = page_html.find("font-size:25px")
            if pos >= 0:
                before = page_html[max(0, pos - 1500):pos]
                img_match = re.search(
                    r'<img[^>]+src="([^"]+)"', before, re.I
                )
        if not img_match:
            img_match = re.search(
                r'<img[^>]+src="([^"]*movjpg[^"]*)"',
                page_html,
                re.I,
            )
        pic = abs_url(img_match.group(1) if img_match else "")

        def field(pattern):
            found = re.search(pattern, page_html, re.I)
            return clean(found.group(1)) if found else ""

        actor = field(r"主\s*演[：:]\s*([^<\r\n]+)")
        type_name = field(r"类\s*型[：:]\s*([^<\r\n]+)")
        area = field(r"(?:拍摄地\s*区|地\s*区)[：:]\s*([^<\r\n]+)")
        year = field(r"(?:年\s*代|发\s*行)[：:]\s*(\d{4})")

        story = ""
        match = re.search(
            r"剧情介绍</H4></DIV>\s*<DIV class=textnr>"
            r"\s*<DIV class=cont>\s*<P>(.*?)</P>",
            page_html,
            re.I | re.S,
        )
        if match:
            story = clean(match.group(1))
        if not story:
            match = re.search(
                r"《剧情介绍》[：:]?</font></b></p>\s*(.*?)</div>",
                page_html,
                re.I | re.S,
            )
            if match:
                story = clean(match.group(1))
        if not story:
            pos = page_html.find("剧情介绍")
            if pos >= 0:
                story = clean(
                    re.sub(
                        r"^剧情介绍[：:]?",
                        "",
                        page_html[pos:pos + 3000],
                    )
                )

        episodes = []
        seen = set()
        pattern = (
            r"senfe\(this,\s*document\.xx\.aa,\s*(\d+),\s*(\d+),"
            r'\s*"([^"]*)"\)[^>]*>([^<]*)<'
        )
        for found in re.finditer(pattern, page_html, re.I):
            class_id = found.group(1)
            mov_no = found.group(2)
            key = class_id + "_" + mov_no
            if key in seen:
                continue
            seen.add(key)
            name = clean(found.group(4)) or ("第" + mov_no + "集")
            name = name.replace("$", "").replace("#", "")
            play = (
                HOST + "/PlayMov.asp?ClassId=" + class_id
                + "&video=2&exe=0&down=0&movNo=" + mov_no
                + "&vgver=undefined&ClientIP=" + CLIENT_IP
            )
            episodes.append(name + "$" + play)
        if not episodes:
            raise RuntimeError("新闪雷未返回可播集数")

        if actor:
            vod_actor = actor + " 🦋 TG群: @tvshare23"
        else:
            vod_actor = "🦋 TG群: @tvshare23"
        if story:
            content = brand_block([story])
        else:
            content = brand_block([
                "标题：" + title,
                "分类：" + type_name,
                "片源：" + HOST + BASE,
                "编号：" + vod_id,
            ])
        return {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "type_name": type_name,
            "vod_year": year,
            "vod_area": area,
            "vod_actor": vod_actor,
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": content,
            "vod_remarks": remarks("共%s集" % len(episodes)),
            "vod_play_from": "蝴蝶专线",
            "vod_play_url": "#".join(episodes),
            "style": {"type": "rect", "ratio": RATIO},
        }

    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        try:
            vods = [self._detail(video_id) for video_id in ids]
        except Exception as error:
            return {"list": [], "msg": str(error)}
        return {"list": vods}

    def playerContent(self, flag, id, vipFlags):
        page_html = self._get_html(str(id or ""))
        match = re.search(r"push\('([^']+)'", page_html, re.I)
        if not match:
            match = re.search(r'push\("([^"]+)"', page_html, re.I)
        if not match:
            return {
                "parse": 0,
                "url": "",
                "msg": "新闪雷未返回播放地址",
            }
        url = re.sub(
            r"^https?://(?:[\d.]+|[\w\-]+)(?::\d+)?/",
            HOST + "/",
            match.group(1),
            flags=re.I,
        )
        return {
            "parse": 0,
            "url": url,
            "header": {
                "User-Agent": UA,
                "Referer": HOST + BASE + "/",
            },
        }

    def liveContent(self, url=""):
        return ""

    def manualVideoCheck(self):
        return False

    def isVideoFormat(self, url):
        text = str(url or "").lower()
        return ".m3u8" in text or ".mp4" in text

    def action(self, action):
        return {"msg": "ok"}

    def proxy(self, params):
        return [404, "text/plain", b"Proxy not configured"]

    def destroy(self):
        return None
