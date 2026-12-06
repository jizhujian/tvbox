# 北斗影院 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import base64
import gzip
import html as html_lib
import json
import re
import zlib

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 24


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    DOMAINS = [
        'http://www.bdjmcc.com',
        'https://www.bdjmcc.com',
        'http://bdjmcc.com',
        'https://bdjmcc.com',
    ]
    UA = "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    BLOCK_KEYWORDS = [
        '发布页',
        'enter-link',
        'enter-maomi',
        '点击进入',
        'Just a moment...',
        'Attention Required',
    ]
    NOISE_WORDS = [
        '上一页',
        '下一页',
        '尾页',
        '首页',
        '查看更多',
        '详情',
    ]
    CLASSES = [
        (
            'A051pCM47kBg2',
            '连续剧',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A0hLbxS3mdi9Z',
                    '国产剧',
                ),
                (
                    'A3acP230qrYEa',
                    '港台剧',
                ),
                (
                    'A26Nql80kYj9l',
                    '欧美剧',
                ),
                (
                    'A0lzOAf2AnMYc',
                    '韩国剧',
                ),
                (
                    'A3CGBFG0fQSp3',
                    '日本剧',
                ),
                (
                    'A1Orj7n0sv4s5',
                    '泰国剧',
                ),
                (
                    'A3yycoq1C7ZVU',
                    '其他剧',
                ),
            ],
        ),
        (
            'A1sQHJp3ggh3P',
            '电影',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A2ZwOUA4eaYwf',
                    '喜剧',
                ),
                (
                    'A0mXwMh43XY4p',
                    '动作',
                ),
                (
                    'A3Meq3k0Tezgj',
                    '爱情',
                ),
                (
                    'A4SXB0s2ndOVj',
                    '恐怖',
                ),
                (
                    'A2f8itP1la8Rv',
                    '犯罪',
                ),
                (
                    'A1AuA9U0K1cOR',
                    '剧情',
                ),
                (
                    'A44AxE519ugB7',
                    '奇幻',
                ),
                (
                    'A2GmV6c1gqj6w',
                    '战争',
                ),
                (
                    'A0TO2z91gaOAS',
                    '悬疑',
                ),
                (
                    'A4l8WCO4HYvub',
                    '动画',
                ),
                (
                    'A1ZGNwH3MCXg7',
                    '科幻',
                ),
                (
                    'A2Uk44v27gayS',
                    '其他片',
                ),
            ],
        ),
        (
            'A2yIcGx03608i',
            '动漫',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A2BaAhN0y27Zr',
                    '国漫',
                ),
                (
                    'A0OBiZu0aFUwF',
                    '日漫',
                ),
                (
                    'A3HSVeV2PEdwr',
                    '其他动漫',
                ),
            ],
        ),
        (
            'A1U43X24bwf2t',
            '综艺',
            [
                (
                    '',
                    '全部',
                ),
                (
                    'A1jf2kl0SLzeU',
                    '国产综艺',
                ),
                (
                    'A4gUjzb24vEsg',
                    '港澳综艺',
                ),
                (
                    'A1nDwua2qYC8K',
                    '日韩综艺',
                ),
                (
                    'A2t6Hri39mDKQ',
                    '其他综艺',
                ),
            ],
        ),
    ]
    CARD_RE = re.compile(r'<a[^>]+href=["\'](/v/[a-zA-Z0-9_-]+\.html)["\'][^>]*>([\s\S]*?)</a>', re.I)
    EP_RE = re.compile(r'<a\s+[^>]*href=["\'](/p/[^"\']+)["\'][^>]*>([\s\S]*?)</a>', re.I)

    def init(self, extend=""):
        self.custom = ""
        if isinstance(extend, dict):
            host = str(extend.get("host") or "").strip()
            if host.startswith("http"):
                self.custom = host.rstrip("/")
        elif isinstance(extend, str) and extend.strip().startswith("http"):
            self.custom = extend.strip().rstrip("/")
        self.domain = self.custom or self.DOMAINS[0]
        self.meta = {}
        return None

    def _valid(self, text):
        if not text or len(text) < 300:
            return False
        return not any(k in text for k in self.BLOCK_KEYWORDS)

    def _get(self, url, referer=""):
        headers = {
            "User-Agent": self.UA,
            "Referer": referer or (url.rsplit("/", 1)[0] + "/"),
            "Accept": "*/*",
            "Accept-Language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7",
            "Accept-Encoding": "gzip, deflate",
        }
        try:
            resp = self.net.req(url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3})
        except Exception:
            return ""
        if resp.get("error"):
            return ""
        if resp.get("code", 0) != 200:
            return ""
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
        if raw.startswith(b"\x1f\x8b") or enc == "gzip":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                return ""
        elif enc == "deflate":
            try:
                raw = zlib.decompress(raw)
            except Exception:
                try:
                    raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                except Exception:
                    return ""
        return raw.decode("utf-8", "replace") if raw else ""

    def _fetch_safe(self, path):
        if path.startswith("http://") or path.startswith("https://"):
            return self._get(path), path
        candidates = [self.domain] + [d for d in self.DOMAINS if d != self.domain]
        if self.custom:
            candidates = [self.custom]
        for domain in candidates:
            url = domain + (path if path.startswith("/") else "/" + path)
            text = self._get(url, domain + "/")
            if text and self._valid(text):
                self.domain = domain
                return text, url
            if text and domain == candidates[-1]:
                return text, url
        return "", ""

    def _strip(self, s):
        if not s:
            return ""
        t = re.sub(r"<[^>]+>", "", str(s))
        t = html_lib.unescape(t)
        return re.sub(r"\s+", " ", t).strip()

    def _fix_url(self, u):
        if not u:
            return ""
        t = str(u).strip()
        if t.startswith("//"):
            return "https:" + t
        if t.startswith("http://") or t.startswith("https://"):
            return t
        if t.startswith("/"):
            return self.domain + t
        return self.domain + "/" + t

    def _parse_cards(self, html_text):
        items = []
        if not html_text:
            return items
        seen = set()
        for m in self.CARD_RE.finditer(html_text):
            href, block = m.group(1), m.group(0)
            if href in seen:
                continue
            tm = re.search(r'title=["\']([^"\']+)["\']', block, re.I)
            title = self._strip(tm.group(1)) if tm else self._strip(block)
            if not title or len(title) <= 1 or any(w in title for w in self.NOISE_WORDS):
                continue
            seen.add(href)
            pic = ""
            pm = re.search(r'data-original=["\']([^"\']+)["\']', block, re.I)
            if pm:
                pic = pm.group(1).strip()
            if not pic:
                sm = re.search(r'src=["\']([^"\']+)["\']', block, re.I)
                if sm and not sm.group(1).strip().startswith("data:image"):
                    pic = sm.group(1).strip()
            pic = self._fix_url(pic)
            remark = ""
            rm = (re.search(r'<span[^>]*class=["\'][^"\']*dfgdfgf[^"\']*["\'][^>]*>([\s\S]*?)</span>', block, re.I) or
                  re.search(r'<span[^>]*class=["\'][^"\']*(?:remarks|note|state|text-right)[^"\']*["\'][^>]*>([\s\S]*?)</span>', block, re.I))
            if rm:
                remark = self._strip(rm.group(1))
            self.meta[href] = {"title": title, "pic": pic}
            items.append({
                "vod_id": href,
                "vod_name": title,
                "vod_pic": pic,
                "vod_remarks": format_remarks("蝴蝶影视", remark),
                "style": {"type": "rect", "ratio": 0.67},
            })
        return items

    def homeContent(self, filter=False):
        classes = [{"type_id": cid, "type_name": name} for cid, name, _ in self.CLASSES]
        result = {"class": classes}
        if filter:
            filters = {}
            for cid, name, opts in self.CLASSES:
                filters[cid] = [{"key": "sub_tid", "name": "类型", "init": "", "value": [{"n": n, "v": v} for v, n in opts]}]
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        text, _url = self._fetch_safe("/")
        return {"list": self._parse_cards(text)[:18]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        clean_tid = str(tid or "A051pCM47kBg2").strip("/")
        actual = str(ext.get("sub_tid") or "") or clean_tid
        text, _url = self._fetch_safe("/list/" + actual + "/" + str(page) + ".html")
        items = self._parse_cards(text)
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        token = base64.b64encode(keyword.encode("utf-8")).decode().replace("=", "")
        text, _url = self._fetch_safe("/search/" + token + "/" + str(page) + ".html")
        items = self._parse_cards(text)
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def _detail(self, video_id):
        raw_id = str(video_id or "").strip()
        if not raw_id:
            raise ValueError("empty video id")
        detail_path = raw_id
        if raw_id.startswith("v_"):
            try:
                b64 = raw_id[2:]
                pad = len(b64) % 4
                if pad:
                    b64 += "=" * (4 - pad)
                detail_path = base64.b64decode(b64).decode("utf-8", "replace")
            except Exception:
                detail_path = raw_id
        text, _url = self._fetch_safe(detail_path)
        if not text:
            raise RuntimeError("详情请求失败")
        title = "未知片名"
        h1 = re.search(r"<h1[^>]*>([\s\S]*?)</h1>", text, re.I)
        if h1:
            title = self._strip(h1.group(1))
        desc = ""
        dm = re.search(r'<div[^>]*class=["\'][^"\']*(?:desc|content|detail-content|plot|intro)[^"\']*["\'][^>]*>([\s\S]*?)</div>', text, re.I)
        if dm:
            desc = self._strip(dm.group(1))
        episodes = []
        seen = set()
        for m in self.EP_RE.finditer(text):
            p_href, p_text = m.group(1), m.group(2)
            if p_href in seen:
                continue
            seen.add(p_href)
            ep_name = self._strip(p_text).replace("$", "").replace("#", "").strip() or "播放"
            val = json.dumps({"pHref": p_href}, ensure_ascii=False)
            episodes.append(ep_name + "$" + val)
        cached = self.meta.get(detail_path) or {}
        if title == "未知片名" and cached.get("title"):
            title = cached["title"]
        if not episodes:
            raise ValueError("该视频暂无可播放线路")
        related = []
        for marker in ("猜你喜欢", "相关推荐", "热门推荐", "相关视频"):
            mi = text.find(marker)
            if mi == -1:
                continue
            for card in self._parse_cards(text[mi:]):
                if card["vod_id"] != detail_path and card["vod_id"] not in [r["vod_id"] for r in related]:
                    related.append(card)
            if related:
                break
        related_names = [r["vod_name"] for r in related]
        pic = cached.get("pic") or ""
        if not pic:
            pm = re.search(r'data-original=["\']([^"\']+)["\']', text, re.I) or re.search(r'<img[^>]+src=["\']([^"\']+)["\']', text, re.I)
            if pm and not pm.group(1).strip().startswith("data:image"):
                pic = self._fix_url(pm.group(1).strip())
        play_froms = ["🦋 北斗专线"]
        play_urls = ["#".join(episodes)]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"related": rit["vod_id"]}, ensure_ascii=False))
            if rel_eps:
                play_froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        vod = {
            "vod_id": raw_id,
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": format_remarks("蝴蝶影视", ("全" + str(len(episodes)) + "集") if episodes else ""),
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": self._build_content(desc, title, "影视", "🦋 北斗专线", detail_path, related_names),
            "vod_class": "影视",
            "style": {"type": "rect", "ratio": 0.67},
            "vod_play_from": "$$$".join(play_froms),
            "vod_play_url": "$$$".join(play_urls),
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        return self._detail_result(ids)

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        target = ""
        related_id = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                target = str(data.get("pHref") or "").strip()
                related_id = str(data.get("related") or "").strip()
        except Exception:
            pass
        if related_id:
            rel_text, _u = self._fetch_safe(related_id)
            em = self.EP_RE.search(rel_text or "")
            if em:
                target = em.group(1)
            else:
                return {"parse": 1, "playUrl": "", "url": self._fix_url(related_id), "header": {"User-Agent": self.UA, "Accept": "*/*"}}
        if not target:
            target = str(id or "").strip()
        headers = {"User-Agent": self.UA, "Accept": "*/*"}
        final = ""
        if target.startswith("/p/"):
            sub, _url = self._fetch_safe(target)
            vm = re.search(r"player\.html\?v=([a-zA-Z0-9_-]+)", sub, re.I) or re.search(r"[?&]v=([a-zA-Z0-9_-]+)", sub, re.I)
            if vm:
                v = vm.group(1)
                proxy_url = "https://ttss.langfeng888.com/proxy/" + v
                pheaders = {
                    "User-Agent": self.UA,
                    "Referer": "https://ttss.langfeng888.com/d5xc/player.html?v=" + v,
                    "Accept": "application/json, text/plain, */*",
                }
                try:
                    resp = self.net.req(proxy_url, {"headers": pheaders, "timeout": TIMEOUT_MS, "buffer": 3})
                    if resp.get("error") or not 200 <= resp.get("code", 0) < 300:
                        raise RuntimeError("proxy http")
                    raw = resp.get("content") or b""
                    if isinstance(raw, str):
                        raw = raw.encode("utf-8", "ignore")
                    data = json.loads(raw.decode("utf-8", "replace"))
                    if isinstance(data, dict):
                        final = data.get("url") or (data.get("data") or {}).get("url") or data.get("play_url") or ""
                except Exception:
                    final = ""
        if not final:
            final = target if target.startswith("http") else (self.domain + target)
        play_url = str(final)
        result = {"parse": 0, "playUrl": "", "url": play_url, "header": headers}
        lower = play_url.lower()
        if ".m3u8" not in lower and ".mp4" not in lower:
            result["format"] = "hls"
        return result


    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.domain,
            rule
        ]

    def _summary_field(self, value):
        text = re.sub(r"\s+", " ", str(value or "")).strip()
        return text.replace("导演", "导·演")

    def _summary_banned(self, text):
        t = str(text or "")
        if "导演" in t:
            return True
        if "已为您解析汇聚" in t:
            return True
        if re.search(r"共\s*\d+\s*(集|部|首|个)", t):
            return True
        if re.search(r"已解析\s*\d+", t):
            return True
        if re.search(r"汇聚\s*\d+\s*个", t):
            return True
        return False

    def _build_content(self, desc, title, cat_name, source_name, vid, related_names):
        lines = self._brand_block()
        body = ""
        if desc:
            kept = []
            for raw_line in str(desc).splitlines():
                clean = re.sub(r"\s+", " ", str(raw_line or "")).strip()
                if clean and not self._summary_banned(clean):
                    kept.append(clean)
            body = self._summary_field(" ".join(kept))
            if self._summary_banned(body):
                body = ""
        if not body:
            parts = []
            title_f = self._summary_field(title)
            if title_f:
                parts.append("标题：" + title_f)
            cat_f = self._summary_field(cat_name)
            if cat_f:
                parts.append("分类：" + cat_f)
            src_f = self._summary_field(source_name)
            if src_f:
                parts.append("片源：" + src_f)
            vid_f = self._summary_field(vid)
            if vid_f:
                parts.append("编号：" + vid_f)
            names = []
            for rn in (related_names or [])[:6]:
                nf = self._summary_field(rn)
                if nf:
                    names.append(nf)
            if names:
                parts.append("相关推荐：" + "、".join(names))
            while parts and self._summary_banned(" · ".join(parts)):
                parts.pop()
            body = " · ".join(parts)
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _detail_result(self, ids):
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

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return None

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
