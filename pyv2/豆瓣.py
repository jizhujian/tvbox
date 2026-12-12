# 豆瓣 FongMi 爬虫 v1.0.1（Rio，2026-12-07）
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
import json
import re
import urllib.parse

TIMEOUT_MS = 8000
PAGE_SIZE = 20
PLACEHOLDER_PIC = "https://raw.githubusercontent.com/GodLike631/Shadow-Rocket/main/icons/douban_placeholder.png"

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass


def format_remarks(brand="蝴蝶影视", meta=""):
    clean_meta = str(meta or "").strip()
    clean_meta = re.sub(r"[\r\n\t]+", " ", clean_meta).strip()
    if clean_meta:
        return "%s | %s" % (brand, clean_meta)
    return brand


class Spider(BaseSpider):
    def __init__(self):
        super(Spider, self).__init__()
        self.siteUrl = "https://m.douban.com"
        self.apiBase = "https://m.douban.com/rexxar/api/v2"
        self.bid = "xK9mP2qR7wZ"
        self.tgGroup = "https://t.me/tvshare23"
        self.brandActor = "🦋 TG群: @tvshare23"
        self.brandDirector = "🦋 蝴蝶影视"
        self._ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
        self.options = {}

    def init(self, extend=""):
        if isinstance(extend, dict):
            self.options = extend
        elif extend:
            try:
                parsed = json.loads(extend)
            except Exception:
                parsed = None
            if isinstance(parsed, dict):
                self.options = parsed
            elif str(extend).strip().startswith("http"):
                self.options = {
                    "host": str(extend).strip()
                }
        host = str(self.options.get("host") or "").strip()
        if host.startswith("http"):
            self.siteUrl = host.rstrip("/")
            self.apiBase = self.siteUrl + "/rexxar/api/v2"
        return None

    def isVideoFormat(self, url):
        return False

    def manualVideoCheck(self):
        return False

    def destroy(self):
        self.options = {}
        return None

    def _headers(self):
        return {
            "User-Agent": self._ua,
            "Cookie": "bid=" + self.bid,
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            "Referer": self.siteUrl + "/",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive"
        }

    def _get_json(self, url):
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, {
                    "headers": self._headers(),
                    "timeout": TIMEOUT_MS
                })
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                raise RuntimeError("豆瓣接口请求失败：" + last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError("豆瓣接口请求失败：" + last_err)
            code = resp.get("code", 0)
            if code in (403, 429, 451) and attempt == 0:
                continue
            if not 200 <= code < 300:
                raise RuntimeError("豆瓣接口 HTTP %s" % code)
            text = resp.get("content", "")
            if isinstance(text, bytes):
                text = text.decode("utf-8", errors="ignore")
            try:
                data = json.loads(text)
            except Exception:
                raise RuntimeError("豆瓣接口返回非 JSON 数据")
            if not isinstance(data, dict):
                raise RuntimeError("豆瓣接口返回结构异常")
            if data.get("code"):
                raise RuntimeError("豆瓣接口错误 %s：%s" % (data.get("code"), data.get("localized_message") or data.get("msg") or ""))
            return data
        raise RuntimeError("豆瓣接口请求失败：" + last_err)

    def _get_detail(self, kind, sid):
        url = "%s/%s/%s?for_mobile=1&ck=%s" % (self.apiBase, kind, sid, self.bid)
        last_err = ""
        for attempt in range(2):
            try:
                resp = self.net.req(url, {
                    "headers": self._headers(),
                    "timeout": TIMEOUT_MS
                })
            except Exception as e:
                last_err = str(e)
                if attempt == 0:
                    continue
                raise RuntimeError("豆瓣详情请求失败：" + last_err)
            if resp.get("error"):
                last_err = str(resp.get("error"))
                if attempt == 0:
                    continue
                raise RuntimeError("豆瓣详情请求失败：" + last_err)
            code = resp.get("code", 0)
            if code == 404:
                return None
            if code in (403, 429, 451) and attempt == 0:
                continue
            if not 200 <= code < 300:
                raise RuntimeError("豆瓣详情 HTTP %s" % code)
            text = resp.get("content", "")
            if isinstance(text, bytes):
                text = text.decode("utf-8", errors="ignore")
            try:
                data = json.loads(text)
            except Exception:
                raise RuntimeError("豆瓣详情返回非 JSON 数据")
            if not isinstance(data, dict):
                raise RuntimeError("豆瓣详情返回结构异常")
            if data.get("code"):
                if data.get("code") == 404:
                    return None
                raise RuntimeError("豆瓣详情错误 %s" % data.get("code"))
            return data
        raise RuntimeError("豆瓣详情请求失败：" + last_err)

    def _pic_of(self, item):
        pic = item.get("pic") or {}
        if isinstance(pic, dict):
            if pic.get("large"):
                return pic.get("large")
            if pic.get("normal"):
                return pic.get("normal")
        cover = item.get("cover") or {}
        if isinstance(cover, dict) and cover.get("url"):
            return cover.get("url")
        if item.get("cover_url"):
            return item.get("cover_url")
        return ""

    def _proxy_pic(self, url):
        if not url:
            return ""
        return self.proxyUrl({
            "type": "img",
            "url": url
        })

    def _rating_text(self, rating):
        if isinstance(rating, dict) and rating.get("value"):
            return "豆瓣 %s" % rating.get("value")
        return ""

    def _year_of(self, item):
        year = str(item.get("year") or "").strip()
        if year:
            return year
        sub = str(item.get("card_subtitle") or item.get("info") or "")
        m = re.search(r"(19|20)\d{2}", sub)
        return m.group(0) if m else ""

    def _area_of(self, item):
        sub = str(item.get("card_subtitle") or "")
        parts = [p.strip() for p in sub.split("/") if p.strip()]
        if len(parts) >= 2 and re.match(r"^(19|20)\d{2}$", parts[0]):
            return parts[1]
        if len(parts) >= 2:
            return parts[0]
        return ""

    def _clean_name(self, name):
        text = str(name or "")
        text = text.replace("$", "").replace("#", "")
        text = re.sub(r"[\r\n\t]+", " ", text).strip()
        return text

    def _to_vod(self, item):
        pic_url = self._pic_of(item)
        if not pic_url:
            return None
        year = self._year_of(item)
        meta_parts = []
        rating = self._rating_text(item.get("rating"))
        if rating:
            meta_parts.append(rating)
        if year:
            meta_parts.append(year)
        return {
            "vod_id": str(item.get("id") or ""),
            "vod_name": str(item.get("title") or ""),
            "vod_pic": self._proxy_pic(pic_url),
            "vod_remarks": format_remarks("蝴蝶影视", " ".join(meta_parts)),
            "vod_year": year,
            "vod_area": self._area_of(item),
            "style": {
                "type": "rect",
                "ratio": 0.67
            }
        }

    def _collection(self, cid, pg):
        start = (pg - 1) * PAGE_SIZE
        vods = []
        total = None
        for _round in range(4):
            url = "%s/subject_collection/%s/items?start=%d&count=%d&ck=%s" % (self.apiBase, cid, start, PAGE_SIZE, self.bid)
            data = self._get_json(url)
            items = data.get("subject_collection_items") or []
            total = data.get("total")
            if not items:
                break
            for item in items:
                if isinstance(item, dict) and item.get("id"):
                    vod = self._to_vod(item)
                    if vod:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                        vods.append(vod)
            start += PAGE_SIZE
            if len(vods) >= PAGE_SIZE:
                break
            if isinstance(total, int) and start >= total:
                break
        return vods, total

    def _recommend(self, kind, pg, extend):
        start = (pg - 1) * PAGE_SIZE
        ex = extend if isinstance(extend, dict) else {}
        sort = str(ex.get("sort") or "T").strip()
        tags = []
        for key in ("genre", "area", "year"):
            value = str(ex.get(key) or "").strip()
            if value:
                tags.append(value)
        vods = []
        exhausted = False
        for _round in range(4):
            params = {
                "start": start,
                "count": PAGE_SIZE,
                "ck": self.bid
            }
            if sort in ("T", "U", "R", "S"):
                params["sort"] = sort
            if tags:
                params["tags"] = ",".join(tags)
            url = "%s/%s/recommend?%s" % (self.apiBase, kind, urllib.parse.urlencode(params))
            data = self._get_json(url)
            items = data.get("items") or []
            if not items:
                exhausted = True
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                if item.get("list_type"):
                    continue
                if item.get("type") not in ("movie", "tv"):
                    continue
                if not item.get("id") or not item.get("title"):
                    continue
                vod = self._to_vod(item)
                if vod:
                    vods.append(vod)
            start += PAGE_SIZE
            if len(vods) >= PAGE_SIZE:
                break
        return vods, exhausted

    def _sort_group(self, kind):
        r_text = "首播时间" if kind == "tv" else "首映时间"
        return {
            "key": "sort",
            "name": "排序",
            "init": "T",
            "value": [
                {
                    "n": "综合排序",
                    "v": "T"
                },
                {
                    "n": "近期热度",
                    "v": "U"
                },
                {
                    "n": r_text,
                    "v": "R"
                },
                {
                    "n": "高分优先",
                    "v": "S"
                }
            ]
        }

    def _tag_group(self, key, name, values):
        group_values = [
            {
                "n": "全部",
                "v": ""
            }
        ]
        for value in values:
            group_values.append({
                "n": value,
                "v": value
            })
        return {
            "key": key,
            "name": name,
            "init": "",
            "value": group_values
        }

    def _filters_for(self, tid):
        years = [
            "2020年代",
            "2026",
            "2025",
            "2024",
            "2023",
            "2022",
            "2021",
            "2020",
            "2019",
            "2010年代",
            "2000年代",
            "90年代",
            "80年代",
            "70年代",
            "60年代",
            "更早"
        ]
        if tid == "rec_movie":
            return [
                self._sort_group("movie"),
                self._tag_group("genre", "类型", [
                    "喜剧",
                    "爱情",
                    "动作",
                    "科幻",
                    "动画",
                    "悬疑",
                    "犯罪",
                    "惊悚",
                    "冒险",
                    "音乐",
                    "历史",
                    "奇幻",
                    "恐怖",
                    "战争",
                    "传记",
                    "歌舞",
                    "武侠",
                    "灾难",
                    "西部",
                    "纪录片",
                    "短片"
                ]),
                self._tag_group("area", "地区", [
                    "华语",
                    "欧美",
                    "韩国",
                    "日本",
                    "中国大陆",
                    "美国",
                    "中国香港",
                    "中国台湾",
                    "英国",
                    "法国",
                    "德国",
                    "意大利",
                    "西班牙",
                    "印度",
                    "泰国",
                    "俄罗斯",
                    "加拿大",
                    "澳大利亚",
                    "爱尔兰",
                    "瑞典",
                    "巴西",
                    "丹麦"
                ]),
                self._tag_group("year", "年代", years)
            ]
        if tid == "rec_tv":
            return [
                self._sort_group("tv"),
                self._tag_group("genre", "类型", [
                    "电视剧",
                    "综艺"
                ]),
                self._tag_group("area", "地区", [
                    "华语",
                    "欧美",
                    "国外",
                    "韩国",
                    "日本",
                    "中国大陆",
                    "中国香港",
                    "美国",
                    "英国",
                    "泰国",
                    "中国台湾",
                    "意大利",
                    "法国",
                    "德国",
                    "西班牙",
                    "俄罗斯",
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
                    "瑞典",
                    "巴西",
                    "丹麦",
                    "印度",
                    "加拿大",
                    "爱尔兰",
                    "澳大利亚"
                ]),
                self._tag_group("year", "年代", years)
            ]
        return []

    def homeContent(self, filter):
        classes = [
            {
                "type_id": "movie_hot_gaia",
                "type_name": "热门电影"
            },
            {
                "type_id": "rec_movie",
                "type_name": "电影推荐"
            },
            {
                "type_id": "rec_tv",
                "type_name": "电视剧"
            },
            {
                "type_id": "movie_top250",
                "type_name": "电影Top250"
            },
            {
                "type_id": "tv_chinese_best_weekly",
                "type_name": "华语口碑剧集榜"
            }
        ]
        result = {
            "class": classes
        }
        if filter:
            filters = {}
            for cls in classes:
                groups = self._filters_for(cls["type_id"])
                if groups:
                    filters[cls["type_id"]] = groups
            result["filters"] = filters
        return result

    def homeVideoContent(self):
        vods, _total = self._collection("subject_real_time_hotest", 1)
        return {
            "list": vods
        }

    def categoryContent(self, tid, pg, filter, extend):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        tid = str(tid or "")
        if tid == "rec_movie" or tid == "rec_tv":
            kind = "movie" if tid == "rec_movie" else "tv"
            vods, exhausted = self._recommend(kind, page, extend)
            if not vods:
                return {
                    "list": [],
                    "page": page,
                    "pagecount": 1,
                    "limit": PAGE_SIZE,
                    "total": 0
                }
            return {
                "list": vods,
                "page": page,
                "pagecount": page if exhausted else page + 1,
                "limit": PAGE_SIZE
            }
        vods, total = self._collection(tid, page)
        if not vods:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0
            }
        if isinstance(total, int) and total > 0:
            pagecount = (total + PAGE_SIZE - 1) // PAGE_SIZE
            return {
                "list": vods,
                "page": page,
                "pagecount": pagecount,
                "limit": PAGE_SIZE,
                "total": total
            }
        return {
            "list": vods,
            "page": page,
            "pagecount": page + 1 if len(vods) >= PAGE_SIZE else page,
            "limit": PAGE_SIZE
        }

    def _related(self, kind, sid):
        url = "%s/%s/%s/related_items?ck=%s" % (self.apiBase, kind, sid, self.bid)
        data = self._get_json(url)
        subjects = data.get("subjects") or []
        related = []
        for item in subjects:
            if isinstance(item, dict) and item.get("id") and item.get("title"):
                related.append(item)
        return related

    def _detail(self, video_id):
        sid = str(video_id or "").strip()
        if not sid:
            raise RuntimeError("缺少影片标识")
        data = self._get_detail("movie", sid)
        kind = "movie"
        if not data:
            data = self._get_detail("tv", sid)
            kind = "tv"
        if not data or not data.get("id"):
            raise RuntimeError("未找到该影片：" + sid)
        title = str(data.get("title") or "")
        year = self._clean_name(str(data.get("year") or ""))
        clean_title = self._clean_name(title)
        push = "push://" + clean_title
        is_tv = bool(data.get("is_tv"))
        episodes = []
        if is_tv:
            last_ep = data.get("last_episode_number")
            ep_count = data.get("episodes_count")
            try:
                last_ep = int(last_ep)
            except Exception:
                last_ep = 0
            try:
                ep_count = int(ep_count)
            except Exception:
                ep_count = 0
            n = last_ep if last_ep > 0 else ep_count
            if n > 0:
                for i in range(1, n + 1):
                    episodes.append("第%d集$%s" % (i, push))
        if not episodes:
            episodes.append("正片$%s" % push)
        related = self._related(kind, sid)
        play_from = "蝴蝶专线"
        play_url = "#".join(episodes)
        brand_lines = [
            "🦋 蝴蝶影视官方交流群：@tvshare23",
            "当前主站：" + self.siteUrl,
            "━" * 28,
            "━" * 7
        ]
        intro = str(data.get("intro") or "").strip()
        body = ""
        if intro:
            segments = re.split(r"(?<=[。；;\n])", intro)
            kept = [seg for seg in segments if "导演" not in seg]
            body = "".join(kept).strip()
        if body:
            vod_content = "\n".join(brand_lines) + "\n" + body
            if related:
                names = []
                for item in related[:6]:
                    name = self._clean_name(item.get("title"))
                    if name:
                        names.append(name)
                if names:
                    vod_content = vod_content + "\n相关推荐：" + "、".join(names)
        else:
            genres = data.get("genres") or []
            safe_title = "".join([seg for seg in re.split(r"(?<=[。；;\n])", title) if "导演" not in seg]).strip()
            lines = [
                "标题：" + (safe_title or "未知"),
                "分类：" + " ".join([str(g) for g in genres]),
                "片源：蝴蝶专线",
                "编号：" + sid
            ]
            if related:
                names = []
                for item in related[:6]:
                    name = self._clean_name(item.get("title"))
                    if name:
                        names.append(name)
                if names:
                    lines.append("相关推荐：" + "、".join(names))
            vod_content = "\n".join(brand_lines) + "\n" + "\n".join(lines)
        actors = []
        for actor in data.get("actors") or []:
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            if isinstance(actor, dict) and actor.get("name"):
                actors.append(str(actor.get("name")))
        if actors:
            vod_actor = " ".join(actors) + " " + self.brandActor
        else:
            vod_actor = self.brandActor
        pic = self._proxy_pic(self._pic_of(data))
        if not pic:
            pic = PLACEHOLDER_PIC
        rating = self._rating_text(data.get("rating"))
        countries = data.get("countries") or []
        vod = {
            "vod_id": str(data.get("id") or sid),
            "vod_name": title,
            "vod_pic": pic,
            "vod_bg": pic,
            "vod_background": pic,
            "vod_banner": pic,
            "vod_actor": vod_actor,
            "vod_director": self.brandDirector,
            "vod_remarks": format_remarks("蝴蝶影视", rating),
            "vod_year": year,
            "vod_area": " ".join([str(c) for c in countries]),
            "vod_content": vod_content,
            "vod_play_from": play_from,
            "vod_play_url": play_url,
            "style": {
                "type": "rect",
                "ratio": 0.67
            }
        }
        return {
            "list": [
                vod
            ]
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
            merged.extend(response["list"])
        return {
            "list": merged
        }

    def playerContent(self, flag, id, vipFlags):
        if not isinstance(vipFlags, list):
            vipFlags = []
        url = str(id or "").strip()
        if not url:
            return {
                "parse": 0,
                "url": "",
                "msg": "缺少播放标识"
            }
        if url.startswith("push://"):
            return {
                "parse": 0,
                "url": url
            }
        return {
            "parse": 0,
            "url": "",
            "msg": "不支持的播放标识"
        }

    def searchContent(self, key, quick, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        if page < 1:
            page = 1
        keyword = str(key or "").strip()
        if not keyword:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0
            }
        start = (page - 1) * PAGE_SIZE
        vods = []
        has_more = False
        for _round in range(5):
            url = "%s/search/subjects?q=%s&start=%d&count=%d&ck=%s" % (
                self.apiBase,
                urllib.parse.quote(keyword),
                start,
                PAGE_SIZE,
                self.bid
            )
            data = self._get_json(url)
            subjects = data.get("subjects") or {}
            items = subjects.get("items") or []
            has_more = bool(subjects.get("show_more_subjects"))
            if not items:
                has_more = False
                break
            for item in items:
                if not isinstance(item, dict):
                    continue
                if item.get("target_type") not in ("movie", "tv"):
                    continue
                target = item.get("target") or {}
                if not isinstance(target, dict):
                    continue
                vod_id = str(target.get("id") or item.get("target_id") or "")
                if not vod_id:
                    continue
                pic_url = self._pic_of(target)
                if not pic_url:
                    continue
                year = self._year_of(target)
                meta_parts = []
                rating = self._rating_text(target.get("rating"))
                if rating:
                    meta_parts.append(rating)
                if year:
                    meta_parts.append(year)
                vods.append({
                    "vod_id": vod_id,
                    "vod_name": str(target.get("title") or ""),
                    "vod_pic": self._proxy_pic(pic_url),
                    "vod_remarks": format_remarks("蝴蝶影视", " ".join(meta_parts)),
                    "vod_year": year,
                    "vod_area": self._area_of(target),
                    "style": {
                        "type": "rect",
                        "ratio": 0.67
                    }
                })
            start += PAGE_SIZE
            if len(vods) >= PAGE_SIZE or not has_more:
                break
        if not vods:
            return {
                "list": [],
                "page": page,
                "pagecount": 1,
                "limit": PAGE_SIZE,
                "total": 0
            }
        return {
            "list": vods,
            "page": page,
            "pagecount": page + 1 if has_more else page,
            "limit": PAGE_SIZE
        }

    def _mime_of(self, raw):
        if raw.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if raw.startswith(b"\x89PNG"):
            return "image/png"
        if raw.startswith(b"GIF8"):
            return "image/gif"
        if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
            return "image/webp"
        return ""

    def proxy(self, params):
        if not isinstance(params, dict):
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
            params = {}
        url = str(params.get("url", "") or "").strip()
        if not url.startswith("http"):
            return [
                400,
                "text/plain",
                b"bad url"
            ]
        resp = None
        for attempt in range(2):
            try:
                resp = self.net.req(url, {
                    "headers": {
                        "User-Agent": self._ua,
                        "Referer": self.siteUrl + "/",
                        "Accept": "*/*"
                    },
                    "timeout": TIMEOUT_MS,
                    "buffer": 3
                })
            except Exception:
                resp = None
                if attempt == 0:
                    continue
                return [
                    502,
                    "text/plain",
                    b"proxy fetch failed"
                ]
            if resp.get("error"):
                if attempt == 0:
                    continue
                return [
                    502,
                    "text/plain",
                    b"proxy fetch failed"
                ]
            if resp.get("code", 0) in (403, 429, 451) and attempt == 0:
                continue
            break
        code = resp.get("code", 0)
        if not 200 <= code < 300:
            return [
                502,
                "text/plain",
                b"proxy upstream error"
            ]
        raw = resp.get("content", b"")
        if isinstance(raw, str):
            raw = raw.encode("utf-8")
        if len(raw) > 20 * 1024 * 1024:
            return [
                502,
                "text/plain",
                b"body over 20MiB"
            ]
        mime = self._mime_of(raw)
        if mime:
            return [
                200,
                mime,
                raw
            ]
        return [
            502,
            "text/plain",
            b"bad image magic"
        ]

# --- System Signature ---
#‍​​‌‌‌​​​​​‌‌​‌‌‌​​‌‌​‌​​​​‌‌​​​‌​​‌‌‌​​‌​​‌‌‌​​​​​‌‌​‌​​​​‌‌​​‌​​​‌‌‌​​​​​‌‌​​‌​‍
