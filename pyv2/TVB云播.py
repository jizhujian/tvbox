# TVB云播 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import base64
import gzip
import html as html_lib
import json
import re
import urllib.parse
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


def _enc(text):
    return urllib.parse.quote(str(text), safe="")


class Spider(BaseSpider):
    DEFAULT_HOST = "http://www.viptvb07.com"
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    JX_HOST = "http://jx.hktvyb.top"
    JX_PARSE = {
        'zijianm3u8': '/index2.php?url=',
        'vwnet': '/index3.php?url=',
        'co': '/index3.php?url=',
        'yunjie': '/index3.php?url=',
        'NSYS': '/index3.php?url=',
        'CO4K': '/index3.php?url=',
        'mp4': '/index.php?url=',
        'mytvb': '/index.php?url=',
        '13yun': '/index.php?url=',
        '189d': '/index.php?url=',
        'hkm3u8': '/index.php?url=',
        'mytv': '/hktvua.php?url=',
        'dbm3u8': '/indexzy.php?url=',
        'bfzym3u8': '/indexzy.php?url=',
        '1080zyk': '/indexzy.php?url=',
        'ffm3u8': '/indexzy.php?url=',
        'lzm3u8': '/indexzy.php?url=',
        'xun4k': '/indexzy.php?url=',
        'wsym3u8': 'http://104.233.148.69:666/xun.php?url=',
    }
    JX_FALLBACK = [
        '/index3.php?url=',
        '/index.php?url=',
        '/indexzy.php?url=',
        '/index2.php?url=',
    ]
    CLASSES = [
        (
            '1',
            '电影',
        ),
        (
            '2',
            '剧集',
        ),
        (
            '3',
            '综艺',
        ),
        (
            '4',
            '动漫',
        ),
        (
            '5',
            '短剧',
        ),
    ]
    SUBS = {
        '1': [
            (
                '6',
                '动作片',
            ),
            (
                '7',
                '喜剧片',
            ),
            (
                '8',
                '爱情片',
            ),
            (
                '9',
                '科幻片',
            ),
            (
                '10',
                '剧情片',
            ),
            (
                '11',
                '恐怖片',
            ),
            (
                '12',
                '战争片',
            ),
        ],
        '2': [
            (
                '13',
                '国产剧',
            ),
            (
                '14',
                '港台剧',
            ),
            (
                '15',
                '日韩剧',
            ),
            (
                '16',
                '欧美剧',
            ),
            (
                '20',
                '海外剧',
            ),
        ],
        '3': [
            (
                '21',
                '大陆综艺',
            ),
            (
                '22',
                '香港综艺',
            ),
            (
                '23',
                '日韩综艺',
            ),
            (
                '24',
                '欧美综艺',
            ),
        ],
        '4': [
            (
                '25',
                '国产动漫',
            ),
            (
                '26',
                '日韩动漫',
            ),
            (
                '27',
                '港台动漫',
            ),
            (
                '28',
                '欧美动漫',
            ),
        ],
        '5': [
            (
                '29',
                '漫剧',
            ),
            (
                '30',
                '玄幻',
            ),
            (
                '31',
                '剧情',
            ),
            (
                '32',
                '权谋',
            ),
            (
                '33',
                '豪门',
            ),
            (
                '34',
                '宫斗',
            ),
            (
                '35',
                '脑洞',
            ),
            (
                '36',
                '科幻',
            ),
            (
                '37',
                '仙侠',
            ),
            (
                '38',
                '悬疑',
            ),
            (
                '39',
                '爱情',
            ),
            (
                '40',
                'AI漫剧',
            ),
            (
                '41',
                '女性成长',
            ),
            (
                '42',
                '旧短剧',
            ),
        ],
    }
    DIMS = {
        '1': {
            'class': [
                '儿童',
                '冒险',
                '农村',
                '剧情',
                '动作',
                '动画',
                '历史',
                '古装',
                '喜剧',
                '奇幻',
                '微电影',
                '恐怖',
                '悬疑',
                '惊悚',
                '战争',
                '文艺',
                '枪战',
                '武侠',
                '爱情',
                '犯罪',
                '科幻',
                '经典',
                '网络电影',
                '警匪',
                '运动',
                '青春',
            ],
            'area': [
                '其他',
                '加拿大',
                '印度',
                '台湾',
                '大陆',
                '德国',
                '意大利',
                '日本',
                '法国',
                '泰国',
                '美国',
                '英国',
                '西班牙',
                '韩国',
                '香港',
            ],
            'lang': [
                '其它',
                '国语',
                '德语',
                '日语',
                '法语',
                '粤语',
                '英语',
                '闽南语',
                '韩语',
            ],
        },
        '2': {
            'class': [
                '乡村',
                '其他',
                '剧情',
                '动作',
                '历史',
                '古装',
                '商战',
                '喜剧',
                '奇幻',
                '家庭',
                '情景',
                '战争',
                '犯罪',
                '经典',
                '网剧',
                '青春偶像',
            ],
            'area': [
                '其他',
                '台湾',
                '大陆',
                '新加坡',
                '日本',
                '泰国',
                '美国',
                '英国',
                '韩国',
                '香港',
            ],
            'lang': [
                '其它',
                '国语',
                '日语',
                '粤语',
                '英语',
                '闽南语',
                '韩语',
            ],
        },
        '3': {
            'class': [
                '情感',
                '播报',
                '旅游',
                '曲艺',
                '求职',
                '游戏互动',
                '生活',
                '纪实',
                '美食',
                '访谈',
                '财经',
                '选秀',
                '音乐',
            ],
            'area': [
                '其他',
                '台湾',
                '大陆',
                '新加坡',
                '日本',
                '泰国',
                '美国',
                '英国',
                '韩国',
                '香港',
            ],
            'lang': [
                '其它',
                '国语',
                '日语',
                '粤语',
                '英语',
                '闽南语',
                '韩语',
            ],
        },
        '4': {
            'class': [
                '亲子',
                '其他',
                '冒险',
                '动作',
                '励志',
                '原创',
                '少女',
                '少年',
                '情感',
                '战争',
                '推理',
                '搞笑',
                '机战',
                '校园',
                '热血',
                '益智',
                '社会',
                '科幻',
                '萝莉',
                '运动',
            ],
            'area': [
                '其他',
                '国产',
                '日本',
                '欧美',
            ],
            'lang': [
                '其它',
                '国语',
                '日语',
                '粤语',
                '英语',
                '闽南语',
                '韩语',
            ],
        },
        '5': {
            'class': [
                '儿童',
                '冒险',
                '农村',
                '剧情',
                '动作',
                '动画',
                '历史',
                '古装',
                '喜剧',
                '奇幻',
                '微电影',
                '恐怖',
                '悬疑',
                '惊悚',
                '战争',
                '文艺',
                '枪战',
                '武侠',
                '爱情',
                '犯罪',
                '科幻',
                '经典',
                '网络电影',
                '警匪',
                '运动',
                '青春',
            ],
            'area': [
                '其他',
                '加拿大',
                '印度',
                '台湾',
                '大陆',
                '德国',
                '意大利',
                '日本',
                '法国',
                '泰国',
                '美国',
                '英国',
                '西班牙',
                '韩国',
                '香港',
            ],
            'lang': [
                '其它',
                '国语',
                '德语',
                '日语',
                '法语',
                '粤语',
                '英语',
                '闽南语',
                '韩语',
            ],
        },
    }
    SORTS = [
        (
            'time',
            '按时间',
        ),
        (
            'hits',
            '按人气',
        ),
        (
            'score',
            '按评分',
        ),
    ]
    LI_RE = re.compile(r"<li[^>]*>[\s\S]*?</li>", re.I)
    CARD_A_RE = re.compile(r'href=["\'](?:/index\.php)?/vod/detail/id/(\d+)\.html["\'][^>]*title=["\']([^"\']*)["\']', re.I)
    CARD_B_RE = re.compile(r'title=["\']([^"\']*)["\'][^>]*href=["\'](?:/index\.php)?/vod/detail/id/(\d+)\.html["\']', re.I)
    EP_RE = re.compile(r'href="/index\.php/vod/play/id/\d+/sid/(\d+)/nid/(\d+)\.html"[^>]*>([\s\S]*?)</a>', re.I)

    def init(self, extend=""):
        self.host = self.DEFAULT_HOST
        if isinstance(extend, dict):
            host = str(extend.get("host") or "").strip()
            if host.startswith("http"):
                self.host = host.rstrip("/")
        elif isinstance(extend, str) and extend.strip().startswith("http"):
            self.host = extend.strip().rstrip("/")
        return None

    def _unwrap(self, text):
        if not text:
            return ""
        t = str(text).strip()
        if t.startswith('"') and t.endswith('"'):
            try:
                dec = json.loads(t)
                if isinstance(dec, str) and dec:
                    return dec
            except Exception:
                t = t[1:-1]
        return t.replace('\\"', '"').replace("\\/", "/").replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", " ")

    def _headers(self, referer=""):
        return {
            "User-Agent": self.UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": referer or (self.host + "/index.php"),
        }

    def _fetch(self, url, referer=""):
        for attempt in range(2):
            try:
                resp = self.net.req(url, {"headers": self._headers(referer), "timeout": TIMEOUT_MS, "buffer": 3})
            except Exception:
                continue
            if resp.get("error"):
                continue
            if not 200 <= resp.get("code", 0) < 300:
                continue
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                raw = raw.encode("utf-8", "ignore")
            resp_headers = resp.get("headers") or {}
            enc = ""
            if isinstance(resp_headers, dict):
                enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
            decode_failed = False
            if raw.startswith(b"\x1f\x8b") or enc == "gzip":
                try:
                    raw = gzip.decompress(raw)
                except Exception:
                    decode_failed = True
            elif enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        decode_failed = True
            if decode_failed:
                continue
            if raw:
                return self._unwrap(raw.decode("utf-8", "replace"))
        return ""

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
        if t.startswith("http"):
            return t
        if t.startswith("/"):
            return self.host + t
        return self.host + "/" + t

    def _parse_list(self, html_text):
        items = []
        if not html_text:
            return items
        seen = set()
        for block in self.LI_RE.findall(html_text):
            m = self.CARD_A_RE.search(block) or self.CARD_B_RE.search(block)
            if not m:
                continue
            if m.group(1).isdigit():
                vid, raw_name = m.group(1), m.group(2)
            else:
                raw_name, vid = m.group(1), m.group(2)
            name = self._strip(raw_name)
            if not vid or vid in seen or not name:
                continue
            seen.add(vid)
            pic = ""
            mp = re.search(r'data-original=["\']([^"\']+)["\']', block, re.I) or re.search(r'<img[^>]+src=["\']([^"\']+)["\']', block, re.I)
            if mp:
                pic = mp.group(1)
            remark = ""
            rm = (re.search(r'class=["\']pic-tag[^"\']*["\']>[\s\S]*?<span class=["\']tag["\'][^>]*>([\s\S]*?)</span>', block, re.I) or
                  re.search(r'class=["\']tag["\'][^>]*>([\s\S]*?)</span>', block, re.I))
            if rm:
                remark = self._strip(rm.group(1))
            items.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": self._fix_url(pic),
                "vod_remarks": format_remarks("蝴蝶影视", remark or "HD"),
            })
        return items

    def _extract_player_config(self, html_text):
        if not html_text:
            return None
        i = html_text.find("player_data")
        if i < 0:
            return None
        j = html_text.find("{", i)
        if j < 0:
            return None
        depth = 0
        end = -1
        for k in range(j, len(html_text)):
            c = html_text[k]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    end = k
                    break
        if end < 0:
            return None
        try:
            return json.loads(html_text[j:end + 1])
        except Exception:
            return None

    def _resolve_jx(self, token, endpoint):
        if not token or not endpoint:
            return ""
        target = (endpoint if endpoint.startswith("http") else self.JX_HOST + endpoint) + urllib.parse.quote(token, safe="")
        text = self._fetch(target, self.host + "/")
        if not text or "Warning" in text or "Undefined" in text:
            return ""
        cands = []
        m = re.search(r"var\s+playUrl\s*=\s*['\"]([^'\"]+)['\"]", text, re.I)
        if m:
            cands.append(m.group(1))
        for mm in re.finditer(r"['\"]([^'\"]+\.m3u8[^'\"]*)['\"]", text, re.I):
            cands.append(mm.group(1))
        for c in cands:
            cm = re.search(r"(https?://(?:(?!localhost|127\.0\.0\.1)[^\s\"'$<>])+\.m3u8[^\s\"'$<>]*)", c, re.I)
            if cm:
                return cm.group(1).replace("\\u002F", "/").replace("\\/", "/")
        return ""

    def _class_filters(self, tid):
        rows = []
        subs = self.SUBS.get(tid) or []
        if subs:
            rows.append({"key": "sub", "name": "子分类", "init": "", "value": [{"n": "全部", "v": ""}] + [{"n": n, "v": v} for v, n in subs]})
        cfg = self.DIMS.get(tid) or self.DIMS["1"]
        for key, label in (("class", "类型"), ("area", "地区"), ("lang", "语言")):
            rows.append({"key": key, "name": label, "init": "", "value": [{"n": "全部", "v": ""}] + [{"n": x, "v": _enc(x)} for x in cfg[key]]})
        years = [{"n": "全部", "v": ""}] + [{"n": str(y), "v": str(y)} for y in range(2026, 1999, -1)]
        rows.append({"key": "year", "name": "年份", "init": "", "value": years})
        rows.append({"key": "by", "name": "排序", "init": "", "value": [{"n": n, "v": v} for v, n in self.SORTS]})
        return rows

    def homeContent(self, filter=False):
        classes = [{"type_id": cid, "type_name": name} for cid, name in self.CLASSES]
        result = {"class": classes}
        if filter:
            result["filters"] = {cid: self._class_filters(cid) for cid, _ in self.CLASSES}
        return result

    def homeVideoContent(self):
        html_text = self._fetch(self.host + "/index.php/vod/type/id/1.html", self.host + "/index.php")
        return {"list": self._parse_list(html_text)[:18]}

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        base = str(tid or "1").strip("/")
        sub = str(ext.get("sub") or "").strip()
        if re.fullmatch(r"\d+", sub):
            base = sub
        cls = str(ext.get("class") or "").strip()
        area = str(ext.get("area") or "").strip()
        year = str(ext.get("year") or "").strip()
        lang = str(ext.get("lang") or "").strip()
        by = str(ext.get("by") or "").strip()
        if cls or area or year or lang or by:
            parts = []
            if cls:
                parts.append("class/" + cls)
            if area:
                parts.append("area/" + area)
            parts.append("id/" + base)
            if year:
                parts.append("year/" + year)
            if lang:
                parts.append("lang/" + lang)
            if by:
                parts.append("by/" + by)
            seg = "/index.php/vod/show/" + "/".join(parts)
        else:
            seg = "/index.php/vod/type/id/" + base
        url = self.host + seg + (("/page/" + str(page)) if page > 1 else "") + ".html"
        html_text = self._fetch(url, self.host + "/index.php")
        items = self._parse_list(html_text)
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page + 1, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        keyword = str(key or "").strip()
        if not keyword or page > 1:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        url = self.host + "/index.php/vod/search/wd/" + urllib.parse.quote(keyword, safe="") + ".html"
        html_text = self._fetch(url, self.host + "/index.php")
        items = self._parse_list(html_text)
        if not items:
            return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}
        return {"list": items, "page": page, "pagecount": page, "limit": PAGE_SIZE, "total": 0}

    def _detail(self, video_id):
        vid = str(video_id or "").strip()
        m = re.search(r"/vod/detail/id/(\d+)", vid)
        if m:
            vid = m.group(1)
        vid = re.sub(r"\D", "", vid)
        if not vid:
            raise ValueError("empty video id")
        url = self.host + "/index.php/vod/detail/id/" + vid + ".html"
        html_text = self._fetch(url, self.host + "/")
        if not html_text:
            raise RuntimeError("详情请求失败")
        name = "影片 " + vid
        mt = re.search(r'<h1 class="title">([\s\S]*?)</h1>', html_text, re.I)
        if mt:
            name = self._strip(mt.group(1))
        pic = ""
        mp = re.search(r'class="myui-vodlist__thumb picture"[^>]*>([\s\S]*?)</a>', html_text, re.I)
        if mp:
            pm = re.search(r'data-original="([^"]+)"', mp.group(1), re.I)
            if pm:
                pic = pm.group(1)
        pic = self._fix_url(pic)
        year = ""
        area = ""
        vclass = ""
        for row in re.findall(r'<p class="data">([\s\S]*?)</p>', html_text, re.I):
            if "地区：" in row:
                am = re.search(r"地区：</span>(?:\s*<a[^>]*>([^<]+)</a>|\s*([^<\n]*?)(?:<|$))", row, re.I)
                if am:
                    area = self._strip(am.group(1) or am.group(2) or "")
            if "分类：" in row:
                cm = re.search(r"分类：</span>\s*<a[^>]*>([^<]+)</a>", row, re.I) or re.search(r"分类：</span>\s*([^<\n]*?)(?:<|$)", row, re.I)
                if cm:
                    vclass = self._strip(cm.group(1) or "")
            if "年份：" in row:
                ym = re.search(r"年份：</span>\s*(?:<a[^>]*>)?\s*(\d{4})", row, re.I)
                if ym:
                    year = ym.group(1)
        remark = ""
        mr = re.search(r'<span class="text-muted">更新：</span>([\s\S]*?)</p>', html_text, re.I)
        if mr:
            remark = self._strip(mr.group(1))
        desc = ""
        md = (re.search(r'<span class="data"[^>]*>\s*<p>([\s\S]*?)</p>', html_text, re.I) or
              re.search(r'<span class="sketch[^"]*">([\s\S]*?)</span>', html_text, re.I) or
              re.search(r'<span class="text-muted">简介：</span>([\s\S]*?)(?:<a|$)', html_text, re.I))
        if md:
            desc = self._strip(md.group(1))
        froms = []
        play_urls = []
        counter = 1
        for seg in html_text.split("myui-panel__head"):
            hm = re.search(r'<h3 class="title">([\s\S]*?)</h3>', seg, re.I)
            lm = re.search(r'<ul class="myui-content__list[^"]*"[^>]*>([\s\S]*?)</ul>', seg, re.I)
            if not hm or not lm:
                continue
            source_title = self._strip(hm.group(1)) or ("专线" + str(counter))
            eps = []
            for em in self.EP_RE.finditer(lm.group(1)):
                sid, nid, ep_text = em.group(1), em.group(2), em.group(3)
                ep_name = self._strip(ep_text).replace("$", "").replace("#", "").strip() or ("第" + nid + "集")
                val = json.dumps({"playId": vid + "-" + sid + "-" + nid}, ensure_ascii=False)
                eps.append(ep_name + "$" + val)
            if not eps:
                continue
            froms.append("🦋 蝴蝶·" + source_title)
            play_urls.append("#".join(eps))
            counter += 1
        if not froms:
            raise ValueError("该视频暂无可播放线路")
        related = []
        for seg in html_text.split("myui-panel__head"):
            hm2 = re.search(r'<h3 class="title">([\s\S]*?)</h3>', seg, re.I)
            if not hm2:
                continue
            panel_name = self._strip(hm2.group(1))
            if "猜你喜欢" not in panel_name and "相关推荐" not in panel_name and "相关视频" not in panel_name:
                continue
            for card in self._parse_list(seg):
                if card["vod_id"] != vid and card["vod_id"] not in [r["vod_id"] for r in related]:
                    related.append(card)
        related_names = [r["vod_name"] for r in related]
        if related:
            rel_eps = []
            for rit in related:
                clean = rit["vod_name"].replace("$", "").replace("#", "").strip()
                if clean:
                    rel_eps.append(clean + "$" + json.dumps({"related": rit["vod_id"]}, ensure_ascii=False))
            if rel_eps:
                froms.append("相关推荐")
                play_urls.append("#".join(rel_eps))
        vod = {
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_remarks": format_remarks("蝴蝶影视", remark or "HD"),
            "vod_actor": "🦋 TG群: @tvshare23",
            "vod_director": "🦋 蝴蝶影视",
            "vod_content": self._build_content(desc, name, vclass, "TVB云播", vid, related_names),
        }
        genres = [g for g in (vclass, area) if g]
        if genres:
            vod["vod_class"] = ",".join(genres)
        if year:
            vod["vod_year"] = year
        vod["vod_play_from"] = "$$$".join(froms)
        vod["vod_play_url"] = "$$$".join(play_urls)
        return {"list": [vod]}

    def detailContent(self, ids):
        return self._detail_result(ids)

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_id = ""
        related_id = ""
        try:
            data = json.loads(id)
            if isinstance(data, dict):
                play_id = str(data.get("playId") or "").strip()
                related_id = str(data.get("related") or "").strip()
        except Exception:
            pass
        if related_id:
            rel_html = self._fetch(self.host + "/index.php/vod/detail/id/" + related_id + ".html", self.host + "/")
            em = self.EP_RE.search(rel_html or "")
            if em:
                play_id = related_id + "-" + em.group(1) + "-" + em.group(2)
            else:
                return {
                    "parse": 1,
                    "playUrl": "",
                    "url": self.host + "/index.php/vod/detail/id/" + related_id + ".html",
                    "header": self._headers(self.host + "/")
                }
        if not play_id:
            play_id = str(id or "").strip()
        parts = play_id.split("-")
        en = parts[0] if len(parts) > 0 else ""
        sid = parts[1] if len(parts) > 1 else ""
        nid = parts[2] if len(parts) > 2 else ""
        play_page = self.host + "/index.php/vod/play/id/" + en + "/sid/" + sid + "/nid/" + nid + ".html"
        headers = {"User-Agent": self.UA, "Referer": self.host + "/"}
        html_text = self._fetch(play_page, self.host + "/")
        cfg = self._extract_player_config(html_text)
        if not cfg:
            return {"parse": 1, "playUrl": "", "url": play_page, "header": self._headers(self.host + "/")}
        enc = str(cfg.get("encrypt") or 0)
        raw = str(cfg.get("url") or "")
        if enc == "1":
            raw = urllib.parse.unquote(raw)
        elif enc == "2":
            try:
                raw = urllib.parse.unquote(base64.b64decode(raw).decode("utf-8", "replace"))
            except Exception:
                pass
        raw = raw.replace("\\/", "/").strip()
        if raw.startswith("http") and (".m3u8" in raw or ".mp4" in raw):
            return {"parse": 0, "playUrl": "", "url": raw, "header": headers}
        endpoints = []
        from_src = str(cfg.get("from") or "").strip()
        if from_src and from_src in self.JX_PARSE:
            endpoints.append(self.JX_PARSE[from_src])
        for ep in self.JX_FALLBACK:
            if ep not in endpoints:
                endpoints.append(ep)
        for ep in endpoints:
            m3 = self._resolve_jx(raw, ep)
            if m3:
                return {"parse": 0, "playUrl": "", "url": m3, "header": headers}
        return {"parse": 1, "playUrl": "", "url": play_page, "header": self._headers(self.host + "/")}


    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.host,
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
