# 河豚4K FongMi 爬虫 v1.0.0（Rio，2026-12-03）
import base64
import gzip
import json
import random
import re
import time
import uuid
import zlib

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

TIMEOUT_MS = 8000
BRAND = "蝴蝶影视"
TG_SUFFIX = "🦋 TG群: @tvshare23"
DIRECTOR = "🦋 蝴蝶影视"
PLAY_FROM = "蝴蝶专线"
UA_OKHTTP = "okhttp/3.12.1"

_AES_SBOX = (
    0x63, 0x7c, 0x77, 0x7b, 0xf2, 0x6b, 0x6f, 0xc5, 0x30, 0x01, 0x67, 0x2b, 0xfe, 0xd7, 0xab, 0x76,
    0xca, 0x82, 0xc9, 0x7d, 0xfa, 0x59, 0x47, 0xf0, 0xad, 0xd4, 0xa2, 0xaf, 0x9c, 0xa4, 0x72, 0xc0,
    0xb7, 0xfd, 0x93, 0x26, 0x36, 0x3f, 0xf7, 0xcc, 0x34, 0xa5, 0xe5, 0xf1, 0x71, 0xd8, 0x31, 0x15,
    0x04, 0xc7, 0x23, 0xc3, 0x18, 0x96, 0x05, 0x9a, 0x07, 0x12, 0x80, 0xe2, 0xeb, 0x27, 0xb2, 0x75,
    0x09, 0x83, 0x2c, 0x1a, 0x1b, 0x6e, 0x5a, 0xa0, 0x52, 0x3b, 0xd6, 0xb3, 0x29, 0xe3, 0x2f, 0x84,
    0x53, 0xd1, 0x00, 0xed, 0x20, 0xfc, 0xb1, 0x5b, 0x6a, 0xcb, 0xbe, 0x39, 0x4a, 0x4c, 0x58, 0xcf,
    0xd0, 0xef, 0xaa, 0xfb, 0x43, 0x4d, 0x33, 0x85, 0x45, 0xf9, 0x02, 0x7f, 0x50, 0x3c, 0x9f, 0xa8,
    0x51, 0xa3, 0x40, 0x8f, 0x92, 0x9d, 0x38, 0xf5, 0xbc, 0xb6, 0xda, 0x21, 0x10, 0xff, 0xf3, 0xd2,
    0xcd, 0x0c, 0x13, 0xec, 0x5f, 0x97, 0x44, 0x17, 0xc4, 0xa7, 0x7e, 0x3d, 0x64, 0x5d, 0x19, 0x73,
    0x60, 0x81, 0x4f, 0xdc, 0x22, 0x2a, 0x90, 0x88, 0x46, 0xee, 0xb8, 0x14, 0xde, 0x5e, 0x0b, 0xdb,
    0xe0, 0x32, 0x3a, 0x0a, 0x49, 0x06, 0x24, 0x5c, 0xc2, 0xd3, 0xac, 0x62, 0x91, 0x95, 0xe4, 0x79,
    0xe7, 0xc8, 0x37, 0x6d, 0x8d, 0xd5, 0x4e, 0xa9, 0x6c, 0x56, 0xf4, 0xea, 0x65, 0x7a, 0xae, 0x08,
    0xba, 0x78, 0x25, 0x2e, 0x1c, 0xa6, 0xb4, 0xc6, 0xe8, 0xdd, 0x74, 0x1f, 0x4b, 0xbd, 0x8b, 0x8a,
    0x70, 0x3e, 0xb5, 0x66, 0x48, 0x03, 0xf6, 0x0e, 0x61, 0x35, 0x57, 0xb9, 0x86, 0xc1, 0x1d, 0x9e,
    0xe1, 0xf8, 0x98, 0x11, 0x69, 0xd9, 0x8e, 0x94, 0x9b, 0x1e, 0x87, 0xe9, 0xce, 0x55, 0x28, 0xdf,
    0x8c, 0xa1, 0x89, 0x0d, 0xbf, 0xe6, 0x42, 0x68, 0x41, 0x99, 0x2d, 0x0f, 0xb0, 0x54, 0xbb, 0x16
)
_AES_INV_SBOX = [0] * 256
for _i, _v in enumerate(_AES_SBOX):
    _AES_INV_SBOX[_v] = _i
_AES_INV_SBOX = tuple(_AES_INV_SBOX)
_AES_RCON = (
    0x01,
    0x02,
    0x04,
    0x08,
    0x10,
    0x20,
    0x40,
    0x80,
    0x1b,
    0x36,
    0x6c,
    0xd8,
    0xab,
    0x4d
)


def _aes_xtime(a):
    if a & 0x80:
        return ((a << 1) ^ 0x1b) & 0xff
    return (a << 1) & 0xff


def _aes_gmul(a, b):
    p = 0
    while b:
        if b & 1:
            p ^= a
        a = _aes_xtime(a)
        b >>= 1
    return p


_AES_M02 = tuple(_aes_gmul(i, 0x02) for i in range(256))
_AES_M03 = tuple(_aes_gmul(i, 0x03) for i in range(256))
_AES_M09 = tuple(_aes_gmul(i, 0x09) for i in range(256))
_AES_M0B = tuple(_aes_gmul(i, 0x0b) for i in range(256))
_AES_M0D = tuple(_aes_gmul(i, 0x0d) for i in range(256))
_AES_M0E = tuple(_aes_gmul(i, 0x0e) for i in range(256))


