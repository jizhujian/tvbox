# 直播电视 FongMi 爬虫 v1.1.0（Rocky，2026-12-02）
import re
import json
import functools
import urllib.parse
from urllib.parse import urlsplit

from base.spider import Spider as BaseSpider

PAGE_SIZE = 60


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


def nat_cmp(a, b):
    ax = re.findall(r"\d+|\D+", str(a))
    bx = re.findall(r"\d+|\D+", str(b))
    length = max(len(ax), len(bx))
    for i in range(length):
        if i >= len(ax):
            return -1
        if i >= len(bx):
            return 1
        an = ax[i].isdigit()
        bn = bx[i].isdigit()
        if an and bn:
            diff = int(ax[i]) - int(bx[i])
            if diff:
                return -1 if diff < 0 else 1
        elif ax[i] != bx[i]:
            return -1 if ax[i] < bx[i] else 1
    return 0


_COUNT_RE = re.compile(r"共\s*\d+\s*(?:集|首|部|个|条|话|片段)|解析汇聚")


def _summary_banned(text):
    if "导演" in text:
        return True
    return _COUNT_RE.search(text) is not None


def _fold(text):
    return re.sub(r"\s+", " ", str(text or "")).strip()


class Spider(BaseSpider):
    CATS = [
        '央视综合', '央视风云', '4K超高清', '卫视', '地方影视', '地方生活',
        '地方教育财经', '电影', '少儿动漫', '体育', '新闻资讯', '纪录探索',
        '综艺娱乐', '国外体育4K', '国外体育', 'NBC系列',
    ]
    CHANNELS = [
        ['CCTV-1', 0, 'http://198.204.228.26/live/cctv1hd.m3u8',
         'http://192.151.150.154/live/cctv1hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV1.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-10', 0, 'http://192.151.150.154/live/cctv10hd.m3u8',
         'http://107.150.60.122/live//cctv10hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV10.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-11', 0, 'http://107.150.60.122/live/cctv11hd.m3u8',
         'http://192.151.150.154/live/cctv11hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV11.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-12', 0, 'http://107.150.60.122/live/cctv12hd.m3u8',
         'http://107.150.60.122/live//cctv12hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV12.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-13', 0, 'http://192.151.150.154/live/cctv13hd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cctv13hd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV13.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-14', 0, 'http://198.204.228.26/live/cctv14hd.m3u8',
         'http://107.150.60.122/live//cctv14hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV14.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-15', 0, 'http://198.204.228.26/live/cctv15hd.m3u8',
         'http://107.150.60.122/live/cctv15hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV15.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-16', 0, 'http://38.75.136.137:98/gslb/dsdqbv/cctv16hd.m3u8?auth=test20251009',
         'http://38.75.136.137:98/gslb/dsdqpub/cctv16hd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV16.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-17', 0, 'http://107.150.60.122/live//cctv17hd.m3u8',
         'http://198.204.228.26/live/cctv17hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV17.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-2', 0, 'http://198.204.228.26/live/cctv2hd.m3u8',
         'http://192.151.150.154/live/cctv2hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV2.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-3', 0, 'http://107.150.60.122/live/cctv3hd.m3u8',
         'http://69.30.245.50/live/cctv3.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV3.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-4', 0, 'http://107.150.60.122/live/cctv4hd.m3u8',
         'http://69.30.245.50/live/cctv4.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV4.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-4K', 2, 'http://192.151.150.154/live/cctv4k.m3u8',
         'http://198.204.228.26/live/cctv4k.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FCCTV%2FCCTV-4K.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-5', 0, 'http://38.75.136.137:98/gslb/dsdqbv/cctv5hd.m3u8?auth=test20251009',
         'http://38.75.136.137:98/gslb/dsdqpub/cctv5hd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV5.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-5+', 0, 'https://php.jdshipin.com/TVOD/iptv.php?id=cctv5p',
         'http://38.75.136.137:98/gslb/dsdqbv/cctv5p.m3u8?auth=test20251009', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV5.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-6', 0, 'http://198.204.228.26/live/cctv6hd.m3u8',
         'http://192.151.150.154/live/cctv6hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV6.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-7', 0, 'http://107.150.60.122/live/cctv7hd.m3u8',
         'http://192.151.150.154/live/cctv7hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV7.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-8', 0, 'http://107.150.60.122/live//cctv8hd.m3u8',
         'http://198.204.228.26/live/cctv8hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV8.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-8K', 2, 'http://192.151.150.154/live/cctv8k.m3u8',
         'http://198.204.228.26/live/cctv8k.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV8K.png&w=400&h=600&fit=contain&bg=000'],
        ['CCTV-9', 0, 'https://xykt-fix.github.io/Y77.m3u8',
         'http://107.150.60.122/live/cctv9hd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCCTV9.png&w=400&h=600&fit=contain&bg=000'],
        ['CETV-1', 6, 'http://198.204.228.26/live/cetv1hd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cetv1hd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV1.png&w=400&h=600&fit=contain&bg=000'],
        ['CETV-2', 6, 'http://198.204.228.26/live/cetv2.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV2.png&w=400&h=600&fit=contain&bg=000'],
        ['CETV-4', 6, 'http://198.204.228.26/live/cetv4.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV4.png&w=400&h=600&fit=contain&bg=000'],
        ['CHC动作电影', 7, 'http://107.150.60.122/live/chcdz.m3u8',
         'http://198.204.228.26/live/chcdz.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCHC%E5%8A%A8%E4%BD%9C%E7%94%B5%E5%BD%B1.png&w=400&h=600&fit=contain&bg=000'],
        ['CHC家庭影院', 7, 'http://107.150.60.122/live/chcjt.m3u8',
         'http://198.204.228.26/live/chcjt.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCHC%E5%AE%B6%E5%BA%AD%E5%BD%B1%E9%99%A2.png&w=400&h=600&fit=contain&bg=000'],
        ['CHC影迷电影', 7, 'http://107.150.60.122/live/chchd.m3u8',
         'http://198.204.228.26/live/chchd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCHC%E5%BD%B1%E8%BF%B7%E7%94%B5%E5%BD%B1.png&w=400&h=600&fit=contain&bg=000'],
        ['三沙卫视', 3, 'http://107.150.60.122/live/ssws.m3u8',
         'http://198.204.228.26/live/ssws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%89%E6%B2%99%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['上海都市', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=shylhd',
         'http://38.75.136.137:98/gslb/dsdqpub/shylhd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%8A%E6%B5%B7%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['世界地理', 1, 'http://107.150.60.122/live/sjdl.m3u8',
         'http://192.151.150.154/live/sjdl.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%96%E7%95%8C%E5%9C%B0%E7%90%86.png&w=400&h=600&fit=contain&bg=000'],
        ['东南卫视', 3, 'http://107.150.60.122/live/dnwshd.m3u8',
         'http://192.151.150.154/live/dnwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%9C%E5%8D%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['东方卫视', 3, 'http://107.150.60.122/live/dfwshd.m3u8',
         'http://198.204.228.26/live/dfwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%9C%E6%96%B9%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['东方影视', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=shdsjhd',
         'http://38.75.136.137:98/gslb/dsdqpub/shdsjhd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%B8%9C%E6%96%B9%E5%BD%B1%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['中国教育3', 6, 'http://107.150.60.122/live/cetv3.m3u8',
         'http://198.204.228.26/live/cetv3.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2FCETV3.png&w=400&h=600&fit=contain&bg=000'],
        ['云南卫视', 3, 'http://192.151.150.154/live/ynwshd.m3u8',
         'http://107.150.60.122/live/ynwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%BA%91%E5%8D%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['五星体育', 9, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=wxtyhd',
         'http://38.75.136.137:98/gslb/dsdqpub/wxtyhd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%BA%94%E6%98%9F%E4%BD%93%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['优漫卡通', 8, 'http://198.204.228.26/live/ymkt.m3u8',
         'http://192.151.150.154/live/ymkt.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E4%BC%98%E6%BC%AB%E5%8D%A1%E9%80%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['兵器科技', 1, 'http://192.151.150.154/live/gfjs.m3u8',
         'http://107.150.60.122/live/gfjs.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%85%B5%E5%99%A8%E7%A7%91%E6%8A%80.png&w=400&h=600&fit=contain&bg=000'],
        ['兵团卫视', 3, 'http://198.204.228.26/live/btws.m3u8',
         'http://192.151.150.154/live/btws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FWeiShi%2FBingTuan.png&w=400&h=600&fit=contain&bg=000'],
        ['内蒙古卫视', 3, 'http://107.150.60.122/live/nmgws.m3u8',
         'http://198.204.228.26/live/nmgws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%86%85%E8%92%99%E5%8F%A4%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['北京体育休闲', 9, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv6',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8C%97%E4%BA%AC%E4%BD%93%E8%82%B2%E4%BC%91%E9%97%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['北京卫视', 3, 'http://107.150.60.122/live/bjwshd.m3u8',
         'http://192.151.150.154/live/bjwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8C%97%E4%BA%AC%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['北京新闻', 10, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv9',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_XinWen.png&w=400&h=600&fit=contain&bg=000'],
        ['北京生活', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv7',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_ShengHuo.png&w=400&h=600&fit=contain&bg=000'],
        ['北京纪实科教', 11, 'http://192.151.150.154/live/btv3.m3u8',
         'http://198.204.228.26/live/btv3.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8C%97%E4%BA%AC%E7%BA%AA%E5%AE%9E%E7%A7%91%E6%95%99.png&w=400&h=600&fit=contain&bg=000'],
        ['北京财经', 6, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=btv5',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_CaiJing.png&w=400&h=600&fit=contain&bg=000'],
        ['卡酷少儿', 8, 'http://192.151.150.154/live/btvkk.m3u8',
         'http://198.204.228.26/live/btvkk.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FBRTV%2FBRTV_KakuShaoEr.png&w=400&h=600&fit=contain&bg=000'],
        ['卫生健康', 1, 'http://107.150.60.122/live/wsjk.m3u8',
         'http://192.151.150.154/live/wsjk.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8D%AB%E7%94%9F%E5%81%A5%E5%BA%B7.png&w=400&h=600&fit=contain&bg=000'],
        ['厦门卫视', 3, 'http://192.151.150.154/live/xmws.m3u8',
         'http://107.150.60.122/live/xmws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8E%A6%E9%97%A8%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['发现之旅', 1, 'http://107.150.60.122/live/fxzl.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fxzl', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%8F%91%E7%8E%B0%E4%B9%8B%E6%97%85.png&w=400&h=600&fit=contain&bg=000'],
        ['吉林卫视', 3, 'http://107.150.60.122/live/jlwshd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=jlwshd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%90%89%E6%9E%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['吉林生活', 5, 'http://198.204.228.26/live/jlsh.m3u8',
         'http://192.151.150.154/live/jlsh.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%90%89%E6%9E%97%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['吉林都市', 5, 'http://192.151.150.154/live/jlds.m3u8',
         'http://198.204.228.26/live/jlds.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%90%89%E6%9E%97%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['周星驰电影', 7, 'http://107.150.60.122/live/lbzxc.m3u8',
         'http://192.151.150.154/live/lbzxc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2Fa%2Faf%2FChowKL2.JPG&w=400&h=600&fit=contain&bg=000'],
        ['周润发电影', 7, 'http://107.150.60.122/live/lbzrf.m3u8',
         'http://192.151.150.154/live/lbzrf.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2F7%2F7b%2FChow_Yun_Fat_for_wiki.jpg&w=400&h=600&fit=contain&bg=000'],
        ['哈哈炫动', 8, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=xdkthd',
         'http://38.75.136.137:98/gslb/dsdqpub/xdkthd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%93%88%E5%93%88%E7%82%AB%E5%8A%A8.png&w=400&h=600&fit=contain&bg=000'],
        ['嘉佳卡通', 8, 'http://198.204.228.26/live/gdjjkt.m3u8',
         'http://192.151.150.154/live/gdjjkt.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%98%89%E4%BD%B3%E5%8D%A1%E9%80%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['四川卫视', 3, 'http://107.150.60.122/live/scwshd.m3u8',
         'http://198.204.228.26/live/scwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%9B%9B%E5%B7%9D%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['国学频道', 6, 'http://198.204.228.26/live/gxpd.m3u8',
         'http://192.151.150.154/live/gxpd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%9B%BD%E5%AD%A6.png&w=400&h=600&fit=contain&bg=000'],
        ['大湾区卫视', 3, 'http://198.204.228.26/live/nfws.m3u8',
         'http://107.150.60.122/live/nfws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%A7%E6%B9%BE%E5%8C%BA%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['天元围棋', 9, 'http://198.204.228.26/live/gztywq.m3u8',
         'http://192.151.150.154/live/gztywq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%A9%E5%85%83%E5%9B%B4%E6%A3%8B.png&w=400&h=600&fit=contain&bg=000'],
        ['天津体育', 9, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv5',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv5.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E4%BD%93%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['天津卫视', 3, 'http://107.150.60.122/live/tjwshd.m3u8',
         'http://198.204.228.26/live/tjwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%A9%E6%B4%A5%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['天津文艺', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv2',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv2.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E6%96%87%E8%89%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['天津新闻', 10, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv1',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv1.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['天津都市', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=tjtv4',
         'http://38.75.136.137:98/gslb/dsdqpub/tjtv4.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%A9%E6%B4%A5%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['央视台球', 1, 'http://107.150.60.122/live/ystq.m3u8',
         'http://192.151.150.154/live/ystq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A4%AE%E8%A7%86%E5%8F%B0%E7%90%83.png&w=400&h=600&fit=contain&bg=000'],
        ['央视文化精品', 1, 'http://107.150.60.122/live/ysjp.m3u8',
         'http://192.151.150.154/live/ysjp.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E5%A4%AE%E8%A7%86%E6%96%87%E5%8C%96%E7%B2%BE%E5%93%81.png&w=400&h=600&fit=contain&bg=000'],
        ['女性时尚', 1, 'http://192.151.150.154/live/nxss.m3u8',
         'http://107.150.60.122/live/nxss.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%A5%B3%E6%80%A7%E6%97%B6%E5%B0%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['宁夏卫视', 3, 'http://107.150.60.122/live/nxws.m3u8',
         'http://198.204.228.26/live/nxws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%AE%81%E5%A4%8F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['安徽卫视', 3, 'http://107.150.60.122/live/ahwshd.m3u8',
         'http://198.204.228.26/live/ahwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%AE%89%E5%BE%BD%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['山东卫视', 3, 'http://107.150.60.122/live/sdwshd.m3u8',
         'http://198.204.228.26/live/sdwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B1%B1%E4%B8%9C%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['山西卫视', 3, 'http://107.150.60.122/live/sxwshd.m3u8',
         'http://198.204.228.26/live/sxwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B1%B1%E8%A5%BF%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['广东体育', 9, 'http://198.204.228.26/live/gdty.m3u8',
         'http://192.151.150.154/live/gdty.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E4%BD%93%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['广东卫视', 3, 'http://107.150.60.122/live/gdwshd.m3u8',
         'http://198.204.228.26/live/gdwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['广东新闻', 10, 'http://198.204.228.26/live/gdxwa.m3u8',
         'http://198.204.228.26/live/gdxw.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['广东民生', 5, 'http://198.204.228.26/live/gdgg.m3u8',
         'http://192.151.150.154/live/gdgg.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E6%B0%91%E7%94%9F.png&w=400&h=600&fit=contain&bg=000'],
        ['广东珠江', 5, 'http://198.204.228.26/live/gdzja.m3u8',
         'http://198.204.228.26/live/gdzj.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E4%B8%9C%E7%8F%A0%E6%B1%9F.png&w=400&h=600&fit=contain&bg=000'],
        ['广西卫视', 3, 'http://107.150.60.122/live/gxwshd.m3u8',
         'http://198.204.228.26/live/gxwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E8%A5%BF%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['广西国际', 5, 'http://198.204.228.26/live/gxgj.m3u8',
         'http://192.151.150.154/live/gxgj.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E8%A5%BF%E5%9B%BD%E9%99%85.png&w=400&h=600&fit=contain&bg=000'],
        ['广西新闻', 10, 'http://198.204.228.26/live/gxxw.m3u8',
         'http://107.150.60.122/live/gxxw.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E5%B9%BF%E8%A5%BF%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['怀旧剧场', 1, 'http://198.204.228.26/live/hjjc.m3u8',
         'http://192.151.150.154/live/hjjc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%80%80%E6%97%A7%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['成龙电影', 7, 'http://107.150.60.122/live/lbcl.m3u8',
         'http://192.151.150.154/live/lbcl.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fcommons%2F3%2F35%2FJackie_Chan.jpg&w=400&h=600&fit=contain&bg=000'],
        ['新疆卫视', 3, 'http://107.150.60.122/live/xjws.m3u8',
         'http://198.204.228.26/live/xjws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%96%B0%E7%96%86%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['早期教育', 8, 'http://38.75.136.137:98/gslb/dsdqpub/zqjy.m3u8?auth=testpub',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%97%A9%E6%9C%9F%E6%95%99%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['林正英影院', 7, 'http://107.150.60.122/live/lblzy.m3u8',
         'http://198.204.228.26/live/lblzy.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Fupload.wikimedia.org%2Fwikipedia%2Fzh%2F1%2F13%2F%25E6%259E%2597%25E6%25AD%25A3%25E8%258B%25B1.jpg&w=400&h=600&fit=contain&bg=000'],
        ['欢笑剧场', 12, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hxjchd',
         'http://38.75.136.137:98/gslb/dsdqpub/hxjchd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%AC%A2%E7%AC%91%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['江苏卫视', 3, 'http://107.150.60.122/live/jswshd.m3u8',
         'http://198.204.228.26/live/jswshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%8B%8F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['江西公共农业', 5, 'http://192.151.150.154/live/jxtv5.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B1%9F%E8%A5%BF%E5%85%AC%E5%85%B1%E5%86%9C%E4%B8%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['江西卫视', 3, 'http://107.150.60.122/live/jxwshd.m3u8',
         'http://198.204.228.26/live/jxwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%8B%8F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['江西少儿家庭', 8, 'http://107.150.60.122/live/jxtv6.m3u8',
         'http://198.204.228.26/live/jxtv6.m3u8', ''],
        ['江西新闻', 10, 'http://192.151.150.154/live/jxtv7.m3u8',
         'http://107.150.60.122/live/jxtv7.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%A5%BF%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['江西经济生活', 6, 'http://192.151.150.154/live/jxtv3.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B1%9F%E8%A5%BF%E7%BB%8F%E6%B5%8E%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['江西都市', 5, 'http://192.151.150.154/live/jxtv2.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B1%9F%E8%A5%BF%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['河北卫视', 3, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hewshd',
         'http://38.75.136.137:98/gslb/dsdqpub/hewshd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B2%B3%E5%8C%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['河南卫视', 3, 'http://107.150.60.122/live/hawshd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hawshd', 'https://images.weserv.nl/?url=https%3A%2F%2Fraw.githubusercontent.com%2Fzzzz0317%2Fbeijing-unicom-iptv-playlist%2Frefs%2Fheads%2Fmain%2Fimg%2FWeiShi%2FHeNan.png&w=400&h=600&fit=contain&bg=000'],
        ['浙江卫视', 3, 'http://107.150.60.122/live/zjwshd.m3u8',
         'http://192.151.150.154/live/zjwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B5%99%E6%B1%9F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['深圳卫视', 3, 'http://107.150.60.122/live/szwshd.m3u8',
         'http://198.204.228.26/live/szwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B7%B1%E5%9C%B3%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北卫视', 3, 'http://107.150.60.122/live/hbwshd.m3u8',
         'http://198.204.228.26/live/hbwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8C%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北影视', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hbys',
         'http://38.75.136.137:98/gslb/dsdqpub/hbys.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B9%96%E5%8C%97%E5%BD%B1%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北生活', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hbty',
         'http://38.75.136.137:98/gslb/dsdqpub/hbty.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B9%96%E5%8C%97%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['湖北经视', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hbjs',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E6%B9%96%E5%8C%97%E7%BB%8F%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南卫视', 3, 'http://107.150.60.122/live/hnwshd.m3u8',
         'http://192.151.150.154/live/hnwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南国际', 5, 'http://192.151.150.154/live/hngj.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E5%9B%BD%E9%99%85.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南娱乐', 12, 'http://198.204.228.26/live/hnyl.m3u8',
         'http://192.151.150.154/live/hnyl.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E5%A8%B1%E4%B9%90.png&w=400&h=600&fit=contain&bg=000'],
        ['湖南教育', 6, 'http://192.151.150.154/live/hnjy.m3u8',
         'http://198.204.228.26/live/hnjy.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E6%B9%96%E5%8D%97%E6%95%99%E8%82%B2.png&w=400&h=600&fit=contain&bg=000'],
        ['甘肃卫视', 3, 'http://107.150.60.122/live/gswshd.m3u8',
         'http://192.151.150.154/live/gswshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%94%98%E8%82%83%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['生活时尚', 12, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=shsshd',
         'http://38.75.136.137:98/gslb/dsdqpub/shsshd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%94%9F%E6%B4%BB%E6%97%B6%E5%B0%9A.png&w=400&h=600&fit=contain&bg=000'],
        ['电视指南', 1, 'http://198.204.228.26/live/dszn.m3u8',
         'http://192.151.150.154/live/dszn.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%94%B5%E8%A7%86%E6%8C%87%E5%8D%97.png&w=400&h=600&fit=contain&bg=000'],
        ['福建少儿', 8, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjse',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E5%B0%91%E5%84%BF.png&w=400&h=600&fit=contain&bg=000'],
        ['福建新闻', 10, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjxw',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['福建电视剧', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjds',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E7%94%B5%E8%A7%86%E5%89%A7.png&w=400&h=600&fit=contain&bg=000'],
        ['福建综合', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=fjzh',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%A6%8F%E5%BB%BA%E7%BB%BC%E5%90%88.png&w=400&h=600&fit=contain&bg=000'],
        ['第一剧场', 1, 'http://107.150.60.122/live/dyjc.m3u8',
         'http://198.204.228.26/live/dyjc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E7%AC%AC%E4%B8%80%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['第一财经', 6, 'http://38.75.136.137:98/gslb/dsdqpub/dycjhd.m3u8?auth=testpub',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%E7%AC%AC%E4%B8%80%E8%B4%A2%E7%BB%8F.png&w=400&h=600&fit=contain&bg=000'],
        ['老故事', 11, 'http://38.75.136.137:98/gslb/dsdqpub/lgs.m3u8?auth=testpub',
         'http://204.12.221.218:8181/3m1080p/lgs.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%80%81%E6%95%85%E4%BA%8B.png&w=400&h=600&fit=contain&bg=000'],
        ['贵州卫视', 3, 'http://107.150.60.122/live/gzwshd.m3u8',
         'http://192.151.150.154/live/gzwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%B4%B5%E5%B7%9E%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁北方', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnbf',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E5%8C%97%E6%96%B9.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁卫视', 3, 'http://107.150.60.122/live/lnwshd.m3u8',
         'http://198.204.228.26/live/lnwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁影视', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnys',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E5%BD%B1%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁生活', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnsh',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E7%94%9F%E6%B4%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['辽宁都市', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lnds',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E8%BE%BD%E5%AE%81%E9%83%BD%E5%B8%82.png&w=400&h=600&fit=contain&bg=000'],
        ['邵氏动作', 7, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lbssdz',
         'http://38.75.136.137:98/gslb/dsdqpub/lbssdz.m3u8?auth=testpub', ''],
        ['邵氏喜剧', 7, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lbssxj',
         'http://38.75.136.137:98/gslb/dsdqpub/lbssxj.m3u8?auth=testpub', ''],
        ['邵氏武侠', 7, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=lbsswx',
         'http://38.75.136.137:98/gslb/dsdqpub/lbsswx.m3u8?auth=testpub', ''],
        ['邵氏电影', 7, 'http://38.75.136.137:98/gslb/dsdqpub/lbssdy.m3u8?auth=testpub',
         '', ''],
        ['都市剧场', 4, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=dsjchd',
         'http://38.75.136.137:98/gslb/dsdqpub/dsjchd.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%83%BD%E5%B8%82%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['重庆卫视', 3, 'http://107.150.60.122/live/cqwshd.m3u8',
         'http://198.204.228.26/live/cqwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%87%8D%E5%BA%86%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['重庆新闻', 10, 'http://38.75.136.137:98/gslb/dsdqpub/cqxw.m3u8?auth=testpub',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%87%8D%E5%BA%86%E6%96%B0%E9%97%BB.png&w=400&h=600&fit=contain&bg=000'],
        ['重庆汽摩', 5, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=cqqm',
         'http://38.75.136.137:98/gslb/dsdqpub/cqqm.m3u8?auth=testpub', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%87%8D%E5%BA%86%E6%B1%BD%E6%91%A9.png&w=400&h=600&fit=contain&bg=000'],
        ['陈翔六点半', 12, 'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hycxldb',
         '', ''],
        ['陕西卫视', 3, 'http://192.151.150.154/live/snwshd.m3u8',
         'http://107.150.60.122/live/snwshd.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%99%95%E8%A5%BF%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['青海卫视', 3, 'http://107.150.60.122/live/qhws.m3u8',
         'http://198.204.228.26/live/qhws.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%9D%92%E6%B5%B7%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['风云剧场', 1, 'http://192.151.150.154/live/fyjc.m3u8',
         'http://198.204.228.26/live/fyjc.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%A3%8E%E4%BA%91%E5%89%A7%E5%9C%BA.png&w=400&h=600&fit=contain&bg=000'],
        ['风云足球', 1, 'http://198.204.228.26/live/fyzq.m3u8',
         'http://192.151.150.154/live/fyzq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%A3%8E%E4%BA%91%E8%B6%B3%E7%90%83.png&w=400&h=600&fit=contain&bg=000'],
        ['风云音乐', 1, 'http://192.151.150.154/live/fyyy.m3u8',
         'http://107.150.60.122/live/fyyy.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%A3%8E%E4%BA%91%E9%9F%B3%E4%B9%90.png&w=400&h=600&fit=contain&bg=000'],
        ['高尔夫网球', 1, 'http://107.150.60.122/live/gefwq.m3u8',
         'http://198.204.228.26/live/gefwq.m3u8', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%AB%98%E5%B0%94%E5%A4%AB%E7%BD%91%E7%90%83.png&w=400&h=600&fit=contain&bg=000'],
        ['黑龙江卫视', 3, 'http://107.150.60.122/live/hljwshd.m3u8',
         'http://63.141.230.178:82/gslb/zbdq5.m3u8?id=hljwshd', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%E9%BB%91%E9%BE%99%E6%B1%9F%E5%8D%AB%E8%A7%86.png&w=400&h=600&fit=contain&bg=000'],
        ['Eurosport 4K 🇷🇸', 13, 'http://events.waastudios.dpdns.org:8877/ch/3f616e3113fc069882055c45895a0f4a/raw',
         '', 'https://i.postimg.cc/g0trnwSW/Eurosport-4K.png'],
        ['Eleven Sports 1 4K 🇵🇱', 13, 'http://events.waastudios.dpdns.org:8877/ch/79eced5a5e8d767e0feaf6cb96cba00a/raw',
         '', 'https://raw.githubusercontent.com/tv-logo/tv-logos/d32e347bb7c4c640dceec23957802ad9182f58a6/countries/international/eleven-sports-1-int.png'],
        ['V Sport UltraHD【非24小时】🇩🇰', 13, 'http://events.waastudios.dpdns.org:8877/ch/0452863f86a222f3c61b6cbc2cf08dd4/raw',
         '', 'https://i.postimg.cc/QC4VcpmZ/v-sport-ultra.png'],
        ['DIGI 4K 🇷🇴', 13, 'http://events.waastudios.dpdns.org:8877/ch/9ccb19bf327e1b35daf1bc391471defe/master.m3u8',
         '', 'https://i.postimg.cc/mgzRQZNB/DIGI-4K.jpg'],
        ['TravelXP 4K 欧洲台 🇷🇺', 13, 'http://events.waastudios.dpdns.org:8877/ch/0e33e1fff98162b2c078711135fd707c/raw',
         '', 'https://raw.githubusercontent.com/tv-logo/tv-logos/refs/heads/main/countries/india/travelxp-4k-in.png'],
        ['Love Nature 4K 🇨🇦', 13, 'http://events.waastudios.dpdns.org:8877/ch/6392c8408cf7b764278824e573ca2c7f/raw',
         '', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/0d/Love_Nature_logo_%282025%29.svg/3840px-Love_Nature_logo_%282025%29.svg.png?utm_source=en.wikipedia.org&utm_campaign=index&utm_content=thumbnail'],
        ['Stingray Now 4K 🇨🇦', 13, 'http://events.waastudios.dpdns.org:8877/ch/f76c48d5f16b88ebba45ca80827d50e0/raw',
         '', 'https://thumb.wikimedia.org/wikipedia/commons/thumb/0/02/Stingray_Now_4K.svg/3840px-Stingray_Now_4K.svg.png?utm_source=en.wikipedia.org&utm_campaign=index&utm_content=thumbnail'],
        ['Eurosport 1', 14, 'http://events.waastudios.dpdns.org:8877/ch/acdd71c64721b47c9bd50509bcca822e/raw',
         '', 'https://i.postimg.cc/T1yyLxr3/Eurosport1.png'],
        ['Eurosport 2', 14, 'http://events.waastudios.dpdns.org:8877/ch/9f33b6c4806f1106e221328d8aef52f5/raw',
         '', 'https://i.postimg.cc/jC0jD7xM/Eurosport2.png'],
        ['TNT Sports 1 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/149ddddc1ab1638ee4dd7e6b102cdb77/master.m3u8',
         '', 'https://i.postimg.cc/436M6pbc/tnt-sports-1.png'],
        ['TNT Sports 2 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/cebc3076f9bb007d1f6317126828b5e0/raw',
         '', 'https://i.postimg.cc/MG7471bQ/tnt-sports-2.png'],
        ['TNT Sports 3 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/4ba827b4e510a95a90866684570f8a30/raw',
         '', 'https://i.postimg.cc/k5QZQWFt/tnt-sports-3.png'],
        ['TNT Sports 4 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/c7babfb1802fed28f814199324d5edcb/raw',
         '', 'https://i.postimg.cc/QMGwKf5c/tnt-sports-4.png'],
        ['Premier Sports 1 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/3231d8866fc70af1aad6842ae3d49e5a/raw',
         '', 'https://i.postimg.cc/N0N3xM6b/Premier-Sports-1.png'],
        ['Premier Sports 2 🇬🇧', 14, 'http://events.waastudios.dpdns.org:8877/ch/6e7635b70ca9a200f845b6f3e0db8268/raw',
         '', 'https://i.postimg.cc/RFNjpBGq/Premier-Sports-2.png'],
        ['Tennis Channel 2 🇺🇸', 14, 'http://events.waastudios.dpdns.org:8877/ch/a5c6512c93850cfef441fb97a0adf714/raw',
         '', 'https://i.postimg.cc/MTQBwKgy/TC2.jpg'],
        ['CBS Sports Golazo Network 🇺🇸', 14, 'http://events.waastudios.dpdns.org:8877/ch/acffbcfdb4697415a3c3166eb7a3330a/raw',
         '', 'https://i.postimg.cc/28427fB9/Golazo-Network.png'],
        ['beIN Sports 1 🇸🇬', 14, 'http://events.waastudios.dpdns.org:8877/ch/1eb0f28d5e281c926ca6efec957f1d50/master.m3u8',
         '', 'https://i.postimg.cc/4yKHgxtY/638_wbg_c_693ae9bf65.png'],
        ['beIN Sports 2 🇸🇬', 14, 'http://events.waastudios.dpdns.org:8877/ch/7a0b05851181d04269da85beec024feb/master.m3u8',
         '', 'https://i.postimg.cc/sxBGrgSB/639_wbg_c_c934cb40d8.png'],
        ['beIN Sports 3 🇸🇬', 14, 'http://events.waastudios.dpdns.org:8877/ch/cfe43301c980d9b50ac8abd2ac96d5c7/master.m3u8',
         '', 'https://i.postimg.cc/JnYHvkyw/643_wbg_c_5e0adf46dd.png'],
        ['NBC 4 New York', 15, 'http://events.waastudios.dpdns.org:8877/ch/9efa21f8808fe5e5331f6b10e7015f52/master.m3u8',
         '', 'https://i.postimg.cc/9FR0Tywt/WNBC-NY.png'],
        ['NBC 4 Los Angeles', 15, 'http://events.waastudios.dpdns.org:8877/ch/133fdf5a80842fc01b9e79de9c24ba00/master.m3u8',
         '', 'https://i.postimg.cc/MZrXv9HW/WNBC-LA.png'],
        ['NBC Bay Area', 15, 'http://events.waastudios.dpdns.org:8877/ch/326e0cc50aead58a34c5e86472441b96/master.m3u8',
         '', 'https://i.postimg.cc/vm6yPddn/KNTV-BAY.png'],
        ['Telemundo 51 Miami', 15, 'http://events.waastudios.dpdns.org:8877/ch/42585ba120a9584122e07c6f200990b4/master.m3u8',
         '', 'https://i.postimg.cc/QN2qfx3Z/Telemundo-51.png'],
        ['Universo East', 15, 'http://events.waastudios.dpdns.org:8877/ch/7f82c62f0c74fdde749f8acd6087618c/master.m3u8',
         '', 'https://i.postimg.cc/GpbSGhNx/Universo.png'],
        ['NBC Sports Bay Area', 15, 'http://events.waastudios.dpdns.org:8877/ch/81b6cafe79de31526058406f2f1c442d/master.m3u8',
         '', 'https://i.postimg.cc/fLFPgTg4/NBC-Sports-Bay-Area.png'],
        ['NBC Sports Philadelphia', 15, 'http://events.waastudios.dpdns.org:8877/ch/fb38d28d4497dff6f5d49a085c225389/master.m3u8',
         '', 'https://i.postimg.cc/Z5rwFLSb/NBC-Sports-Philadelphia.png'],
        ['NBC Sports Boston', 15, 'http://events.waastudios.dpdns.org:8877/ch/2edc599212fcc48bffe4c87625836fe4/master.m3u8',
         '', 'https://i.postimg.cc/rp17skmY/NBC-Sports-Boston.png'],
        ['NBC Sports California', 15, 'http://events.waastudios.dpdns.org:8877/ch/fc5ce94ba3589c50ec40c5dc338e0c76/master.m3u8',
         '', 'https://i.postimg.cc/jjcvBdCt/NBC-Sports-California.png'],
        ['CGTN英语', 10, 'https://english-livebkali.cgtn.com/live/encgtn_0.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN纪录', 10, 'https://english-livebkali.cgtn.com/live/doccgtn_0.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTNDOC.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN西语', 10, 'https://0472.org/hls/cgtnx.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E8%25A5%25BF%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN法语', 10, 'https://0472.org/hls/cgtnf.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E6%25B3%2595%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN阿语', 10, 'https://0472.org/hls/cgtna.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E9%2598%25BF%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['CGTN俄语', 10, 'https://0472.org/hls/cgtne.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2FCGTN%25E4%25BF%2584%25E8%25AF%25AD.png&w=400&h=600&fit=contain&bg=000'],
        ['苏州4K', 2, 'https://tylive.kan0512.com/norecord/csztv4k_4k.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Fgcore.jsdelivr.net%2Fgh%2Ftaksssss%2Ftv%2Ficon%2F%25E8%258B%258F%25E5%25B7%259E4K.png&w=400&h=600&fit=contain&bg=000'],
        ['河北4K', 2, 'https://event.pull.hebtv.com:443/live/live101.m3u8',
         '', 'https://images.weserv.nl/?url=https%3A%2F%2Flive.fanmingming.cn%2Ftv%2F%25E6%25B2%25B3%25E5%258C%2597%25E5%258D%25AB%25E8%25A7%2586.png&w=400&h=600&fit=contain&bg=000'],
    ]
    FEEDS = [
        {"id": 'feed_cctv', "name": '🔥 央视高清·全频道连刷', "c": 0,
         "svg": ('央视综合连刷', 'CCTV · 央视全频道自动切台', '#ff0844', '#ffb199')},
        {"id": 'feed_satellite', "name": '✨ 全国卫视·高分频道连刷', "c": 3,
         "svg": ('全国卫视连刷', '卫视高清 · 精彩连播自动切台', '#6a11cb', '#2575fc')},
        {"id": 'feed_sports_4k', "name": '⚽ 体育电竞·4K海外赛事连刷', "c": 13,
         "svg": ('4K赛事连刷', '海外体育 · 4K超高清秒开切台', '#13547a', '#80d0c7')},
    ]
    UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

    def __init__(self):
        super(Spider, self).__init__()
        self.siteName = "直播电视"
        self.siteUrl = "https://live.fanmingming.cn"
        self.brandName = "蝴蝶影视"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self.options = {}
        self._by_name = {}
        for ch in self.CHANNELS:
            self._by_name[ch[0]] = ch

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

    def _by_cat(self, ci):
        rows = [ch for ch in self.CHANNELS if ch[1] == ci]
        rows.sort(key=functools.cmp_to_key(lambda a, b: nat_cmp(a[0], b[0])))
        return rows

    def _svg_cover(self, title, sub, c1, c2):
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="600" height="340" viewBox="0 0 600 340">'
               '<defs>'
               '<linearGradient id="g" x1="0%" y1="0%" x2="100%" y2="100%">'
               '<stop offset="0%" stop-color="' + c1 + '" />'
               '<stop offset="100%" stop-color="' + c2 + '" />'
               '</linearGradient>'
               '</defs>'
               '<rect width="100%" height="100%" fill="url(#g)" />'
               '<circle cx="300" cy="130" r="46" fill="rgba(255,255,255,0.18)" />'
               '<polygon points="288,110 322,130 288,150" fill="#ffffff" />'
               '<text x="50%" y="225" font-family="-apple-system,BlinkMacSystemFont,PingFang SC,sans-serif" font-size="28" font-weight="bold" fill="#ffffff" text-anchor="middle">' + title + '</text>'
               '<text x="50%" y="265" font-family="-apple-system,BlinkMacSystemFont,PingFang SC,sans-serif" font-size="16" fill="rgba(255,255,255,0.85)" text-anchor="middle">' + sub + '</text>'
               '</svg>')
        return "data:image/svg+xml;utf8," + urllib.parse.quote(svg, safe="-_.!~*'()")

    def _feed_poster(self, feed):
        subs = self._by_cat(feed["c"])
        if subs and subs[0][4]:
            return subs[0][4]
        svg = feed["svg"]
        return self._svg_cover(svg[0], svg[1], svg[2], svg[3])

    def _feed_cards(self):
        cards = []
        for feed in self.FEEDS:
            cards.append({
                "vod_id": feed["id"],
                "vod_name": feed["name"],
                "vod_pic": self._feed_poster(feed),
                "vod_remarks": format_remarks(self.brandName, "自动切台"),
                "style": {"type": "rect", "ratio": 1.78}
            })
        return cards

    def _channel_card(self, ch):
        return {
            "vod_id": ch[0],
            "vod_name": ch[0],
            "vod_pic": ch[4],
            "vod_remarks": format_remarks(self.brandName, "直播中"),
            "style": {"type": "rect", "ratio": 1.78}
        }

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

    def _rows_result(self, rows, page):
        total = len(rows)
        if not total:
            return self._empty(page)
        pagecount = -(-total // PAGE_SIZE)
        if page > pagecount:
            return self._empty(page)
        start = (page - 1) * PAGE_SIZE
        cards = [self._channel_card(ch) for ch in rows[start:start + PAGE_SIZE]]
        return {"list": cards, "page": page, "pagecount": pagecount, "limit": PAGE_SIZE, "total": total}

    def homeContent(self, filter):
        classes = [{"type_id": "continuous_feed", "type_name": "📺 连刷模式"}]
        for i, name in enumerate(self.CATS):
            classes.append({"type_id": "c" + str(i), "type_name": name})
        return {"class": classes}

    def homeVideoContent(self):
        return {"list": self._feed_cards()}

    def categoryContent(self, tid, pg, filter, extend):
        page = self._page_num(pg)
        tid = str(tid or "")
        if tid == "continuous_feed":
            if page > 1:
                return self._empty(page)
            cards = self._feed_cards()
            return {"list": cards, "page": 1, "pagecount": 1, "limit": PAGE_SIZE, "total": len(cards)}
        ci = -1
        if tid.startswith("c"):
            try:
                ci = int(tid[1:])
            except Exception:
                ci = -1
        if ci < 0 or ci >= len(self.CATS):
            return self._empty(page)
        return self._rows_result(self._by_cat(ci), page)

    def searchContent(self, key, quick, pg="1"):
        page = self._page_num(pg)
        keyword = str(key or "").strip()
        if not keyword:
            return self._empty(page)
        lowered = keyword.lower()
        hits = [ch for ch in self.CHANNELS if lowered in ch[0].lower()]
        hits.sort(key=functools.cmp_to_key(lambda a, b: nat_cmp(a[0], b[0])))
        return self._rows_result(hits, page)

    def _brand_block(self):
        rule = ""
        for _ in range(28):
            rule += "━"
        return [
            "🦋 蝴蝶影视交流群: @tvshare23",
            "当前主站: %s" % self.siteUrl,
            rule
        ]

    def _clean_element(self, text):
        cleaned = _fold(text).replace("导演", "导·演")
        if _COUNT_RE.search(cleaned):
            return ""
        return cleaned

    def _structured_body(self, elements):
        parts = []
        for element in elements:
            cleaned = self._clean_element(element)
            if cleaned:
                parts.append(cleaned)
        line = " · ".join(parts)
        while line and _summary_banned(line):
            segments = line.split(" · ")
            kept = [seg for seg in segments if not _summary_banned(seg)]
            if len(kept) == len(segments):
                kept = segments[:-1]
            line = " · ".join(kept)
        return line

    def _intro_body(self, intro):
        lines = []
        for raw_line in str(intro or "").splitlines():
            line = _fold(raw_line)
            if not line:
                continue
            if "导演" in line:
                continue
            if _COUNT_RE.search(line):
                continue
            lines.append(line)
        joined = _fold(" ".join(lines))
        if joined and not _summary_banned(joined):
            return joined
        return ""

    def _build_content(self, intro, elements):
        body = self._intro_body(intro)
        if not body:
            body = self._structured_body(elements)
        lines = self._brand_block()
        if body:
            lines.append(body)
        return "\n".join(lines)

    def _ep(self, name, value):
        clean_name = str(name).replace("$", "").replace("#", "").strip()
        return "%s$%s" % (clean_name, value)

    def _detail(self, video_id):
        vid = str(video_id or "")
        if not vid:
            raise ValueError("empty video id")
        feed = None
        for candidate in self.FEEDS:
            if candidate["id"] == vid:
                feed = candidate
                break
        if vid.startswith("feed_") or feed is not None:
            if feed is None:
                raise ValueError("未找到该连刷频道")
            subs = self._by_cat(feed["c"])
            if not subs:
                raise RuntimeError("该连刷频道暂无在线频道")
            eps = []
            for i, ch in enumerate(subs):
                eps.append(self._ep("%s. %s" % (i + 1, ch[0]), ch[0]))
            poster = subs[0][4] if subs[0][4] else self._feed_poster(feed)
            elements = [
                "标题：%s" % feed["name"],
                "分类：%s" % self.CATS[feed["c"]],
                "片源：🦋 连续切台专线",
                "编号：%s" % feed["id"]
            ]
            vod = {
                "vod_id": feed["id"],
                "vod_name": feed["name"],
                "vod_pic": poster,
                "vod_bg": poster,
                "vod_background": poster,
                "vod_banner": poster,
                "vod_actor": self.brandActor,
                "vod_director": self.brandDirector,
                "vod_remarks": format_remarks(self.brandName, "自动切台"),
                "vod_content": self._build_content("", elements),
                "vod_play_from": "🦋 连续切台专线",
                "vod_play_url": "#".join(eps),
                "type_name": "电视直播",
                "vod_tag": "电视直播"
            }
            return {"list": [vod]}
        cur = self._by_name.get(vid)
        if cur is None:
            raise ValueError("未找到该频道")
        cat_name = self.CATS[cur[1]]
        sibs = self._by_cat(cur[1])
        idx = 0
        for j, sib in enumerate(sibs):
            if sib[0] == cur[0]:
                idx = j
                break
        ordered = sibs[idx:] + sibs[:idx]
        play_from = ["🦋 蝴蝶首选·" + cat_name]
        play_url = ["#".join(self._ep(ch[0], ch[0]) for ch in ordered)]
        bak = [ch for ch in ordered if ch[3]]
        if bak:
            play_from.append("🦋 备用高速线路")
            play_url.append("#".join(self._ep("%s (备线)" % ch[0], "bak:%s" % ch[0]) for ch in bak))
        elements = [
            "标题：%s" % cur[0],
            "分类：%s" % cat_name,
            "片源：%s" % play_from[0],
            "编号：%s" % cur[0]
        ]
        vod = {
            "vod_id": cur[0],
            "vod_name": cur[0],
            "vod_pic": cur[4],
            "vod_bg": cur[4],
            "vod_background": cur[4],
            "vod_banner": cur[4],
            "vod_actor": self.brandActor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks(self.brandName, "正在播出"),
            "vod_content": self._build_content("", elements),
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
            "type_name": cat_name,
            "vod_tag": cat_name
        }
        return {"list": [vod]}

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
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

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        text = str(id or "")
        use_bak = False
        name = text
        if text.startswith("bak:"):
            use_bak = True
            name = text[4:]
        cur = self._by_name.get(name)
        if cur is None:
            return {"parse": 0, "url": "", "msg": "未找到该频道"}
        url = (cur[3] or cur[2]) if use_bak else cur[2]
        if not url:
            return {"parse": 0, "url": "", "msg": "该频道暂无可用线路"}
        result = {"parse": 0, "url": url, "header": {"User-Agent": self.UA}}
        path = urlsplit(url).path.lower()
        if not path.endswith((".m3u8", ".mp4", ".flv", ".ts")):
            result["format"] = "hls"
        return result

    def action(self, action):
        return {"msg": "ok"}

    def liveContent(self, url=""):
        return ""

    def proxy(self, params):
        return [404, "text/plain; charset=utf-8", "Proxy not configured"]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
