# -*- coding: utf-8 -*-
"""影视大全 yingyy.com - Hawk/TVBox Python source
网页取证型源；播放页直接提取站点 player_aaaa.url。
"""
import json, re, base64, html as htmlmod, urllib.parse, urllib.request
try:
    from base.spider import Spider
except Exception:
    class Spider:
        def fetch(self, url, headers=None): raise NotImplementedError

BASE = 'https://www.yingyy.com'
UA = 'Mozilla/5.0 (Linux; Android 10) AppleWebKit/537.36 Chrome/120 Safari/537.36'
CLASSES = [('电影','dy'),('电视剧','dsj'),('动漫','dm')]

def _text(v):
    if v is None: return ''
    if isinstance(v, bytes): return v.decode('utf-8','ignore')
    if isinstance(v, str): return v
    if isinstance(v, dict): return _text(v.get('content', v.get('text', v.get('body', ''))))
    t = getattr(v, 'text', None)
    if t is not None: return _text(t() if callable(t) else t)
    if hasattr(v, 'read'): return _text(v.read())
    return ''

def _clean(s):
    return re.sub(r'\s+|&nbsp;|<[^>]+>', ' ', s or '').strip()

def _abs(u): return urllib.parse.urljoin(BASE, u or '')

class Spider(Spider):
    def getName(self): return '影视大全'
    def init(self, extend=''):
        self.extend = {}
        if isinstance(extend, dict): self.extend = extend
        elif extend:
            try: self.extend = json.loads(extend) if isinstance(extend, str) else {}
            except Exception: self.extend = {}
        self.headers = {'User-Agent': UA, 'Referer': BASE + '/'}
        extra = self.extend.get('headers', {}) if isinstance(self.extend, dict) else {}
        if isinstance(extra, dict): self.headers.update(extra)
        return None

    def _load_page(self, url):
        if not hasattr(self, 'headers'): self.init()
        # Hawk fetch 不接受 timeout；兼容 Response/dict/str/bytes 四种结果。
        try:
            try: r = self.fetch(url, self.headers)
            except TypeError: r = self.fetch(url)
            body = _text(r)
            if body: return body
        except Exception:
            pass
        try:
            body=_text(self.net.req(url, {'headers':self.headers, 'timeout':15}))
            if body: return body
        except Exception:
            pass
        try:
            import requests
            r = requests.get(url, headers=self.headers, timeout=15)
            r.raise_for_status()
            return r.text
        except Exception:
            pass
        req = urllib.request.Request(url, headers=self.headers)
        with urllib.request.urlopen(req, timeout=20) as r: return r.read().decode('utf-8','ignore')

    def homeContent(self, filter=False):
        return {'class': [{'type_name': n, 'type_id': i} for n,i in CLASSES]}

    def homeVideoContent(self):
        return self._cards(self._load_page(BASE + '/'))

    def _cards(self, html):
        out=[]
        # 卡片链接紧邻 title/data-original，适配懒加载封面。
        pat=r'<a[^>]+href=["\'](/filmdetail/[^"\']+)["\'][^>]*title=["\']([^"\']*)["\'][^>]*?(?:data-original|src)=["\']([^"\']*)'
        for idx,m in enumerate(re.finditer(pat,html,re.I)):
            vid, name, pic=m.groups(); out.append({'vod_id': vid, 'vod_name': _clean(name), 'vod_pic': _abs(pic), 'vod_remarks': ''})
        return {'list': out}

    def categoryContent(self, tid, pg, filter, extend):
        try: page=max(1,int(pg))
        except Exception: page=1
        url=BASE + '/filmshow/' + str(tid) + ('--------%d---.html' % page)
        html=self._load_page(url); d=self._cards(html)
        pages=re.findall(r'(?:filmshow|filmsearch)/[^\"\']*?-(\d+)---\.html', html)
        total_pages=max([page]+[int(x) for x in pages])
        d.update({'list':d['list'],'page':page,'pagecount':total_pages,'limit':36,'total':total_pages*36,'total_is_estimate':True})
        return d

    def detailContent(self, ids):
        if not ids: return {'list': []}
        result=[]
        for vid in ids:
            url=_abs(str(vid)); html=self._load_page(url)
            title=_clean((re.search(r'<h1[^>]*>(.*?)</h1>',html,re.I|re.S) or ['',''])[1])
            pic=_abs((re.search(r'data-original=["\']([^"\']+)',html,re.I) or ['',''])[1])
            desc=_clean((re.search(r'简介：</span>(.*?)</p>',html,re.I|re.S) or ['',''])[1])
            eps=[]
            for e in re.finditer(r'<li[^>]*>\s*<a[^>]*href=["\'](/filmplay/[^"\']+)["\'][^>]*>([^<]+)</a>',html,re.I):
                if e.group(1) not in [x[1] for x in eps]: eps.append((_clean(e.group(2)), e.group(1)))
            # 仅保留页面真实列出的选集。
            if not desc:
                meta=re.search(r'<meta[^>]+name=[\"\']description[\"\'][^>]+content=[\"\']([^\"\']+)',html,re.I)
                desc=htmlmod.unescape(meta.group(1)) if meta else ''
            groups={}
            for n,u in eps:
                sid=re.search(r'/filmplay/\d+-(\d+)-',u)
                groups.setdefault(sid.group(1) if sid else '1',[]).append(n+'$'+_abs(u))
            names=re.findall(r'<h3[^>]*>\s*(线路[^<]+)</h3>',html,re.S)
            playfrom='$$$'.join(_clean(names[i]) if i<len(names) else '线路'+sid for i,sid in enumerate(groups))
            plays='$$$'.join('#'.join(v) for v in groups.values())
            result.append({'vod_id':str(vid),'vod_name':title or str(vid),'vod_pic':pic,'vod_content':desc,'vod_play_from':playfrom,'vod_play_url':plays})
        return {'list':result}

    def searchContent(self, key, quick, pg=1):
        try: page=max(1,int(pg))
        except Exception: page=1
        k=urllib.parse.quote(str(key),safe='')
        html=self._load_page(BASE + '/filmsearch/' + k + ('----------%d---.html' % page))
        block=re.search(r'<ul[^>]*class=["\']HTPGSD EV88at S1FF1X["\'][^>]*>(.*?)</ul>', html, re.S)
        d=self._cards(block.group(1) if block else html); d.update({'page':page,'pagecount':page,'limit':len(d['list']),'total':len(d['list'])})
        m=re.search(r'(\d+)\s*/\s*(\d+)',_clean(html))
        pages=re.findall(r'filmsearch/[^\"\']*?-(\d+)---\.html',html)
        if pages: d['pagecount']=max(map(int,pages)); d['total']=d['pagecount']*len(d['list'])
        return d

    def playerContent(self, flag, id, vipFlags):
        html=self._load_page(_abs(id))
        m=re.search(r'var\s+player_[^=]+\s*=\s*(\{.*?\})\s*</script>',html,re.S)
        if not m: raise ValueError('播放页缺少player数据，请检查站点响应')
        try:
            data=json.loads(m.group(1)); u=data.get('url','')
            if str(data.get('encrypt')) == '1': u=urllib.parse.unquote(u)
            elif str(data.get('encrypt')) == '2': u=urllib.parse.unquote(base64.b64decode(u).decode())
        except Exception as e: raise ValueError('播放数据无效: '+str(e))
        if not u.startswith(('http://','https://')): raise ValueError('未提取到媒体地址')
        return {'parse':0,'url':u,'header':{'User-Agent':UA,'Referer':BASE+'/'}}

    def proxy(self, params): return [404, 'text/plain', '']
    def localProxy(self, param):
        if isinstance(param,str): param=dict(urllib.parse.parse_qsl(param,keep_blank_values=True))
        return self.proxy(param if isinstance(param,dict) else {})