def _aes_expand_key(key):
    nk = len(key) // 4
    nr = nk + 6
    words = []
    for i in range(nk):
        word = [
            key[4 * i],
            key[4 * i + 1],
            key[4 * i + 2],
            key[4 * i + 3]
        ]
        words.append(word)
    for i in range(nk, 4 * (nr + 1)):
        temp = list(words[i - 1])
        if i % nk == 0:
            temp = temp[1:] + temp[:1]
            temp = [_AES_SBOX[b] for b in temp]
            temp[0] ^= _AES_RCON[i // nk - 1]
        elif nk > 6 and i % nk == 4:
            temp = [_AES_SBOX[b] for b in temp]
        prev = words[i - nk]
        word = [
            prev[0] ^ temp[0],
            prev[1] ^ temp[1],
            prev[2] ^ temp[2],
            prev[3] ^ temp[3]
        ]
        words.append(word)
    round_keys = []
    for r in range(nr + 1):
        rk = []
        for c in range(4):
            rk.extend(words[4 * r + c])
        round_keys.append(rk)
    return round_keys


def _aes_shift_rows(s):
    return [
        s[0],
        s[5],
        s[10],
        s[15],
        s[4],
        s[9],
        s[14],
        s[3],
        s[8],
        s[13],
        s[2],
        s[7],
        s[12],
        s[1],
        s[6],
        s[11]
    ]


def _aes_inv_shift_rows(s):
    return [
        s[0],
        s[13],
        s[10],
        s[7],
        s[4],
        s[1],
        s[14],
        s[11],
        s[8],
        s[5],
        s[2],
        s[15],
        s[12],
        s[9],
        s[6],
        s[3]
    ]


def _aes_mix_columns(s):
    out = [0] * 16
    for c in range(4):
        a0 = s[c * 4]
        a1 = s[c * 4 + 1]
        a2 = s[c * 4 + 2]
        a3 = s[c * 4 + 3]
        out[c * 4] = _AES_M02[a0] ^ _AES_M03[a1] ^ a2 ^ a3
        out[c * 4 + 1] = a0 ^ _AES_M02[a1] ^ _AES_M03[a2] ^ a3
        out[c * 4 + 2] = a0 ^ a1 ^ _AES_M02[a2] ^ _AES_M03[a3]
        out[c * 4 + 3] = _AES_M03[a0] ^ a1 ^ a2 ^ _AES_M02[a3]
    return out


def _aes_inv_mix_columns(s):
    out = [0] * 16
    for c in range(4):
        a0 = s[c * 4]
        a1 = s[c * 4 + 1]
        a2 = s[c * 4 + 2]
        a3 = s[c * 4 + 3]
        out[c * 4] = _AES_M0E[a0] ^ _AES_M0B[a1] ^ _AES_M0D[a2] ^ _AES_M09[a3]
        out[c * 4 + 1] = _AES_M09[a0] ^ _AES_M0E[a1] ^ _AES_M0B[a2] ^ _AES_M0D[a3]
        out[c * 4 + 2] = _AES_M0D[a0] ^ _AES_M09[a1] ^ _AES_M0E[a2] ^ _AES_M0B[a3]
        out[c * 4 + 3] = _AES_M0B[a0] ^ _AES_M0D[a1] ^ _AES_M09[a2] ^ _AES_M0E[a3]
    return out


def _aes_encrypt_block(block, round_keys):
    nr = len(round_keys) - 1
    s = [block[i] ^ round_keys[0][i] for i in range(16)]
    for rnd in range(1, nr):
        s = [_AES_SBOX[b] for b in s]
        s = _aes_shift_rows(s)
        s = _aes_mix_columns(s)
        s = [s[i] ^ round_keys[rnd][i] for i in range(16)]
    s = [_AES_SBOX[b] for b in s]
    s = _aes_shift_rows(s)
    s = [s[i] ^ round_keys[nr][i] for i in range(16)]
    return bytes(s)


def _aes_decrypt_block(block, round_keys):
    nr = len(round_keys) - 1
    s = [block[i] ^ round_keys[nr][i] for i in range(16)]
    for rnd in range(nr - 1, 0, -1):
        s = _aes_inv_shift_rows(s)
        s = [_AES_INV_SBOX[b] for b in s]
        s = [s[i] ^ round_keys[rnd][i] for i in range(16)]
        s = _aes_inv_mix_columns(s)
    s = _aes_inv_shift_rows(s)
    s = [_AES_INV_SBOX[b] for b in s]
    s = [s[i] ^ round_keys[0][i] for i in range(16)]
    return bytes(s)


def _pkcs7_pad(data):
    n = 16 - (len(data) % 16)
    return data + bytes([n]) * n


def _pkcs7_unpad(data):
    if not data:
        raise ValueError("empty padded data")
    n = data[-1]
    if n < 1 or n > 16 or n > len(data):
        raise ValueError("bad pkcs7 padding")
    if bytes(data[-n:]) != bytes([n]) * n:
        raise ValueError("bad pkcs7 padding")
    return bytes(data[:-n])


def _aes_ecb_encrypt(data, key):
    round_keys = _aes_expand_key(key)
    out = bytearray()
    for i in range(0, len(data), 16):
        out += _aes_encrypt_block(data[i:i + 16], round_keys)
    return bytes(out)


def _aes_ecb_decrypt(data, key):
    round_keys = _aes_expand_key(key)
    out = bytearray()
    for i in range(0, len(data), 16):
        out += _aes_decrypt_block(data[i:i + 16], round_keys)
    return bytes(out)


def _aes_cbc_encrypt(data, key, iv):
    round_keys = _aes_expand_key(key)
    out = bytearray()
    prev = bytes(iv)
    for i in range(0, len(data), 16):
        block = bytes(a ^ b for a, b in zip(data[i:i + 16], prev))
        prev = _aes_encrypt_block(block, round_keys)
        out += prev
    return bytes(out)


def _der_read_tlv(data, pos):
    tag = data[pos]
    pos += 1
    first = data[pos]
    pos += 1
    if first & 0x80:
        count = first & 0x7f
        length = int.from_bytes(data[pos:pos + count], "big")
        pos += count
    else:
        length = first
    value = data[pos:pos + length]
    return tag, value, pos + length


def _rsa_parse_public_key(der):
    tag, spki, end = _der_read_tlv(der, 0)
    tag, alg, pos = _der_read_tlv(spki, 0)
    tag, bits, end = _der_read_tlv(spki, pos)
    tag, rsaseq, end = _der_read_tlv(bits, 1)
    tag, nbytes, pos = _der_read_tlv(rsaseq, 0)
    tag, ebytes, end = _der_read_tlv(rsaseq, pos)
    n = int.from_bytes(nbytes, "big")
    e = int.from_bytes(ebytes, "big")
    return n, e


_RSA_KEY_CACHE = {}


def _rsa_encrypt_pkcs1(message, n, e):
    k = (n.bit_length() + 7) // 8
    ps_len = k - len(message) - 3
    if ps_len < 8:
        raise ValueError("message too long for rsa key")
    ps = bytes(random.randrange(1, 256) for _ in range(ps_len))
    em = b"\x00\x02" + ps + b"\x00" + message
    c = pow(int.from_bytes(em, "big"), e, n)
    return c.to_bytes(k, "big")


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def clean_ep_name(name):
    return re.sub(r"[\$#]", "", str(name or "").strip())


class Spider(BaseSpider):
    CONFIG = {
        "appName": "河豚",
        "publicKey": "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQCr8SzZhjYy+rsya1K09t8d2K50pWFoBkgUqMpKOiW+3IEVKd4eTdvg9RSOjQ82kypL6R9BnsmrS1V8s4PVDwjQbUtYhTPPC9Hz16qY7rpD6m0d2vr09/UpWQ5uOy9PR0QTrsioveZ+DIe9jc3C+zBCu/kZSY/R8stwJoiitki3gwIDAQAB",
        "mSafeCode": "V04XQZNYRWN6T0JODZFIAG5CTZB3PT0=",
        "dataIv": "OC1A06E197EF10CF3F6058CA7A803B5E",
        "pkg": "com.djlxxl.xcydzkj",
        "host": "https://az1-1456692500.cos.ap-guangzhou.myqcloud.com/az1.txt",
        "vName": "7.0.0.2",
        "from": "蓝光4k,蓝光"
    }

    PAGE_SIZE = 21

    FILTER_FIELDS = (
        (
            "class",
            "剧情",
            "剧情"
        ),
        (
            "area",
            "地区",
            "地区"
        ),
        (
            "year",
            "年代",
            "年代"
        ),
        (
            "lang",
            "语言",
            "语言"
        ),
        (
            "star",
            "演员",
            "演员"
        ),
        (
            "director",
            "导演",
            "导演"
        ),
        (
            "extend_sort",
            "排序",
            "排序"
        )
    )

    FILTER_SKIP = {
        "直播": (
            "剧情",
            "地区",
            "年代",
            "语言",
            "演员",
            "导演"
        ),
        "漫剧": (
            "年代",
        )
    }

    FILTER_HIDE = {
        "电影": {
            "剧情": (
                "经典",
                "微电影"
            )
        },
        "剧集": {
            "剧情": (
                "乡村",
                "情景"
            )
        },
        "动漫": {
            "地区": (
                "其他",
            )
        },
        "综艺": {
            "语言": (
                "闽南语",
            ),
            "演员": (
                "周立波",
            )
        },
        "纪录片": {
            "语言": (
                "闽南语",
            )
        },
        "短剧": {
            "年代": (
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
                "2008",
                "2007",
                "2006",
                "2004",
                "2003",
                "2002",
                "2001",
                "2000"
            )
        }
    }

    def __init__(self):
        super(Spider, self).__init__()
        self.cfg = {}
        self.host = ""
        self.public_key = ""
        self.data_key = ""
        self.data_iv = ""
        self.common_key = "ed5fdsgucxumegqa"
        self.version = "3.0.2.1"
        self.dynamic_key = ""
        self.line_order = []
        self.line_block = []
        self._home_cache = None

    def init(self, extend=""):
        self.cfg = dict(self.CONFIG)
        self._home_cache = None
        if isinstance(extend, str) and "$" in extend:
            path, key = extend.split("$", 1)
            ext = self._load_config(path.strip(), key.strip())
            if isinstance(ext, dict):
                self.cfg.update(ext)
            elif ext:
                self.cfg["host"] = str(ext).strip()
        elif isinstance(extend, dict):
            self.cfg.update(extend)
        elif isinstance(extend, str) and extend.strip():
            stripped = extend.strip()
            if stripped.startswith("{"):
                try:
                    self.cfg.update(json.loads(stripped))
                except Exception:
                    self.cfg["host"] = stripped
            else:
                self.cfg["host"] = stripped

        self.host = str(self.cfg.get("host", "")).rstrip("/")
        self.public_key = str(self.cfg.get("publicKey", ""))
        self.data_key = str(self.cfg.get("mSafeCode", ""))
        self.data_iv = str(self.cfg.get("dataIv", ""))
        self.common_key = "ed5fdsgucxumegqa"
        self.version = str(self.cfg.get("vName", "3.0.2.1"))
        self.dynamic_key = ""

        from_config = self.cfg.get("from", "")
        self.line_order = []
        self.line_block = []
        if from_config and "@" in from_config:
            parts = from_config.split("@")
            if parts[0].strip():
                self.line_order = [
                    k.strip()
                    for k in re.split(r",|@@", parts[0])
                    if k.strip()
                ]
            if len(parts) > 1 and parts[1].strip():
                self.line_block = [
                    k.strip()
                    for k in re.split(r",|@@", parts[1])
                    if k.strip()
                ]
        elif from_config:
            self.line_order = [
                k.strip()
                for k in re.split(r",|@@", from_config)
                if k.strip()
            ]

        if self.host and self.host.endswith((".txt", ".json")):
            try:
                text = self._http_text(self.host)
                domain = json.loads(text).get("domain", "").strip().rstrip("/")
                if domain:
                    self.host = domain
            except Exception:
                pass

        if self.host:
            try:
                self._load_dynamic_key()
            except Exception:
                pass
        return None

    def _load_config(self, config_path, config_key=None):
        try:
            content = self._http_text(config_path)
            try:
                config = json.loads(content)
            except Exception:
                cleaned = re.sub(
                    r"(export\s+default\s+|module\.exports\s*=)|//.*?$|/\*.*?\*/",
                    "",
                    content,
                    flags=re.MULTILINE | re.DOTALL
                )
                match = re.search(r"(\{[\s\S]*\})", cleaned)
                if not match:
                    return None
                config = json.loads(match.group(1))
            if config_key:
                return config.get(config_key)
            return config
        except Exception:
            return None

    def isVideoFormat(self, url):
        return bool(re.search(r"(?i)\.(?:mp4|m3u8|flv|mkv|avi|ts|mov|mpd|m4a|wmv)(?:\?.*)?$", str(url)))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.dynamic_key = ""
        self._home_cache = None
        return None

    def _http_bytes(self, url, headers=None, body=None):
        options = {
            "headers": headers or {},
            "timeout": TIMEOUT_MS,
            "buffer": 3
        }
        if body is not None:
            options["method"] = "POST"
            options["body"] = list(body)
        resp = self.net.req(url, options)
        if resp.get("error"):
            raise RuntimeError(str(resp.get("error")))
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            raise RuntimeError("HTTP %s" % code)
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        raw = bytes(raw)
        if raw.startswith(b"\x1f\x8b"):
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
        else:
            headers_out = resp.get("headers") or {}
            enc = ""
            if isinstance(headers_out, dict):
                enc = headers_out.get("Content-Encoding", "") or ""
                if not enc:
                    enc = headers_out.get("content-encoding", "") or ""
                if isinstance(enc, list):
                    enc = enc[0] if enc else ""
            if enc == "deflate":
                try:
                    raw = zlib.decompress(raw)
                except Exception:
                    try:
                        raw = zlib.decompress(raw, -zlib.MAX_WBITS)
                    except Exception:
                        pass
        return raw

    def _http_text(self, url, headers=None):
        raw = self._http_bytes(url, headers)
        try:
            return raw.decode("utf-8")
        except Exception:
            return raw.decode("latin1", errors="ignore")

    @staticmethod
    def _varint(value):
        value = int(value)
        out = bytearray()
        while value > 0x7f:
            out.append((value & 0x7f) | 0x80)
            value >>= 7
        out.append(value)
        return bytes(out)

    @classmethod
    def _pb_int(cls, field, value):
        return cls._varint(field << 3) + cls._varint(value)

    @classmethod
    def _pb_bytes(cls, field, value):
        if isinstance(value, str):
            value = value.encode("utf-8")
        return cls._varint((field << 3) | 2) + cls._varint(len(value)) + value

    @staticmethod
    def _read_varint(data, pos):
        value = 0
        shift = 0
        while pos < len(data):
            b = data[pos]
            pos += 1
            value |= (b & 0x7f) << shift
            if not b & 0x80:
                return value, pos
            shift += 7
        raise ValueError("bad protobuf varint")

    @classmethod
    def _pb_parse(cls, data):
        fields = {}
        pos = 0
        while pos < len(data):
            key, pos = cls._read_varint(data, pos)
            field = key >> 3
            wire = key & 7
            if wire == 0:
                value, pos = cls._read_varint(data, pos)
            elif wire == 1:
                value = data[pos:pos + 8]
                pos += 8
            elif wire == 2:
                size, pos = cls._read_varint(data, pos)
                value = data[pos:pos + size]
                pos += size
            elif wire == 5:
                value = data[pos:pos + 4]
                pos += 4
            else:
                raise ValueError("unsupported protobuf wire type: %s" % wire)
            fields.setdefault(field, []).append(value)
        return fields

    @staticmethod
    def _first(fields, number, default=b""):
        values = fields.get(number)
        if values:
            return values[0]
        return default

    @staticmethod
    def _text(value):
        if isinstance(value, bytes):
            return value.decode("utf-8", "ignore")
        return str(value or "")

    @staticmethod
    def _unescape(text):
        if not text or "&" not in str(text):
            return text
        text = str(text)
        text = re.sub(r"&#x([0-9a-fA-F]+);", lambda m: chr(int(m.group(1), 16)), text)
        text = re.sub(r"&#(\d+);", lambda m: chr(int(m.group(1))), text)
        pairs = (
            ("&quot;", '"'),
            ("&apos;", "'"),
            ("&nbsp;", " "),
            ("&lt;", "<"),
            ("&gt;", ">"),
            ("&amp;", "&")
        )
        for src, dst in pairs:
            text = text.replace(src, dst)
        return text

    @classmethod
    def _clean(cls, value, default=""):
        return cls._unescape(cls._text(value)) or default

    @staticmethod
    def _strip_tags(text):
        text = str(text or "")
        text = re.sub(r"(?i)</p\s*>", "\n", text)
        text = re.sub(r"(?i)<br\s*/?>", "\n", text)
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    @classmethod
    def _clean_area(cls, value):
        text = cls._clean(value)
        text = re.split(r'["{}&]', text, 1)[0]
        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _random(length):
        chars = "1234567890ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
        return "".join(random.choice(chars) for _ in range(max(0, length - 1))) + "="

    @classmethod
    def _aes_encrypt_ecb(cls, text, key):
        padded = _pkcs7_pad(text.encode("utf-8"))
        cipher = _aes_ecb_encrypt(padded, key.encode("utf-8"))
        return base64.b64encode(cipher).decode("utf-8")

    @classmethod
    def _aes_decrypt_ecb(cls, text, key):
        raw = base64.b64decode(text)
        plain = _aes_ecb_decrypt(raw, key.encode("utf-8"))
        return _pkcs7_unpad(plain).decode("utf-8", "ignore")

    @classmethod
    def _aes_encrypt_cbc_hex(cls, text, key):
        key_b = key.encode("utf-8")
        padded = _pkcs7_pad(text.encode("utf-8"))
        cipher = _aes_cbc_encrypt(padded, key_b, key_b)
        return cipher.hex()

    @classmethod
    def _rsa_encrypt(cls, text, public_key_b64):
        cached = _RSA_KEY_CACHE.get(public_key_b64)
        if cached is None:
            der = base64.b64decode(public_key_b64)
            cached = _rsa_parse_public_key(der)
            _RSA_KEY_CACHE[public_key_b64] = cached
        n, e = cached
        cipher = _rsa_encrypt_pkcs1(text.encode("utf-8"), n, e)
        return base64.b64encode(cipher).decode("utf-8")

    def _device(self):
        uid = uuid.uuid4().hex.upper()
        return {
            "country": "CN",
            "vName": self.version,
            "cpuId": "MT6893Z%2FCZA",
            "young": 0,
            "facturer": "Xiaomi",
            "pkg": self.cfg.get("pkg", ""),
            "uuid": uid,
            "resolution": "1080x2272",
            "mac": "02%3A00%3A00%3A00%3A00%3A00",
            "abid": "397",
            "model": "M2012K11AC",
            "plat": "android",
            "udid": uid,
            "dpi": "440",
            "net": "1",
            "lang": "zh",
            "brand": "Xiaomi",
            "density": "2.75",
            "appName": self.cfg.get("appName", "橘汁"),
            "cpu": "arm64-v8a",
            "chid": "10000",
            "carrier": "%E8%81%94%E9%80%9A",
            "_vOsCode": 30,
            "vOs": "11",
            "v": 1,
            "tenantId": "",
            "vApp": self.version.replace(".", ""),
            "device": 0,
            "androidID": uid.lower()[:16]
        }

    def _public_headers(self, protobuf=True):
        key = self.dynamic_key or self.public_key
        device = self._device()
        timestamp = int(time.time() * 1000)
        random_str = self._random(16)
        vapp = device.get("vApp") or "3019"
        device["sig"] = self._rsa_encrypt(str(timestamp) + random_str + vapp, key)
        device["random_str"] = random_str
        device["timestamp"] = timestamp
        sig23 = self._aes_encrypt_ecb(str(timestamp) + random_str, self.data_iv)
        device["sig2"] = sig23[:8]
        device["sig3"] = sig23[8:]
        device_json = json.dumps(device, ensure_ascii=False, separators=(",", ":"))
        params = self._aes_encrypt_cbc_hex(device_json, self.common_key)
        if protobuf:
            ctype = "application/x-protobuf"
            accept = "application/x-protobuf"
        else:
            ctype = "application/json; charset=utf-8"
            accept = "application/json"
        public_params = json.dumps(
            {
                "paramsData": params
            },
            ensure_ascii=False,
            separators=(",", ":")
        )
        return {
            "User-Agent": UA_OKHTTP,
            "Accept": accept,
            "Content-Type": ctype,
            "publicParams": public_params
        }

    def _secure_body(self, params):
        timestamp = int(time.time() * 1000)
        random8 = self._random(8)
        fake20 = self._random(20)
        parts = []
        for k, v in params.items():
            if v is not None and str(v) != "":
                parts.append("%s=%s" % (k, v))
        query = "&".join(parts)
        encrypted = random8 + self._aes_encrypt_ecb(query + str(timestamp), self.data_key)
        body_parts = [
            self._pb_bytes(1, encrypted[:20]),
            self._pb_bytes(2, encrypted[20:]),
            self._pb_bytes(3, fake20),
            self._pb_int(4, timestamp),
            self._pb_bytes(5, random8)
        ]
        return b"".join(body_parts)

    def _api_post(self, path, body):
        if not self.host:
            raise RuntimeError("接口域名获取失败")
        return self._http_bytes(self.host + path, self._public_headers(True), body)

    def _get_json(self, path):
        if not self.host:
            raise RuntimeError("接口域名获取失败")
        raw = self._http_bytes(self.host + path, self._public_headers(False))
        return json.loads(raw.decode("utf-8"))

    def _api_data(self, raw):
        return self._first(self._pb_parse(raw), 3, b"")

    def _load_dynamic_key(self):
        timestamp = int(time.time() * 1000)
        random_str = self._random(16)
        sign = self._rsa_encrypt(str(timestamp) + random_str, self.public_key)
        body_parts = [
            self._pb_int(1, timestamp),
            self._pb_bytes(2, sign),
            self._pb_bytes(3, self._random(16)),
            self._pb_bytes(4, random_str),
            self._pb_bytes(5, self._random(16))
        ]
        data = self._api_data(self._api_post("/api/v5/find/app/zone", b"".join(body_parts)))
        f = self._pb_parse(data)
        self.dynamic_key = "".join(self._text(self._first(f, n)) for n in (2, 3, 4, 5))

    def _parse_cover(self, raw):
        f = self._pb_parse(raw)
        return {
            "path": self._clean(self._first(f, 1)),
            "thumb": self._clean(self._first(f, 2))
        }

    def _parse_drama(self, raw):
        f = self._pb_parse(raw)
        cover_raw = self._first(f, 2, b"")
        cover = self._parse_cover(cover_raw) if cover_raw else {}
        pic = cover.get("thumb") or cover.get("path", "")
        return {
            "vod_id": str(self._first(f, 3, 0)),
            "vod_name": self._clean(self._first(f, 5)),
            "vod_pic": pic,
            "vod_remarks": format_remarks(BRAND, self._clean(self._first(f, 13))),
            "vod_year": str(self._first(f, 14, "")),
            "vod_area": self._clean_area(self._first(f, 1))
        }

    def _parse_drama_page(self, raw):
        page = self._pb_parse(self._api_data(raw))
        return [self._parse_drama(v) for v in page.get(1, [])]

    @classmethod
    def _pb_total(cls, fields):
        value = cls._first(fields, 16, 0)
        if isinstance(value, bytes):
            try:
                value = cls._read_varint(value, 0)[0]
            except Exception:
                return 0
        try:
            return max(0, int(value))
        except Exception:
            return 0

    @staticmethod
    def _split_filter_values(raw):
        if isinstance(raw, (list, tuple)):
            values = [str(v).strip() for v in raw]
        else:
            values = [v.strip() for v in str(raw or "").split(",")]
        result = []
        for value in values:
            if value and value not in result:
                result.append(value)
        return result

    def _build_filters(self, items):
        filters = {}
        for item in items or []:
            tid = str(item.get("id") or "").strip()
            if not tid:
                continue
            name = str(item.get("name") or "").strip()
            skip = self.FILTER_SKIP.get(name, ())
            hide = self.FILTER_HIDE.get(name, {})
            try:
                data = json.loads(item.get("converUrl") or "{}")
            except Exception:
                data = {}
            if not isinstance(data, dict):
                data = {}
            groups = []
            for field, key, label in self.FILTER_FIELDS:
                if key in skip:
                    continue
                hidden = hide.get(key, ())
                values = [
                    v
                    for v in self._split_filter_values(data.get(field))
                    if v not in hidden
                ]
                if not values:
                    continue
                if key == "排序":
                    options = []
                    if "最新" in values:
                        init_value = "最新"
                    else:
                        init_value = values[0]
                else:
                    options = [
                        {
                            "n": "全部",
                            "v": ""
                        }
                    ]
                    init_value = ""
                for value in values:
                    options.append(
                        {
                            "n": value,
                            "v": value
                        }
                    )
                groups.append(
                    {
                        "key": key,
                        "name": label,
                        "init": init_value,
                        "value": options
                    }
                )
            if groups:
                filters[tid] = groups
        return filters

    @staticmethod
    def _extend_get(extend, keys, default=""):
        for key in keys:
            value = extend.get(key)
            if value is None:
                continue
            value = str(value).strip()
            if value and value != "全部":
                return value
        return default

    def _parse_video(self, raw):
        f = self._pb_parse(raw)
        return {
            "title": self._text(self._first(f, 2)),
            "path": self._text(self._first(f, 4)),
            "source": self._text(self._first(f, 9)),
            "source_cn": self._text(self._first(f, 10))
        }

    def _is_match_line(self, line_name, keyword):
        name = line_name.strip().lower()
        key = keyword.strip()
        try:
            if key.startswith("/") and key.endswith("/"):
                return bool(re.search(key[1:-1], name, re.IGNORECASE))
        except Exception:
            pass
        return key.lower() in name

    def _sort_and_filter_lines(self, lines):
        if not lines:
            return lines
        if self.line_block:
            filtered = []
            for line in lines:
                blocked = False
                for kw in self.line_block:
                    if self._is_match_line(line["name"], kw):
                        blocked = True
                        break
                if not blocked:
                    filtered.append(line)
            lines = filtered
        if self.line_order:
            sorted_lines = []
            remaining = lines[:]
            for keyword in self.line_order:
                matched = []
                unmatched = []
                for line in remaining:
                    if self._is_match_line(line["name"], keyword):
                        matched.append(line)
                    else:
                        unmatched.append(line)
                sorted_lines.extend(matched)
                remaining = unmatched
            lines = sorted_lines + remaining
        return lines

    def _paging(self, page, count, total):
        if count <= 0:
            return 1, 0
        if total > 0:
            pagecount = (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE
            if pagecount < 1:
                pagecount = 1
            return pagecount, total
        if count < self.PAGE_SIZE:
            return page, (page - 1) * self.PAGE_SIZE + count
        return page + 1, 0

    def homeContent(self, filter):
        if self._home_cache is not None:
            classes, filters = self._home_cache
        else:
            classes = []
            filters = {}
            try:
                obj = self._get_json("/api/v3/drama/getCategory?orderBy=type_id")
                data = obj.get("data") or []
                for item in data:
                    if str(item.get("name", "")) == "公告":
                        continue
                    tid = str(item.get("id", ""))
                    name = str(item.get("name", ""))
                    if not tid:
                        continue
                    classes.append(
                        {
                            "type_id": tid,
                            "type_name": name
                        }
                    )
                filters = self._build_filters(data)
                if classes:
                    self._home_cache = (classes, filters)
            except Exception:
                pass
        result = {
            "class": classes
        }
        if filter:
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        try:
            obj = self._get_json("/api/ex/v3/security/tag/list")
            data = obj.get("data", "")
            if data and isinstance(data, str):
                stripped = data.strip()
                if stripped and stripped[0] not in ("[", "{"):
                    data = self._aes_decrypt_ecb(data, self.data_key)
                    data = self._aes_decrypt_ecb(data, self.data_iv)
            if isinstance(data, str):
                arr = json.loads(data)
            else:
                arr = data
            videos = []
            for block in arr or []:
                for section in block.get("sections") or []:
                    for vod in section.get("vodList") or []:
                        pic = (vod.get("coverImage") or {}).get("path", "")
                        videos.append(
                            {
                                "vod_id": str(vod.get("id", "")),
                                "vod_name": vod.get("name", ""),
                                "vod_pic": pic,
                                "vod_remarks": format_remarks(BRAND, vod.get("remark", ""))
                            }
                        )
            return {
                "list": videos
            }
        except Exception:
            return {
                "list": []
            }

    def categoryContent(self, tid, pg, filter, extend):
        ext = extend if isinstance(extend, dict) else {}
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        params = {
            "pagesize": str(self.PAGE_SIZE),
            "typeId1": str(tid),
            "page": str(page),
            "vodOrderBy": self._extend_get(ext, ("排序", "sort", "order"), "最新"),
            "vodArea": self._extend_get(ext, ("地区", "area")),
            "vodLang": self._extend_get(ext, ("语言", "lang")),
            "vodClass": self._extend_get(ext, ("剧情", "类型", "class")),
            "vodYear": self._extend_get(ext, ("年代", "年份", "year")),
            "vodActor": self._extend_get(ext, ("演员", "star", "actor")),
            "vodDirector": self._extend_get(ext, ("导演", "director"))
        }
        try:
            raw = self._api_post("/api/proto/v5/drama/category", self._secure_body(params))
            data = self._pb_parse(self._api_data(raw))
            dramas = []
            seen = set()
            for item in data.get(1, []) or []:
                if not isinstance(item, bytes):
                    continue
                vod = self._parse_drama(item)
                if not vod.get("vod_id") or vod["vod_id"] in seen:
                    continue
                seen.add(vod["vod_id"])
                dramas.append(vod)
            total = self._pb_total(data)
            pagecount, total = self._paging(page, len(dramas), total)
            return {
                "list": dramas,
                "page": page,
                "pagecount": pagecount,
                "limit": self.PAGE_SIZE,
                "total": total
            }
        except Exception:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": self.PAGE_SIZE,
                "total": 0
            }

    def _detail(self, video_id):
        raw = self._api_post(
            "/api/proto/v5/drama/getDetail",
            self._secure_body(
                {
                    "id": str(video_id)
                }
            )
        )
        f = self._pb_parse(self._api_data(raw))
        cover_raw = self._first(f, 2, b"")
        cover = self._parse_cover(cover_raw) if cover_raw else {}
        sources = {}
        for item in f.get(29, []):
            video = self._parse_video(item)
            quality = video.get("source_cn", "") or video.get("source", "") or "未知"
            source = video.get("source", "") or ""
            if source and quality != source:
                line_name = "%s (%s)" % (quality, source)
            else:
                line_name = quality
            path = video["path"]
            if not self.isVideoFormat(path):
                token_obj = {
                    "vodPlayFrom": video["source"],
                    "playUrl": path
                }
                token_json = json.dumps(token_obj, ensure_ascii=False, separators=(",", ":"))
                token = base64.b64encode(token_json.encode()).decode()
            else:
                token = path
            ep_name = clean_ep_name(video["title"]) or "播放"
            sources.setdefault(line_name, []).append(ep_name + "$" + token)

        lines = []
        for name, urls in sources.items():
            lines.append(
                {
                    "name": name,
                    "urls": urls
                }
            )
        lines = self._sort_and_filter_lines(lines)

        vod_name = self._clean(self._first(f, 9))
        if not vod_name and not lines:
            raise RuntimeError("找不到该影片")

        if lines:
            froms = [PLAY_FROM]
            url_groups = ["#".join(lines[0]["urls"])]
            for line in lines:
                froms.append(line["name"])
                url_groups.append("#".join(line["urls"]))
            play_from = "$$$".join(froms)
            play_url = "$$$".join(url_groups)
        else:
            play_from = PLAY_FROM
            play_url = ""

        pic = cover.get("path") or cover.get("thumb", "")
        actor_raw = self._clean(self._first(f, 25))
        if actor_raw:
            actor = actor_raw + " " + TG_SUFFIX
        else:
            actor = TG_SUFFIX
        area = self._clean_area(self._first(f, 1))
        year = str(self._first(f, 18, ""))
        remarks_raw = self._clean(self._first(f, 26))
        content_raw = self._clean(self._first(f, 6))
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.host,
            "━" * 28,
            "━" * 7
        ]
        if content_raw:
            body = self._strip_tags(content_raw).replace("导演", "")
        else:
            category_text = area
            if year and year != "0":
                if category_text:
                    category_text = category_text + " " + year
                else:
                    category_text = year
            body_lines = [
                "标题：" + vod_name,
                "分类：" + category_text,
                "片源：" + self.host,
                "编号：" + str(video_id),
                "相关推荐："
            ]
            body = "\n".join(body_lines).replace("导演", "")
        vod_content = "\n".join(brand_lines) + "\n" + body

        vod = {
            "vod_id": str(video_id),
            "vod_name": vod_name,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": actor,
            "vod_director": DIRECTOR,
            "vod_area": area,
            "vod_year": year,
            "vod_remarks": format_remarks(BRAND, remarks_raw),
            "vod_content": vod_content,
            "vod_play_from": play_from,
            "vod_play_url": play_url
        }
        return {
            "list": [vod]
        }

    def detailContent(self, ids):
        if not ids:
            return {
                "list": []
            }
        try:
            responses = [self._detail(video_id) for video_id in ids]
        except Exception as e:
            return {
                "list": [],
                "msg": str(e)
            }
        merged = []
        for response in responses:
            for item in response["list"]:
                merged.append(item)
        return {
            "list": merged
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = max(1, int(pg or 1))
        except Exception:
            page = 1
        try:
            params = {
                "searchKeys": key,
                "page": str(page),
                "pagesize": str(self.PAGE_SIZE)
            }
            raw = self._api_post("/api/proto/v5/drama/search", self._secure_body(params))
            data = self._pb_parse(self._api_data(raw))
            results = []
            seen = set()
            for item in data.get(1, []) or []:
                if not isinstance(item, bytes):
                    continue
                vod = self._parse_drama(item)
                if not vod.get("vod_id") or vod["vod_id"] in seen:
                    continue
                seen.add(vod["vod_id"])
                results.append(vod)
            total = self._pb_total(data)
            pagecount, total = self._paging(page, len(results), total)
            return {
                "list": results,
                "page": page,
                "pagecount": pagecount,
                "limit": self.PAGE_SIZE,
                "total": total
            }
        except Exception:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": self.PAGE_SIZE,
                "total": 0
            }

    def _direct_result(self, url, headers):
        result = {
            "parse": 0,
            "url": url,
            "header": headers
        }
        path = str(url).lower().split("?")[0]
        suffixes = (
            ".m3u8",
            ".mp4",
            ".mkv",
            ".flv",
            ".ts",
            ".mpd",
            ".mov",
            ".m4a",
            ".wmv",
            ".avi"
        )
        has_suffix = False
        for suffix in suffixes:
            if path.endswith(suffix):
                has_suffix = True
                break
        if not has_suffix:
            result["format"] = "hls"
        return result

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        play_id = str(id or "")
        try:
            if self.isVideoFormat(play_id):
                headers = {
                    "User-Agent": UA_OKHTTP
                }
                return self._direct_result(play_id, headers)
            params = json.loads(base64.b64decode(play_id).decode("utf-8"))
            raw = self._api_post("/api/proto/v5/videoUsableUrl", self._secure_body(params))
            f = self._pb_parse(self._api_data(raw))
            headers = {}
            for entry in f.get(6, []):
                ef = self._pb_parse(entry)
                k = self._text(self._first(ef, 1))
                v = self._text(self._first(ef, 2))
                if k:
                    headers[k] = v
            url = self._text(self._first(f, 1))
            if not url:
                return {
                    "parse": 0,
                    "msg": "未找到播放地址"
                }
            if not headers:
                headers = {
                    "User-Agent": UA_OKHTTP
                }
            return self._direct_result(url, headers)
        except Exception:
            return {
                "parse": 0,
                "msg": "播放地址解析失败"
            }

    def action(self, action):
        return {
            "msg": "ok"
        }

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [
            404,
            "text/plain; charset=utf-8",
            b"Proxy not configured",
            {}
        ]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
