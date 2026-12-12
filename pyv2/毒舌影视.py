import gzip
import hashlib
import json
import re
import zlib
from urllib.parse import quote, urlsplit

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000
PAGE_SIZE = 45
COUNT_COPY_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)")


def format_remarks(brand, meta):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    CARD_LI_RE = re.compile(r"<li[^>]*>([\s\S]*?)</li>", re.I)
    EP_A_RE = re.compile(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "毒舌影视"
        self.siteUrl = "https://m.xnhrsb.com"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "毒舌影视"
        self.posterRatio = 0.75
        self.pageSize = PAGE_SIZE
        self.ua = "Mozilla/5.0 (Linux; Android 10; Mobile) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Mobile Safari/537.36"
        self.options = {}
        self.sorts = [
            ("", "全部"),
            ("time", "按时间"),
            ("hits", "按人气"),
            ("score", "按评分")
        ]
        self.classes = [
            {"type_id": "1", "type_name": "电影"},
            {"type_id": "2", "type_name": "电视剧"},
            {"type_id": "3", "type_name": "综艺"},
            {"type_id": "4", "type_name": "动漫"},
            {"type_id": "5", "type_name": "短剧"},
            {"type_id": "duoban", "type_name": "豆瓣Top250"}
        ]
        self.filter_defs = {
            "1": [
                ("class", "影片类型", [
                    "", "喜剧", "爱情", "恐怖", "动作", "科幻", "剧情",
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                    "战争", "警匪", "犯罪", "动画", "奇幻", "武侠", "冒险",
                    "枪战", "悬疑", "惊悚", "经典", "青春", "文艺", "微电影",
                    "古装", "历史", "运动", "农村", "儿童", "网络电影"
                ]),
                ("area", "地区", [
                    "", "大陆", "香港", "台湾", "美国", "法国", "英国",
                    "日本", "韩国", "德国", "泰国", "印度", "意大利",
                    "西班牙", "加拿大", "其他"
                ]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "法语", "德语", "其它"])
            ],
            "2": [
                ("class", "影片类型", ["", "古装", "战争", "青春偶像", "喜剧", "家庭", "犯罪", "动作", "奇幻", "剧情", "历史", "经典", "乡村", "情景", "商战", "网剧", "其他"]),
                ("area", "地区", ["", "内地", "韩国", "香港", "台湾", "日本", "美国", "泰国", "英国", "新加坡", "其他"]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "其它"])
            ],
            "3": [
                ("class", "影片类型", ["", "选秀", "情感", "访谈", "播报", "旅游", "音乐", "美食", "纪实", "曲艺", "生活", "游戏互动", "财经", "求职"]),
                ("area", "地区", ["", "内地", "港台", "日韩", "欧美"]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "其它"])
            ],
            "4": [
                ("class", "影片类型", [
                    "", "情感", "科幻", "热血", "推理", "搞笑", "冒险",
                    "萝莉", "校园", "动作", "机战", "运动", "战争", "少年",
                    "少女", "社会", "原创", "亲子", "益智", "励志", "其他"
                ]),
                ("area", "地区", ["", "国产", "日本", "欧美", "其他"]),
                ("lang", "语言", ["", "国语", "英语", "粤语", "闽南语", "韩语", "日语", "其它"])
            ],
            "5": [
                ("class", "影片类型", ["", "短剧"]),
                ("area", "地区", ["", "大陆"]),
                ("lang", "语言", ["", "国语"])
            ],
            "duoban": [
                ("class", "影片类型", ["", "动作片", "喜剧片", "爱情片", "科幻片", "恐怖片", "剧情片", "战争片", "纪录片", "悬疑片", "犯罪片"])
            ]
        }

    def init(self, extend=""):
        options = {}
        if isinstance(extend, dict):
            options = extend
        elif isinstance(extend, str):
            text = extend.strip()
            if text.startswith("http"):
                options = {"host": text}
            elif text:
                try:
                    parsed = json.loads(text)
                except Exception:
                    parsed = {}
                options = parsed if isinstance(parsed, dict) else {}
        self.options = options
        host = str(options.get("host") or "").strip().rstrip("/")
        if host.startswith("http"):
            self.siteUrl = host
        return None

    def _decode(self, raw, headers):
        if isinstance(raw, str):
            return raw
        data = bytes(raw or b"")
        encoding = ""
        if isinstance(headers, dict):
            for key, value in headers.items():
                if str(key).lower() == "content-encoding":
                    encoding = str(value or "").lower()
                    break
        if data[:2] == b"\x1f\x8b" or "gzip" in encoding:
            try:
                data = gzip.decompress(data)
            except Exception:
                pass
        elif "deflate" in encoding:
            try:
                data = zlib.decompress(data)
            except Exception:
                try:
                    data = zlib.decompress(data, -zlib.MAX_WBITS)
                except Exception:
                    pass
        return data.decode("utf-8", "ignore")

    def _request_raw(self, url, extra_headers=None, post_data=None):
        headers = {
            "User-Agent": self.ua,
            "Referer": self.siteUrl + "/",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Connection": "keep-alive"
        }
        if extra_headers:
            headers.update(extra_headers)
        options = {
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
            "cookie": True
        }
        if post_data is not None:
            options["method"] = "POST"
            options["body"] = post_data
        resp = self._req(url, options)
        if resp is not None:
            return resp
        if url.startswith("https://"):
            fallback = "http://" + url[8:]
            resp = self._req(fallback, options)
            if resp is not None:
                return resp
        return 0, ""

    def _req(self, url, options):
        try:
            resp = self.net.req(url, options)
        except Exception:
            return None
        if not isinstance(resp, dict) or resp.get("error"):
            return None
        code = int(resp.get("code") or 0)
        text = self._decode(resp.get("content"), resp.get("headers"))
        return code, text

    def _solve_pow(self, challenge, difficulty):
        try:
            diff = int(difficulty)
        except Exception:
            diff = 4
        target = "0" * diff
        for nonce in range(200000):
            digest = hashlib.sha256((str(challenge) + str(nonce)).encode("utf-8")).hexdigest()
            if digest.startswith(target):
                return nonce, digest
        return None, None

    def _fetch(self, target_url):
        full = target_url
        if not full.startswith("http"):
            full = self.siteUrl + "/" + full.lstrip("/")
        status, html = self._request_raw(full)
        if status == 408 or "Bot detection" in html or "安全绿色" in html:
            self._request_raw(self.siteUrl + "/")
            _s, init_text = self._request_raw(self.siteUrl + "/__xcdn/captcha/api/init")
            try:
                init_data = json.loads(init_text or "{}")
            except Exception:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                init_data = {}
            challenge = init_data.get("challenge") or ""
            difficulty = init_data.get("difficulty") or 4
            if challenge:
                nonce, digest = self._solve_pow(challenge, difficulty)
                if nonce is not None:
                    verify_headers = {
                        "Content-Type": "application/json;charset=UTF-8",
                        "X-CDN-VERIFY-NONCE": str(nonce),
                        "X-CDN-VERIFY-RESULT": digest
                    }
                    verify_body = json.dumps({
                        "challenge": challenge,
                        "nonce": nonce
                    })
                    self._request_raw(self.siteUrl + "/__xcdn/captcha/api/verify", verify_headers, verify_body)
                    _status2, html = self._request_raw(full)
        return html or ""

    def _clean(self, text):
        if not text:
            return ""
        value = str(text)
        value = re.sub(r"<[^>]+>", " ", value)
        value = value.replace("&nbsp;", " ")
        value = value.replace("&amp;", "&")
        value = value.replace("&quot;", '"')
        value = value.replace("&#39;", "'")
        value = value.replace("&lt;", "<")
        value = value.replace("&gt;", ">")
        return re.sub(r"\s+", " ", value).strip()

    def _count_copy(self, text):
        value = str(text or "")
        return "解析汇聚" in value or bool(COUNT_COPY_RE.search(value))

    def _banned(self, text):
        value = str(text or "")
        return "导演" in value or self._count_copy(value)

    def _clean_desc(self, raw):
        if not raw:
            return ""
        text = str(raw)
        text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
        kept = []
        for line in text.splitlines():
            clean_line = self._clean(line)
            if not clean_line:
                continue
            if self._banned(clean_line):
                continue
            kept.append(clean_line)
        joined = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if not joined or self._banned(joined):
            return ""
        if joined in ("暂无剧情简介", "暂无简介", "无简介", "暂无"):
            return ""
        return joined

    def _summary_field(self, value):
        field = self._clean(value)
        field = field.replace("导演", "导·演")
        return field

    def _structured_body(self, parts):
        cleaned = []
        for part in parts:
            field = self._summary_field(part)
            if not field:
                continue
            if self._count_copy(field):
                continue
            cleaned.append(field)
        while cleaned:
            line = " · ".join(cleaned)
            if not self._banned(line):
                return line
            cleaned.pop()
        return ""

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _summary(self, desc, parts):
        lines = self._brand_block()
        body = self._clean_desc(desc)
        if not body:
            body = self._structured_body(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _format_pic(self, raw_pic):
        if not raw_pic:
            return ""
        clean = str(raw_pic).strip().replace("&amp;", "&")
        if clean.startswith("//"):
            return "https:" + clean
        if clean.startswith("/"):
            return self.siteUrl + clean
        if not clean.startswith("http"):
            return self.siteUrl + "/" + clean
        return clean

    def _parse_cards(self, html_text):
        items = []
        main = str(html_text or "")
        if '<div class="mrb"' in main:
            main = main.split('<div class="mrb"', 1)[1]
            if '<div class="page"' in main:
                main = main.split('<div class="page"', 1)[0]
        seen = set()
        for block in self.CARD_LI_RE.findall(main):
            hm = re.search(r'<a[^>]+href=["\']([^"\']+)["\']', block, re.I)
            pm = re.search(r'<img[^>]+(?:data-original|src)=["\']([^"\']+)["\']', block, re.I)
            nm = re.search(r'<(?:span|h3|h2|p)[^>]*class=["\'](?:dytit|name|title)["\'][^>]*>([\s\S]*?)</', block, re.I)
            if not (hm and pm and nm):
                continue
            raw_href = hm.group(1).strip()
            if raw_href in ("/", "#", self.siteUrl, self.siteUrl + "/") or "dsshiyisw" in raw_href or "javascript" in raw_href:
                continue
            title = self._clean(nm.group(1))
            if not title or title == "未命名视频":
                continue
            if raw_href in seen:
                continue
            seen.add(raw_href)
            remark = ""
            rm = re.search(r'<span[^>]*class=["\']hdinfo["\'][^>]*>([\s\S]*?)</span>', block, re.I)
            if rm:
                remark = re.sub(r"[\r\n\t]+", " ", self._clean(rm.group(1))).strip()
            items.append({
                "vod_id": raw_href,
                "vod_name": title,
                "vod_pic": self._format_pic(pm.group(1).strip()),
                "vod_remarks": format_remarks(self.brandName, remark),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return items

    def _max_page(self, html_text, tid):
        pattern = r"/dsshiyisw/" + re.escape(str(tid)) + r"--------(\d+)---"
        pages = [int(value) for value in re.findall(pattern, str(html_text or ""))]
        return max(pages) if pages else 0

    def _filter_rows(self, tid):
        rows = []
        defs = self.filter_defs.get(tid) or []
        by_key = {}
        for key, label, values in defs:
            by_key[key] = (label, values)
        order = ["class", "year", "area", "lang", "letter", "by"]
        for key in order:
            if key == "year":
                if tid == "duoban":
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                    continue
                if tid == "5":
                    years = ["", "2026", "2025", "2024", "2023", "2022"]
                else:
                    years = [""] + [str(y) for y in range(2026, 2003, -1)]
                value = []
                for year in years:
                    value.append({
                        "n": year if year else "全部",
                        "v": year
                    })
                rows.append({
                    "key": "year",
                    "name": "年份",
                    "init": years[0],
                    "value": value
                })
            elif key == "letter":
                if tid == "duoban":
                    continue
                letters = [""] + [chr(c) for c in range(65, 91)] + ["0-9"]
                value = []
                for letter in letters:
                    label = letter if letter else "全部"
                    if letter == "0-9":
                        label = "0~9"
                    value.append({
                        "n": label,
                        "v": letter
                    })
                rows.append({
                    "key": "letter",
                    "name": "字母",
                    "init": letters[0],
                    "value": value
                })
            elif key == "by":
                if tid == "duoban":
                    continue
                value = []
                for sort_value, sort_name in self.sorts:
                    value.append({
                        "n": sort_name,
                        "v": sort_value
                    })
                rows.append({
                    "key": "by",
                    "name": "排序",
                    "init": self.sorts[0][0],
                    "value": value
                })
            elif key in by_key:
                label, values = by_key[key]
                value = []
                for option in values:
                    value.append({
                        "n": option if option else "全部",
                        "v": option
                    })
                rows.append({
                    "key": key,
                    "name": label,
                    "init": values[0],
                    "value": value
                })
        return rows

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        return page if page >= 1 else 1

    def _page_result(self, items, page, pagecount):
        if not items:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": self.pageSize,
                "total": 0
            }
        return {
            "list": items,
            "page": page,
            "pagecount": pagecount,
            "limit": self.pageSize,
            "total": 0
        }

    def homeContent(self, filter):
        result = {"class": [dict(item) for item in self.classes]}
        if filter:
            filters = {}
            for item in self.classes:
                filters[item["type_id"]] = self._filter_rows(item["type_id"])
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.siteUrl + "/dsshiyisw/1-----------.html")
        return {"list": self._parse_cards(html_text)}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        cid = str(tid or "1")
        ext = extend if isinstance(extend, dict) else {}

        def enc(value):
            text = str(value or "")
            return quote(text, safe="") if text else ""

        parts = [
            cid,
            enc(ext.get("area")),
            enc(ext.get("by")),
            enc(ext.get("class")),
            enc(ext.get("lang")),
            enc(ext.get("letter")),
            "",
            "",
            str(page) if page > 1 else "",
            "",
            "",
            enc(ext.get("year"))
        ]
        url = self.siteUrl + "/dsshiyisw/" + "-".join(parts) + ".html"
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        max_page = self._max_page(html_text, cid)
        if max_page > 0:
            pagecount = max_page if max_page >= page else page
        else:
            pagecount = page + 1 if len(items) >= self.pageSize else page
        return self._page_result(items, page, pagecount)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._page_result([], page, 1)
        url = self.siteUrl + "/dsshiyisc/" + quote(keyword, safe="") + "----------" + str(page) + "---.html"
        html_text = self._fetch(url)
        items = self._parse_cards(html_text)
        nav_pages = [int(value) for value in re.findall(r"/dsshiyisc/[^\"']*----------(\d+)---", html_text)]
        if nav_pages:
            max_page = max(nav_pages)
            pagecount = max_page if max_page >= page else page
        else:
            pagecount = page + 1 if len(items) >= self.pageSize else page
        return self._page_result(items, page, pagecount)

    def _related_names(self, html_text, self_href):
        names = []
        anchor = html_text.find("猜您还喜欢以下电影")
        if anchor < 0:
            anchor = html_text.find("cai_list")
        if anchor < 0:
            return names
        segment = html_text[anchor:]
        for match in re.finditer(r'<a[^>]+href=["\'](/dsshiyidt/\d+\.html)["\'][^>]*>([\s\S]*?)</a>', segment, re.I):
            href = match.group(1)
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            if href == self_href:
                continue
            title = self._clean(match.group(2))
            if not title:
                img = re.search(r'alt=["\']([^"\']+)["\']', match.group(2), re.I)
                title = self._clean(img.group(1)) if img else ""
            if title and title not in names:
                names.append(title)
            if len(names) >= 6:
                break
        if len(names) < 6:
            for match in re.finditer(r'<h3[^>]*class=["\']dytit["\'][^>]*>\s*<a[^>]+href=["\'](/dsshiyidt/\d+\.html)["\'][^>]*>([^<]+)</a>', segment, re.I):
                if match.group(1) == self_href:
                    continue
                title = self._clean(match.group(2))
                if title and title not in names:
                    names.append(title)
                if len(names) >= 6:
                    break
        return names

    def _detail(self, video_id):
        item_id = str(video_id or "").strip()
        if not item_id:
            raise ValueError("empty video id")
        target = item_id
        if not target.startswith("http"):
            target = self.siteUrl + "/" + target.lstrip("/")
        html_text = self._fetch(target)
        if not html_text:
            raise RuntimeError("detail fetch failed")
        h1 = re.search(r"<h1>([\s\S]*?)</h1>", html_text, re.I)
        title = self._clean(h1.group(1)) if h1 else ""
        pic = ""
        pm = re.search(r'<div[^>]*class=["\']dyimg[^\"\']*["\'][^>]*>[\s\S]*?<img[^>]+src=["\']([^"\']+)["\']', html_text, re.I)
        if pm:
            pic = self._format_pic(pm.group(1).strip())
        desc = ""
        dm = re.search(r'<div[^>]*class=["\']yp_context["\'][^>]*>([\s\S]*?)</div>', html_text, re.I)
        if dm:
            desc = dm.group(1)
        boxes = re.findall(r'<div[^>]*class=["\']mi_paly_box["\'][^>]*>([\s\S]*?)</div>\s*</div>\s*</div>', html_text, re.I)
        if not boxes:
            boxes = re.findall(r'<div[^>]*class=["\']mi_paly_box["\'][^>]*>([\s\S]*?)(?=<div[^>]*class=["\']mi_paly_box["\']|$)', html_text, re.I)
        if not title and not boxes:
            raise ValueError("未找到该视频")
        if not title:
            title = "高清正片"
        froms = []
        play_urls = []
        for b, box in enumerate(boxes):
            tm = re.search(r'<div[^>]*class=["\']ypxingq_t["\'][^>]*>([\s\S]*?)</div>', box, re.I)
            raw_line = self._clean(tm.group(1)) if tm else ""
            clean_line = raw_line.replace("-在线播放", "").strip() or ("线路 " + str(b + 1))
            eps = []
            ep_idx = 1
            for am in self.EP_A_RE.finditer(box):
                href = am.group(1).strip()
                ep_text = self._clean(am.group(2))
                if "app2.zstv47" in href or "APP" in ep_text or "下载" in ep_text:
                    continue
                if "/dsshiyipy/" not in href and "play" not in href:
                    continue
                full_href = href if href.startswith("http") else self.siteUrl + "/" + href.lstrip("/")
                ep_name = (ep_text or ("第 " + str(ep_idx) + " 集")).replace("$", "").replace("#", "").strip() or ("第 " + str(ep_idx) + " 集")
                value = json.dumps({"playUrl": full_href}, ensure_ascii=False)
                eps.append(ep_name + "$" + value)
                ep_idx += 1
            if eps:
                froms.append("🦋 " + clean_line)
                play_urls.append("#".join(eps))
        if not froms:
            froms = ["🦋 蝴蝶专线"]
            play_urls = ["正片$" + json.dumps({"playUrl": target}, ensure_ascii=False)]
        self_href = item_id if item_id.startswith("/") else "/" + item_id.lstrip("/")
        related_names = self._related_names(html_text, self_href)
        number = item_id
        number_match = re.search(r"(\d+)", item_id)
        if number_match:
            number = number_match.group(1)
        parts = ["标题：%s" % title]
        parts.append("片源：%s" % self.lineName)
        parts.append("编号：%s" % number)
        if related_names:
            parts.append("相关推荐：%s" % "、".join(related_names[:6]))
        vod = {
            "vod_id": item_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, ""),
            "vod_content": self._summary(desc, parts),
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

    def _format_for(self, url):
        path = urlsplit(str(url or "")).path.lower()
        if path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            return ""
        return "hls"

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_url = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_url = str(data.get("playUrl") or "").strip()
        except Exception:
            pass
        if not play_url:
            play_url = str(id or "").strip()
        if not play_url.startswith("http"):
            play_url = self.siteUrl + "/" + play_url.lstrip("/")
        html_text = self._fetch(play_url)
        headers = {
            "User-Agent": self.ua,
            "Referer": play_url
        }
        target_media = ""
        scope = html_text
        anchor = html_text.find("player_aaaa")
        if anchor >= 0:
            scope = html_text[anchor:]
        um = re.search(r'"url"\s*:\s*"([^"]+)"', scope)
        if not um and scope is not html_text:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            um = re.search(r'"url"\s*:\s*"([^"]+)"', html_text)
        if um:
            raw_target = um.group(1).replace("\\/", "/")
            if ".m3u8" in raw_target or ".mp4" in raw_target:
                target_media = raw_target
        if target_media and target_media.startswith("http"):
            result = {
                "parse": 0,
                "playUrl": "",
                "url": target_media,
                "header": headers
            }
            media_format = self._format_for(target_media)
            if media_format:
                result["format"] = media_format
            return result
        im = re.search(r'<iframe[^>]+src=["\']([^"\']+)["\']', html_text, re.I)
        if im:
            cand = im.group(1).strip()
            if cand.startswith("//"):
                cand = "https:" + cand
            elif cand.startswith("/"):
                cand = self.siteUrl + cand
            return {
                "parse": 1,
                "playUrl": "",
                "url": cand,
                "header": headers
            }
        return {
            "parse": 1,
            "playUrl": "",
            "url": play_url,
            "header": {
                "User-Agent": self.ua,
                "Referer": self.siteUrl + "/"
            }
        }

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mp4", ".flv", ".ts", ".mkv", ".mpd"))

    def manualVideoCheck(self):
        return False

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

    def destroy(self):
        self.options = {}
        return None

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
