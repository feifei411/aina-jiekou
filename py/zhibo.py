# -*- coding: utf-8 -*-
# 直播源 py 站源（央视/卫视/地方台/港台/体育/少儿/电影电视剧频道）
# 按佬的格式写的：Spider 类 + 同步入口，影视壳直接用。
# 频道表内嵌在文件里（2026-12-29 从公开 IPTV 列表 fanmingming/Guovin/
# iptv-org/best-fan 等合并筛选），关梯列表照样打开；每个频道备多条线路，
# 国内服务器的线排前面。交付前逐条实测过：只留播放列表和分片都真取到
# 数据的线，死线已剔除。
# 注意：直播线路会过期失效，这是直播源通病。某频道几条线都播不了，
# 就是线过期了，告诉小弟换线更新这一版即可。
# 节目单：后台线程拉 EPG（epg.112114.xyz），拉到就在备注显示当前节目，
# 拉不到只显示线路数，不卡列表。
import base64
import json
import re
import threading
import time
import zlib
from datetime import datetime, timedelta, timezone
from urllib.parse import quote, unquote, urlparse

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        pass

try:
    import requests
except Exception:
    requests = None

# 内嵌频道表：[[频道名, 分类, 台标, [线路地址...]], ...]
_CH_B64 = (
    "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"
    "dUyAkYeo5yEobSpglusJAW2S3or97X8AO/HabA=="
)


