#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 AINA 接口 config（多镜像版）+ 直播 m3u/txt。改站点后跑一遍再推 GitHub。"""
import base64, bz2, json, re, os

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = "feifei411/aina-jiekou"

# 2026-12-30 佬真机反馈 jsdelivr 关梯慢/要开梯，逐条实测后换线：
# 主用 jsdmirror（jsdelivr 国内镜像），备用 onmicrosoft（国内镜像）/gh-proxy，
# 旧 jsdelivr/statically/fastly 保留作后备。每条配置内地址走自己那条线。
# 配置内文件地址钉 commit 号：@main 分支缓存最长 12 小时，purge 也刷不掉，
# 钉号立刻是新版。改 py/live 后先推一版，再把 REF 更新成那版 commit 重跑本脚本再推。
REF = "648995529b1148e00285a1e790e8de834428a003"
BASES = {
    "config.json": "https://cdn.jsdmirror.com/gh/%s@%s" % (REPO, REF),
    "config-cn.json": "https://cdn.jsdmirror.com/gh/%s@%s" % (REPO, REF),
    "config-onmicrosoft.json": "https://jsd.onmicrosoft.cn/gh/%s@%s" % (REPO, REF),
    "config-ghproxy.json": "https://gh-proxy.com/https://raw.githubusercontent.com/%s/%s" % (REPO, REF),
    "config-jsdelivr.json": "https://cdn.jsdelivr.net/gh/%s@%s" % (REPO, REF),
    "config-githack.json": "https://rawcdn.githack.com/%s/%s" % (REPO, REF),
    "config-fastly.json": "https://fastly.jsdelivr.net/gh/%s@%s" % (REPO, REF),
    "config-statically.json": "https://cdn.statically.io/gh/%s/%s" % (REPO, REF),
    "config-raw.json": "https://raw.githubusercontent.com/%s/%s" % (REPO, REF),
}

PY_SITES = [
    ("py_guipian", "👻┆AINA┆鬼片大全", "py/guipian.py"),
    ("py_duanju", "📱┆AINA┆短剧大全", "py/duanju.py"),
    ("py_donghua", "🎬┆AINA┆动画大全", "py/donghua.py"),
    ("py_zhibo", "📺┆AINA┆直播频道", "py/zhibo.py"),
    ("py_guanfang", "🏛️┆AINA┆官方聚合", "py/guanfang.py"),
    ("py_erxiao", "☁️┆云盘┆二小夸克", "py/erxiao.py"),
    ("py_duoduo", "☁️┆云盘┆多多夸克", "py/duoduo.py"),
    ("py_muou", "☁️┆云盘┆木偶夸克", "py/muou.py"),
    ("py_ouge", "☁️┆云盘┆欧歌夸克", "py/ouge.py"),
    ("py_wanou", "☁️┆云盘┆玩偶夸克", "py/wanou.py"),
    ("py_huajuan", "☁️┆云盘┆花卷夸克", "py/huajuan.py"),
]

# 采集站兜底（2026-12-30 实测 ac=list 全部出数据）
COLLECT = [
    ("bfzy", "🌪️┆采集┆暴风资源", "https://bfzyapi.com/api.php/provide/vod/"),
    ("ffzy", "✨┆采集┆非凡资源", "https://cj.ffzyapi.com/api.php/provide/vod/"),
    ("modu", "🏙️┆采集┆魔都资源", "https://caiji.moduapi.cc/api.php/provide/vod/"),
    ("360zy", "🔄┆采集┆360资源", "https://360zy.com/api.php/provide/vod/"),
    ("jyzy", "🦅┆采集┆金鹰资源", "https://jyzyapi.com/api.php/provide/vod/"),
    ("ikun", "🐔┆采集┆iKun资源", "https://ikunzyapi.com/api.php/provide/vod/"),
]

CAT_CN = {"yangshi": "央视", "weishi": "卫视", "difang": "地方台",
          "gangtai": "港台", "tiyu": "体育", "shaoer": "少儿", "yingju": "电影电视剧"}


def channels():
    s = open(os.path.join(ROOT, "py/zhibo.py"), encoding="utf-8").read()
    m = re.search(r"_CH_B85 = \((.*?)\)\n", s, re.S)
    b85 = "".join(re.findall(r'"([^"]+)"', m.group(1)))
    return json.loads(bz2.decompress(base64.b85decode(b85)))


def write_live():
    chs = channels()
    m3u = ['#EXTM3U x-tvg-url="https://epg.112114.xyz/pp.xml"']
    txt = []
    cur = None
    for name, cat, logo, urls in chs:
        group = CAT_CN.get(cat, cat)
        if group != cur:
            txt.append("%s,#genre#" % group)
            cur = group
        for i, u in enumerate(urls):
            m3u.append('#EXTINF:-1 tvg-name="%s" tvg-logo="%s" group-title="%s",%s'
                       % (name, logo or "", group, name))
            m3u.append(u)
            txt.append("%s,%s" % (name, u))
    open(os.path.join(ROOT, "live.m3u"), "w", encoding="utf-8").write("\n".join(m3u) + "\n")
    open(os.path.join(ROOT, "live.txt"), "w", encoding="utf-8").write("\n".join(txt) + "\n")
    return len(chs)


def config(base):
    sites = []
    for key, name, path in PY_SITES:
        sites.append({"key": key, "name": name, "type": 3,
                      "api": "%s/%s" % (base, path),
                      "searchable": 1, "quickSearch": 1,
                      "filterable": 1, "changeable": 1})
    for key, name, api in COLLECT:
        sites.append({"key": key, "name": name, "type": 1, "api": api,
                      "searchable": 1, "quickSearch": 1,
                      "filterable": 1, "changeable": 1})
    return {
        "logo": base + "/logo.png",
        "wallpaper": base + "/wallpaper.png",
        "sites": sites,
        "lives": [
            {"name": "AINA直播", "type": 0, "url": base + "/live.m3u",
             "epg": "https://epg.112114.xyz/pp.xml",
             "ua": "okhttp/3.12.0"},
            {"name": "AINA直播备用", "type": 0, "url": base + "/live.txt",
             "epg": "https://epg.112114.xyz/pp.xml",
             "ua": "okhttp/3.12.0"},
        ],
        "parses": [{"name": "直连解析", "type": 0, "url": ""}],
        "flags": ["youku", "qq", "iqiyi", "qiyi", "letv", "sohu", "tudou",
                  "pptv", "mgtv", "wasu", "bilibili", "renrenmi"],
        "ijk": [],
        "ads": ["mimg.0c1q0l.cn", "www.google-analytics.com", "hm.baidu.com",
                "cnzz.mmstat.com", "www.googletagmanager.com"],
    }


if __name__ == "__main__":
    n = write_live()
    print("live channels:", n)
    for fn, base in BASES.items():
        with open(os.path.join(ROOT, fn), "w", encoding="utf-8") as f:
            json.dump(config(base), f, ensure_ascii=False, indent=2)
        print(fn, base)
