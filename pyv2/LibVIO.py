# LibVIO FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import gzip
import zlib
import time
import base64
import hashlib
import urllib.parse
from urllib.parse import quote, urlsplit

from base.spider import Spider as BaseSpider

TIMEOUT_MS = 8000
PAGE_SIZE = 12


_AES_SBOX = (
    0x63,0x7c,0x77,0x7b,0xf2,0x6b,0x6f,0xc5,0x30,0x01,0x67,0x2b,0xfe,0xd7,0xab,0x76,
    0xca,0x82,0xc9,0x7d,0xfa,0x59,0x47,0xf0,0xad,0xd4,0xa2,0xaf,0x9c,0xa4,0x72,0xc0,
    0xb7,0xfd,0x93,0x26,0x36,0x3f,0xf7,0xcc,0x34,0xa5,0xe5,0xf1,0x71,0xd8,0x31,0x15,
    0x04,0xc7,0x23,0xc3,0x18,0x96,0x05,0x9a,0x07,0x12,0x80,0xe2,0xeb,0x27,0xb2,0x75,
    0x09,0x83,0x2c,0x1a,0x1b,0x6e,0x5a,0xa0,0x52,0x3b,0xd6,0xb3,0x29,0xe3,0x2f,0x84,
    0x53,0xd1,0x00,0xed,0x20,0xfc,0xb1,0x5b,0x6a,0xcb,0xbe,0x39,0x4a,0x4c,0x58,0xcf,
    0xd0,0xef,0xaa,0xfb,0x43,0x4d,0x33,0x85,0x45,0xf9,0x02,0x7f,0x50,0x3c,0x9f,0xa8,
    0x51,0xa3,0x40,0x8f,0x92,0x9d,0x38,0xf5,0xbc,0xb6,0xda,0x21,0x10,0xff,0xf3,0xd2,
    0xcd,0x0c,0x13,0xec,0x5f,0x97,0x44,0x17,0xc4,0xa7,0x7e,0x3d,0x64,0x5d,0x19,0x73,
    0x60,0x81,0x4f,0xdc,0x22,0x2a,0x90,0x88,0x46,0xee,0xb8,0x14,0xde,0x5e,0x0b,0xdb,
    0xe0,0x32,0x3a,0x0a,0x49,0x06,0x24,0x5c,0xc2,0xd3,0xac,0x62,0x91,0x95,0xe4,0x79,
    0xe7,0xc8,0x37,0x6d,0x8d,0xd5,0x4e,0xa9,0x6c,0x56,0xf4,0xea,0x65,0x7a,0xae,0x08,
    0xba,0x78,0x25,0x2e,0x1c,0xa6,0xb4,0xc6,0xe8,0xdd,0x74,0x1f,0x4b,0xbd,0x8b,0x8a,
    0x70,0x3e,0xb5,0x66,0x48,0x03,0xf6,0x0e,0x61,0x35,0x57,0xb9,0x86,0xc1,0x1d,0x9e,
    0xe1,0xf8,0x98,0x11,0x69,0xd9,0x8e,0x94,0x9b,0x1e,0x87,0xe9,0xce,0x55,0x28,0xdf,
    0x8c,0xa1,0x89,0x0d,0xbf,0xe6,0x42,0x68,0x41,0x99,0x2d,0x0f,0xb0,0x54,0xbb,0x16
)
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i
_AES_INV_SBOX = tuple(_AES_INV_SBOX)
_AES_RCON = (0x01,0x02,0x04,0x08,0x10,0x20,0x40,0x80,0x1b,0x36)

def _aes_xtime(a):
    return (((a << 1) ^ 0x1b) & 0xff) if (a & 0x80) else ((a << 1) & 0xff)

def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p

_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))

def _aes_expand_key(key):
    ek = list(key)
    for i in range(10):
        t = ek[-4:]
        t = t[1:] + t[:1]
        t = [_AES_SBOX[b] for b in t]
        t[0] ^= _AES_RCON[i]
        for _j in range(4):
            t = [t[k] ^ ek[-16+k] for k in range(4)]
            ek += t
    return [ek[i:i+16] for i in range(0, 176, 16)]