class Spider(BaseSpider):
    UA = "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
    PAGE_SIZE = 60
    CATS = [
        ("yangshi", "央视"),
        ("weishi", "卫视"),
        ("difang", "地方台"),
        ("gangtai", "港台"),
        ("tiyu", "体育"),
        ("shaoer", "少儿"),
        ("yingju", "电影电视剧"),
    ]
    EPG_URL = "https://epg.112114.xyz/pp.xml"

    def init(self, extend=""):
        self._channels = None
        self._epg = {}
        self._epg_started = False
        return self

    def getName(self):
        return "直播源"

    def isVideoFormat(self, url):
        u = str(url)
        return ".m3u8" in u or ".mp4" in u

    def manualVideoCheck(self):
        return False

    def destroy(self):
        return

    # ---------- 频道表 ----------
    def _all(self):
        if getattr(self, "_channels", None) is None:
            try:
                raw = zlib.decompress(base64.b64decode(_CH_B64))
                self._channels = json.loads(raw.decode("utf-8"))
            except Exception:
                self._channels = []
        return self._channels

    def _extend(self, extend):
        if isinstance(extend, str) and extend.strip():
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        return extend if isinstance(extend, dict) else {}

    def _filters(self):
        line_filter = [{"key": "line", "name": "线路",
                        "value": [{"n": "全部", "v": ""},
                                  {"n": "多线路", "v": "2"}]}]
        return {tid: line_filter for tid, _ in self.CATS}

    # ---------- 节目单（后台拉，不卡列表） ----------
    def _epg_key(self, name):
        return re.sub(r"[\s\-·]", "", str(name)).upper()

    def _start_epg(self):
        if getattr(self, "_epg_started", False):
            return
        self._epg_started = True
        try:
            threading.Thread(target=self._load_epg, daemon=True).start()
        except Exception:
            pass

    def _load_epg(self):
        try:
            if requests is not None:
                r = requests.get(self.EPG_URL,
                                 headers={"User-Agent": self.UA}, timeout=15)
                r.encoding = "utf-8"
                text = r.text
            else:
                import urllib.request
                req = urllib.request.Request(
                    self.EPG_URL, headers={"User-Agent": self.UA})
                text = urllib.request.urlopen(req, timeout=15).read().decode(
                    "utf-8", "ignore")
            now = datetime.now(timezone(timedelta(hours=8))).strftime(
                "%Y%m%d%H%M%S")
            pat = re.compile(
                r'<programme[^>]*start="(\d{14})[^"]*"[^>]*stop="(\d{14})'
                r'[^"]*"[^>]*channel="([^"]+)"[^>]*>\s*<title[^>]*>([^<]+)</title>')
            pat2 = re.compile(
                r'<programme[^>]*channel="([^"]+)"[^>]*start="(\d{14})'
                r'[^"]*"[^>]*stop="(\d{14})[^"]*"[^>]*>\s*<title[^>]*>([^<]+)</title>')
            epg = {}
            rows = pat.findall(text) + [(a, b, c, d) for c, a, b, d in pat2.findall(text)]
            for start, stop, chan, title in rows:
                if start <= now < stop:
                    epg[self._epg_key(chan)] = title.strip()
            if epg:
                self._epg = epg
        except Exception:
            pass

    def _now_playing(self, name):
        epg = getattr(self, "_epg", None) or {}
        if not epg:
            return ""
        key = self._epg_key(name)
        if key in epg:
            return epg[key]
        # CCTV-1 综合 -> CCTV1；湖南卫视 -> 湖南卫视
        short = re.sub(r"\s.*$", "", str(name))
        return epg.get(self._epg_key(short), "")

    # ---------- 列表 ----------
    def _vod(self, ch):
        name, cat, logo, urls = ch
        playing = self._now_playing(name)
        remarks = playing or ("%d条线路" % len(urls))
        pic = logo
        if pic and "@" not in pic:
            pic = pic + "@Referer=@User-Agent=" + self.UA
        return {"vod_id": "%s|%s" % (cat, name), "vod_name": name,
                "vod_pic": pic, "vod_remarks": remarks,
                "vod_year": "", "vod_area": "", "vod_actor": "",
                "vod_director": "", "vod_content": ""}

    def _page_slice(self, items, pg):
        total = len(items)
        pagecount = max(1, (total + self.PAGE_SIZE - 1) // self.PAGE_SIZE)
        start = (pg - 1) * self.PAGE_SIZE
        return {"list": items[start:start + self.PAGE_SIZE], "page": pg,
                "pagecount": pagecount, "limit": self.PAGE_SIZE,
                "total": total}

    def homeContent(self, filter=False):
        self._start_epg()
        cls = [{"type_id": tid, "type_name": name} for tid, name in self.CATS]
        # 首页放央视+卫视主流频道
        lst = [self._vod(ch) for ch in self._all()
               if ch[1] in ("yangshi", "weishi")][:30]
        return {"class": cls, "filters": self._filters(), "list": lst}

    def homeVideoContent(self):
        return {"list": self.homeContent(False)["list"]}

    def categoryContent(self, tid, pg, filter=False, extend=None):
        self._start_epg()
        pg = max(1, int(pg))
        ext = self._extend(extend)
        items = [ch for ch in self._all() if ch[1] == tid]
        if str(ext.get("line") or "") == "2":
            items = [ch for ch in items if len(ch[3]) >= 2]
        return self._page_slice([self._vod(ch) for ch in items], pg)

    def searchContent(self, key, quick=False, pg="1"):
        self._start_epg()
        pg = max(1, int(pg))
        key = str(key or "").strip()
        seen, hits = set(), []
        for ch in self._all():
            if key and key not in ch[0]:
                continue
            if ch[0] in seen:
                continue
            seen.add(ch[0])
            hits.append(ch)
        hits.sort(key=lambda ch: (0 if ch[0].startswith(key) else 1, ch[0]))
        return self._page_slice([self._vod(ch) for ch in hits], pg)

    # ---------- 详情：选线路 ----------
    def detailContent(self, ids):
        if isinstance(ids, (list, tuple)):
            ids = ids[0] if ids else ""
        ids = str(ids)
        cat, _, name = ids.partition("|")
        ch = None
        for c in self._all():
            if c[0] == name and c[1] == cat:
                ch = c
                break
        if ch is None:
            for c in self._all():
                if c[0] == name:
                    ch = c
                    break
        if ch is None:
            return {"list": []}
        item = self._vod(ch)
        playing = self._now_playing(ch[0])
        item["type_name"] = dict(self.CATS).get(ch[1], "")
        item["vod_content"] = ("正在播：" + playing) if playing else "直播频道，点线路直接看；一条卡就换下一条。"
        item["vod_play_from"] = "$$$".join(
            "线路%d" % (i + 1) for i in range(len(ch[3])))
        item["vod_play_url"] = "$$$".join(
            "直播$" + quote(u, safe="") for u in ch[3])
        return {"list": [item]}

    def playerContent(self, flag, id, vipFlags=None):
        url = unquote(str(id))
        parsed = urlparse(url)
        header = json.dumps({
            "User-Agent": self.UA,
            "Referer": "%s://%s/" % (parsed.scheme, parsed.netloc)
            if parsed.netloc else "",
        })
        if ".m3u8" in url or ".mp4" in url or ".flv" in url:
            return {"parse": 0, "playUrl": "", "url": url, "header": header}
        return {"parse": 1, "playUrl": "", "url": url, "header": header}