def _aes_decrypt_block(blk, rk):
    s = [a ^ b for a, b in zip(blk, rk[10])]
    for r in range(9, 0, -1):
        s = [s[0],s[13],s[10],s[7],s[4],s[1],s[14],s[11],s[8],s[5],s[2],s[15],s[12],s[9],s[6],s[3]]
        s = [_AES_INV_SBOX[b] for b in s]
        s = [a ^ b for a, b in zip(s, rk[r])]
        o = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[c*4], s[c*4+1], s[c*4+2], s[c*4+3]
            o[c*4]   = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
            o[c*4+1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
            o[c*4+2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
            o[c*4+3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
        s = o
    s = [s[0],s[13],s[10],s[7],s[4],s[1],s[14],s[11],s[8],s[5],s[2],s[15],s[12],s[9],s[6],s[3]]
    s = [_AES_INV_SBOX[b] for b in s]
    return bytes(a ^ b for a, b in zip(s, rk[0]))

class FastAesCbc(object):
    def __init__(self, key, iv):
        self.rk = _aes_expand_key(key)
        self.iv = bytes(iv)

    def decrypt(self, data):
        out = bytearray()
        prev = self.iv
        for i in range(0, len(data) - 15, 16):
            blk = _aes_decrypt_block(data[i:i+16], self.rk)
            out += bytes(a ^ b for a, b in zip(blk, prev))
            prev = data[i:i+16]
        if not out:
            return b""
        pad = out[-1]
        if 1 <= pad <= 16 and bytes(out[-pad:]) == bytes([pad]) * pad:
            del out[-pad:]
        return bytes(out)


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    HOSTS = [
        "https://www.libvio.cam",
        "https://www.libvio.lat",
        "https://www.libvio.bid",
        "https://www.libvio.dev"
    ]
    SMART_API = "https://hd.ticktockwow.com/smartplay-cache/api/webvideo_ty.php"
    KEY_SEED = "RY7e48naFXPsLJC"
    PLACEHOLDER = "https://img.alicdn.com/tfs/TB1Z0mJmYP7gK4jSZFyXXb7apXa-200-300.png"
    NETDISK_KEYWORDS = ["网盘", "下载", "夸克", "百度", "UC", "迅雷"]
    FILTER_SRC = {
        "1": {
            "type": "动作=6 喜剧=7 爱情=8 科幻=9 恐怖=10 剧情=11 战争=12",
            "class": "爱情 奇幻 喜剧 动作 科幻 武侠 冒险 惊悚 恐怖 犯罪 动画 剧情 悬疑 战争 家庭 运动 灾难 传记 历史 短片 西部 纪录片 歌舞 古装 音乐 剧情片 儿童 真人秀",
            "area": "大陆 香港 台湾 日本 美国 英国 韩国 西班牙 泰国 法国 丹麦 智利 土耳其 德国 瑞典 印度 新西兰 爱尔兰 比利时 希腊 澳大利亚 芬兰 巴西 俄罗斯 加拿大 意大利 其它",
            "year": "2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011",
            "lang": "国语 粤语 日语 英语 韩语 夏威夷语 法语 德语 丹麦语 西班牙语 耳其语 印地语 芬兰语 四川乐山话 俄语 意大利语 汉语普通话 闽南语 其它",
            "order": "时间=time 人气=hits 评分=score"
        },
        "2": {
            "type": "国产剧=13 港台剧=14 日韩剧=15 海外剧=16",
            "class": "喜剧 科幻 悬疑 欧美 剧情 奇幻 古装 动作 犯罪 冒险 惊悚 恐怖 历史 爱情 音乐 家庭 国产 运动 动画 西部 战争 传记 灾难 纪录片 短片 海外 真人秀",
            "area": "美国 韩国 英国 日本 大陆 台湾 德国 哥伦比亚 意大利 西班牙 丹麦 挪威 法国 香港 泰国 其它",
            "year": "2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011",
            "lang": "英语 韩语 日语 国语 德语 西班牙语 意大利语 那不勒 挪威语 其它",
            "order": "时间=time 人气=hits 评分=score"
        },
        "3": {
            "class": "科幻 纪录片 欧美 犯罪 记录 喜剧 真人秀 音乐 歌舞 动画 历史 传记 悬疑 运动 短片 剧情 家庭 冒险 灾难",
            "area": "大陆 英国 日本 韩国 美国 其它",
            "year": "2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011 2010",
            "lang": "国语 英语 粤语 闽南语 韩语 日语 其它",
            "order": "时间=time 人气=hits 评分=score"
        },
        "4": {
            "type": "国产动漫=24 日韩动漫=25 港台动漫=26 欧美动漫=27",
            "class": "动画 日韩动漫 喜剧 剧情 科幻 家庭 奇幻 冒险 欧美动漫 动作 悬疑 犯罪 爱情 惊悚 灾难 音乐 恐怖 战争 运动 歌舞 古装 历史 短片 国产动漫 战斗",
            "area": "大陆 日本 美国 韩国 西班牙 其它",
            "year": "2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011",
            "lang": "日语 英语 国语 韩语 其它",
            "order": "时间=time 人气=hits 评分=score"
        },
        "5": {
            "type": "大陆综艺=17 港台综艺=18 日韩综艺=20 欧美综艺=21",
            "year": "2026 2025 2024 2023 2022 2021 2020 2019 2018 2017 2016 2015 2014 2013 2012 2011",
            "order": "时间=time 人气=hits 评分=score"
        }
    }
    FILTER_META = [
        ("type", "类型"),
        ("class", "剧情"),
        ("area", "地区"),
        ("year", "年份"),
        ("lang", "语言"),
        ("order", "排序")
    ]

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "LibVIO"
        self.siteUrl = self.HOSTS[0]
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.lineName = "🦋 蝴蝶专线"
        self.posterRatio = 0.67
        self._ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
        self.options = {}
        self.classes = [
            {"type_id": "1", "type_name": "电影"},
            {"type_id": "2", "type_name": "电视剧"},
            {"type_id": "3", "type_name": "纪录片"},
            {"type_id": "4", "type_name": "动漫"},
            {"type_id": "5", "type_name": "综艺"},
            {"type_id": "latest", "type_name": "最近更新"}
        ]

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            text = str(extend).strip()
            if text.startswith("http"):
                self.options = {"host": text}
            else:
                try:
                    parsed = json.loads(text)
                    self.options = parsed if isinstance(parsed, dict) else {}
                except Exception:
                    self.options = {}
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
        return None

    def isVideoFormat(self, url):
        path = urlsplit(str(url or "")).path.lower()
        return path.endswith((".m3u8", ".mpd", ".mp4", ".mkv", ".flv", ".mp3", ".m4a", ".aac"))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _fetch_once(self, target_url, referer=""):
        headers = {
            "User-Agent": self._ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }
        if referer:
            headers["Referer"] = referer
        try:
            resp = self.net.req(target_url, {"headers": headers, "timeout": TIMEOUT_MS, "buffer": 3, "cookie": True})
        except Exception:
            return ""
        if resp.get("error"):
            return ""
        if not 200 <= resp.get("code", 0) < 300:
            return ""
        raw = resp.get("content") or b""
        if isinstance(raw, str):
            raw = raw.encode("utf-8", "ignore")
        resp_headers = resp.get("headers") or {}
        enc = ""
        if isinstance(resp_headers, dict):
            enc = resp_headers.get("Content-Encoding") or resp_headers.get("content-encoding") or ""
            if isinstance(enc, list):
                enc = enc[0] if enc else ""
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
        try:
            return raw.decode("utf-8")
        except Exception:
            return raw.decode("utf-8", errors="ignore")

    def _fetch(self, target_url, referer=""):
        if not target_url:
            return ""
        text = self._fetch_once(target_url, referer)
        if text:
            return text
        if target_url.startswith("https://"):
            return self._fetch_once("http://" + target_url[8:], referer)
        return ""

    def _host_order(self):
        hosts = [self.siteUrl]
        for host in self.HOSTS:
            if host != self.siteUrl:
                hosts.append(host)
        return hosts

    def _fetch_from_hosts(self, path, referer=""):
        for host in self._host_order():
            html = self._fetch(host + path, referer if referer else (host + "/"))
            if html and len(html) > 200:
                return html, host
        return "", self.siteUrl

    def _strip_tags(self, value):
        text = re.sub(r"<[^>]+>", "", str(value or ""))
        text = text.replace("&nbsp;", " ").replace("&amp;", "&").replace("&quot;", '"')
        text = text.replace("&#39;", "'").replace("&lt;", "<").replace("&gt;", ">")
        text = text.replace("　", " ")
        return re.sub(r"\s+", " ", text).strip()

    def _banned(self, text):
        if "导演" in text:
            return True
        if "已为您解析汇聚" in text:
            return True
        if re.search(r"共\s*\d+\s*(集|首|部|个|条|话|片段)", text):
            return True
        return False

    def _clean_desc(self, value):
        raw = re.sub(r"<br\s*/?>", "\n", str(value or ""), flags=re.I)
        kept = []
        for line in re.split(r"[\r\n]+", raw):
            text = self._strip_tags(line)
            if text and not self._banned(text):
                kept.append(text)
        text = re.sub(r"\s+", " ", " ".join(kept)).strip()
        if text in ("暂无剧情简介", "暂无简介，敬请期待", "暂无简介"):
            return ""
        if self._banned(text):
            return ""
        return text

    def _summary_field(self, value):
        text = self._strip_tags(value)
        text = text.replace("导演", "导·演")
        return re.sub(r"\s+", " ", text).strip()

    def _structured_body(self, parts):
        clean_parts = []
        for part in parts:
            text = self._summary_field(part)
            if text:
                clean_parts.append(text)
        while clean_parts:
            body = " · ".join(clean_parts)
            if not self._banned(body):
                return body
            clean_parts = clean_parts[:-1]
        return ""

    def _format_poster(self, raw_pic, host):
        if not raw_pic:
            return self.PLACEHOLDER
        clean = str(raw_pic).strip().replace("&amp;", "&")
        if clean.startswith("//"):
            return "https:" + clean
        if clean.startswith("/"):
            return host + clean
        if not clean.startswith("http"):
            return host + "/" + clean
        return clean

    def _parse_cards(self, html, host):
        out = []
        if not html:
            return out
        seen = {}
        blocks = re.findall(r'<li[^>]*>([\s\S]*?)</li>', html, re.I)
        if not blocks:
            blocks = [html]
        for blk in blocks:
            hm = re.search(r'href="/detail/(\d+)\.html"', blk, re.I)
            if not hm:
                hm = re.search(r"href='/detail/(\d+)\.html'", blk, re.I)
            if not hm:
                continue
            vid = hm.group(1)
            if vid in seen:
                continue
            nm = re.search(r'title="([^"]*)"', blk, re.I)
            if not nm:
                nm = re.search(r"title='([^']*)'", blk, re.I)
            if not nm:
                nm = re.search(r'<h4[^>]*>\s*<a[^>]*>([^<]*)</a>', blk, re.I)
            name = self._strip_tags(nm.group(1)) if nm else ""
            if not name:
                continue
            pm = re.search(r'data-original="([^"]+)"', blk, re.I)
            if not pm:
                pm = re.search(r"data-original='([^']+)'", blk, re.I)
            if not pm:
                pm = re.search(r'src="([^"]+)"', blk, re.I)
            pic = self._format_poster(pm.group(1), host) if pm else self.PLACEHOLDER
            rm = re.search(r'<span[^>]*class="[^"]*pic-text[^"]*"[^>]*>\s*([^<]*?)\s*</span>', blk, re.I)
            remark = self._strip_tags(rm.group(1)) if rm else ""
            seen[vid] = True
            out.append({
                "vod_id": vid,
                "vod_name": name,
                "vod_pic": pic,
                "vod_remarks": format_remarks(self.brandName, remark),
                "style": {"type": "rect", "ratio": self.posterRatio}
            })
        return out

    def _filter_rows(self, tid):
        src = self.FILTER_SRC.get(tid)
        if not src:
            return []
        rows = []
        for key, name in self.FILTER_META:
            raw = src.get(key)
            if not raw:
                continue
            values = [{"n": "全部", "v": ""}]
            for item in raw.split(" "):
                item = item.strip()
                if not item:
                    continue
                if "=" in item:
                    pair = item.split("=", 1)
                    values.append({"n": pair[0], "v": pair[1] if len(pair) > 1 else ""})
                else:
                    values.append({"n": item, "v": item})
            rows.append({"key": key, "name": name, "init": "", "value": values})
        return rows

    def _page_num(self, pg):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        return page

    def _empty(self, page):
        return {"list": [], "page": page, "pagecount": 1, "limit": PAGE_SIZE, "total": 0}

    def homeContent(self, filter):
        result = {"class": [dict(item) for item in self.classes]}
        if filter:
            filters = {}
            for item in self.classes:
                rows = self._filter_rows(item["type_id"])
                if rows:
                    filters[item["type_id"]] = rows
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        html, host = self._fetch_from_hosts("/")
        if not html:
            return {"list": []}
        return {"list": self._parse_cards(html, host)}

    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid or "")
        page = self._page_num(pg)
        extend = extend if isinstance(extend, dict) else {}
        valid = {}
        for row in self._filter_rows(tid):
            valid[row["key"]] = set(v["v"] for v in row["value"])
        picked = {}
        for key in ("type", "class", "area", "year", "lang", "order"):
            value = str(extend.get(key) or "").strip()
            if value and key in valid and value not in valid[key]:
                value = ""
            picked[key] = value
        sub_type = picked["type"]
        if sub_type and sub_type.isdigit():
            real_tid = sub_type
        elif tid.isdigit():
            real_tid = tid
        else:
            real_tid = "1"
        pg_seg = "" if page <= 1 else str(page)
        segs = [real_tid, picked["area"], picked["order"], picked["class"], picked["lang"], "", "", "", pg_seg, "", "", picked["year"]]
        raw_path = "/show/" + "-".join(segs) + ".html"
        path = quote(raw_path, safe="/-_.!~*'();,/?:@&=+$#")
        html, host = self._fetch_from_hosts(path)
        if not html:
            return self._empty(page)
        cards = self._parse_cards(html, host)
        if not cards:
            return self._empty(page)
        pagecount = page
        for href in re.findall(r'href="(/show/[^"]+?\.html)"', html):
            parts = href[len("/show/"):-len(".html")].split("-")
            if len(parts) == 12 and parts[8].isdigit():
                if int(parts[8]) > pagecount:
                    pagecount = int(parts[8])
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        path = "/search/" + "-" * 13 + ".html?mid=1&wd=" + quote(keyword, safe="!~*'()") + "&page=" + str(page)
        html, host = self._fetch_from_hosts(path)
        if not html:
            return self._empty(page)
        cards = self._parse_cards(html, host)
        if not cards:
            return self._empty(page)
        pagecount = page
        for num in re.findall(r'[?&]page=(\d+)', html):
            if int(num) > pagecount:
                pagecount = int(num)
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": 0}

    def _brand_block(self, host):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % host,
            rule
        ]

    def _parse_sections(self, html):
        sections = []
        for blk in re.findall(r'<div class="stui-vodlist__head">([\s\S]*?)</ul>', html or "", re.I):
            hm = re.search(r'<h3[^>]*>([\s\S]*?)</h3>', blk, re.I)
            name = self._strip_tags(hm.group(1)) if hm else ""
            episodes = []
            for em in re.finditer(r'href="(/play/[^"]+)"[^>]*>\s*([^<]*?)\s*<', blk, re.I):
                play_path = em.group(1).strip()
                raw_title = self._strip_tags(em.group(2)) or "正片"
                num = re.match(r'^第0*(\d{1,4})[集话期]', raw_title)
                if num:
                    raw_title = num.group(1)
                episodes.append((play_path, raw_title))
            sections.append({"name": name, "episodes": episodes})
        return sections

    def _is_netdisk(self, line_name):
        for kw in self.NETDISK_KEYWORDS:
            if kw in line_name:
                return True
        return False

    def _build_sources(self, sections):
        picked = []
        for sec in sections:
            if "猜你喜欢" in sec["name"]:
                continue
            if not sec["episodes"]:
                continue
            picked.append({"raw_name": sec["name"], "episodes": sec["episodes"], "netdisk": self._is_netdisk(sec["name"])})
        picked.sort(key=lambda item: 1 if item["netdisk"] else 0)
        sources = []
        for index, item in enumerate(picked):
            if len(picked) == 1:
                name = self.lineName
            else:
                raw_name = item["raw_name"] if item["raw_name"] else "线路%s" % (index + 1)
                name = "%s·%s" % (self.lineName, raw_name)
            sources.append({"name": name, "episodes": item["episodes"], "netdisk": item["netdisk"]})
        return sources

    def _parse_related(self, html, self_vid):
        related = []
        seen = {}
        for blk in re.findall(r'<div class="stui-vodlist__head">([\s\S]*?)</ul>', html or "", re.I):
            hm = re.search(r'<h3[^>]*>([\s\S]*?)</h3>', blk, re.I)
            name = self._strip_tags(hm.group(1)) if hm else ""
            if "猜你喜欢" not in name:
                continue
            for rm in re.finditer(r'href="/detail/(\d+)\.html"[^>]*title="([^"]*)"', blk, re.I):
                rvid = rm.group(1)
                rtitle = self._strip_tags(rm.group(2))
                if not rvid or rvid == self_vid or rvid in seen:
                    continue
                seen[rvid] = True
                related.append((rvid, rtitle if rtitle else rvid))
        return related

    def _detail(self, video_id):
        vid = str(video_id or "")
        if not vid:
            raise ValueError("empty video id")
        html, host = self._fetch_from_hosts("/detail/" + vid + ".html")
        if not html:
            raise RuntimeError("详情请求失败")
        nm = re.search(r'<h1[^>]*class="title"[^>]*>([^<]*)</h1>', html, re.I)
        if not nm:
            raise ValueError("未找到该视频")
        title = self._strip_tags(nm.group(1))
        if not title:
            raise ValueError("未找到该视频")
        pm = re.search(r'<a[^>]*class="[^"]*stui-content__thumb[^"]*"[^>]*data-original="([^"]+)"', html, re.I)
        if not pm:
            pm = re.search(r'data-original="([^"]+)"', html, re.I)
        poster = self._format_poster(pm.group(1), host) if pm else self.PLACEHOLDER
        tm = re.search(r'类型：([^/<]*)', html, re.I)
        vod_type = self._strip_tags(tm.group(1)).replace(",", " / ") if tm else ""
        am = re.search(r'地区：([^/<]*)', html, re.I)
        vod_area = self._strip_tags(am.group(1)) if am else ""
        ym = re.search(r'年份：\s*(\d{4})', html, re.I)
        vod_year = ym.group(1) if ym else ""
        dm = re.search(r'<span[^>]*class="detail-content"[^>]*>([\s\S]*?)</span>', html, re.I)
        if not dm:
            dm = re.search(r'<span[^>]*class="detail-sketch"[^>]*>([\s\S]*?)</span>', html, re.I)
        desc = self._clean_desc(dm.group(1)) if dm else ""
        sections = self._parse_sections(html)
        sources = self._build_sources(sections)
        related = self._parse_related(html, vid)
        play_from = []
        play_url = []
        for src in sources:
            eps = []
            for play_path, ep_name in src["episodes"]:
                clean_name = ep_name.replace("$", "").replace("#", "")
                eps.append("%s$%s" % (clean_name, play_path))
            play_from.append(src["name"])
            play_url.append("#".join(eps))
        if related:
            rel_eps = []
            for rvid, rtitle in related:
                clean_title = rtitle.replace("$", "").replace("#", "").strip()
                rel_eps.append("%s$rel:%s" % (clean_title, rvid))
            play_from.append("相关推荐")
            play_url.append("#".join(rel_eps))
        if not play_from:
            raise ValueError("该视频暂无可播放线路")
        content_lines = self._brand_block(host)
        if desc:
            content_lines.append(desc)
        else:
            parts = ["标题：%s" % title]
            if vod_type:
                parts.append("分类：%s" % vod_type)
            parts.append("片源：%s" % play_from[0])
            parts.append("编号：%s" % vid)
            if related:
                names = [rtitle for _, rtitle in related[:6]]
                parts.append("相关推荐：%s" % "、".join(names))
            body = self._structured_body(parts)
            if body:
                content_lines.append(body)
        vod = {
            "vod_id": vid,
            "vod_name": title,
            "vod_pic": poster,
            "vod_bg": poster,
            "vod_background": poster,
            "vod_banner": poster,
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, vod_type),
            "vod_content": "\n".join(content_lines),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url)
        }
        if vod_type:
            vod["type_name"] = vod_type
            vod["vod_tag"] = vod_type
        if vod_area:
            vod["vod_area"] = vod_area
        if vod_year:
            vod["vod_year"] = vod_year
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

    def _post_json(self, target_url, payload, host):
        headers = {
            "User-Agent": self._ua,
            "Content-Type": "application/json",
            "Origin": host,
            "Referer": host + "/"
        }
        options = {
            "method": "POST",
            "postType": "json",
            "data": payload,
            "headers": headers,
            "timeout": TIMEOUT_MS,
            "buffer": 3,
            "cookie": True
        }
        for attempt in range(2):
            try:
                resp = self.net.req(target_url, options)
            except Exception:
                continue
            if resp.get("error"):
                continue
            if not 200 <= resp.get("code", 0) < 300:
                continue
            raw = resp.get("content") or b""
            if isinstance(raw, str):
                return raw
            try:
                return raw.decode("utf-8")
            except Exception:
                return raw.decode("utf-8", errors="ignore")
        return ""

    def _smart_resolve(self, vkey, code, tsp, host):
        now_sec = int(time.time())
        payload = {
            "vkey": vkey,
            "code": code,
            "t": now_sec,
            "signature": hashlib.md5(str(now_sec).encode("utf-8")).hexdigest()
        }
        resp_text = self._post_json(self.SMART_API, payload, host)
        if not resp_text:
            return ""
        try:
            data = json.loads(resp_text)
        except Exception:
            return ""
        if str(data.get("code")) != "200" or not data.get("url"):
            return ""
        kh = hashlib.md5((tsp + self.KEY_SEED).encode("utf-8")).hexdigest()
        key = kh[16:].encode("utf-8")
        iv = kh[:16].encode("utf-8")
        try:
            cipher = base64.b64decode(str(data["url"]))
            plain = FastAesCbc(key, iv).decrypt(cipher)
            text = plain.decode("utf-8", errors="ignore").strip()
        except Exception:
            return ""
        if text.startswith("http"):
            return text
        return ""

    def _resolve_play(self, play_path):
        html, host = self._fetch_from_hosts(play_path)
        play_url = host + play_path
        headers = {
            "User-Agent": self._ua,
            "Referer": host + "/"
        }
        fallback = {"parse": 1, "playUrl": "", "url": play_url, "header": headers}
        if not html:
            return fallback
        pm = re.search(r'player_aaaa\s*=\s*(\{[\s\S]*?\})\s*</script>', html, re.I)
        if not pm:
            return fallback
        try:
            player = json.loads(pm.group(1))
        except Exception:
            return fallback
        enc = str(player.get("encrypt", "0"))
        raw_url = str(player.get("url", "") or "").strip()
        final = ""
        if enc in ("0", "1") and raw_url.startswith("http"):
            final = raw_url
        elif enc == "2" and raw_url:
            try:
                decoded = base64.b64decode(raw_url + "=" * (-len(raw_url) % 4)).decode("utf-8", errors="ignore").strip()
                if decoded.startswith("http"):
                    final = decoded
            except Exception:
                final = ""
        elif enc == "3" and raw_url:
            art_url = host + "/static/player/artplayer/?url=" + raw_url
            art_html = self._fetch(art_url, play_url)
            qm = re.search(r'qualities\s*=\s*(\[[\s\S]*?\]);', art_html or "", re.I)
            if qm:
                try:
                    for quality in json.loads(qm.group(1)):
                        q_url = str(quality.get("url", "") or "")
                        if q_url.startswith("http"):
                            final = q_url
                            break
                except Exception:
                    final = ""
            if not final:
                pp = re.search(r'playPageUrl\s*=\s*"([^"]*)"', art_html or "", re.I)
                sd = re.search(r'secretKeySeed\s*=\s*"([^"]*)"', art_html or "", re.I)
                tsp = re.search(r'timestamp\s*=\s*"([^"]*)"', art_html or "", re.I)
                if pp and sd and tsp:
                    final = self._smart_resolve(pp.group(1), sd.group(1), tsp.group(1), host)
        if not final:
            return fallback
        low = final.lower()
        if ".m3u8" in low or ".mp4" in low or ".flv" in low or ".mkv" in low:
            return {"parse": 0, "url": final, "header": headers}
        if "pan.quark.cn" in low or "pan.baidu.com" in low or "pan.xunlei.com" in low or "aliyundrive" in low or "drive.uc.cn" in low:
            return {"parse": 1, "playUrl": "", "url": final, "header": headers}
        if final.startswith("http") and ".html" not in low:
            return {"parse": 0, "url": final, "header": headers, "format": "hls"}
        return {"parse": 1, "playUrl": "", "url": final, "header": headers}

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        raw = str(id or "").strip()
        if not raw:
            return {"parse": 0, "url": "", "msg": "播放参数无效"}
        if raw.startswith("rel:"):
            vid = raw[4:]
            html, host = self._fetch_from_hosts("/detail/" + vid + ".html")
            if not html:
                return {"parse": 0, "url": "", "msg": "详情请求失败"}
            sources = self._build_sources(self._parse_sections(html))
            for src in sources:
                if src["episodes"]:
                    return self._resolve_play(src["episodes"][0][0])
            return {"parse": 1, "playUrl": "", "url": host + "/detail/" + vid + ".html", "header": {"User-Agent": self._ua, "Referer": host + "/"}}
        play_path = raw if raw.startswith("/") else ("/" + raw)
        return self._resolve_play(play_path)

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
