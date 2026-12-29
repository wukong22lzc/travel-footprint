#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
旅行足迹 · Travel Footprint — site builder
------------------------------------------
读一个 manifest（YAML/JSON，或“图片——地点”纯文本），生成一个可交互的城市足迹静态站：
    out/index.html   ← 模板（蓝黑板风，城市点可点开相册、灯箱翻页）
    out/data.js      ← CITIES / PHOTOS
    out/img/*.jpg    ← 压缩后的照片 + 地图底图

用法：
    python3 build_site.py manifest.yaml --out ./site
    python3 build_site.py places.txt --out ./site          # 纯文本简写
    python3 build_site.py manifest.yaml --out ./site --deploy-repo my-footprint   # 顺便上线 GitHub Pages

manifest 字段见 SKILL.md / examples/manifest-2026.yaml
"""
import os, sys, json, re, math, argparse, shutil, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
DEFAULT_MAP = os.path.join(SKILL, 'assets', 'map_china_chalk.jpg')
TEMPLATE = os.path.join(SKILL, 'templates', 'index.html')

# ---------------------------------------------------------------- geo
# 用 24 个锚点对“黑板手绘中国地图”(裁剪后 754×658) 拟合的二次多项式： (lon,lat) -> (x%,y%)
CX = [89.996739, -3.745049, 2.592362, 0.030911, -0.019759, -0.013403]
CY = [316.534599, -3.44218, -2.155217, 0.017008, -0.007975, 0.001694]

def geo_xy(lat, lon):
    f = [1, lon, lat, lon*lon, lon*lat, lat*lat]
    return round(sum(a*b for a, b in zip(f, CX)), 1), round(sum(a*b for a, b in zip(f, CY)), 1)

# 常用城市（lat, lon, EN）；未收录的城市可在 manifest 里写 lat/lon 或 xy
CITY = {
 '北京':(39.9042,116.4074,'BEIJING'),'上海':(31.2304,121.4737,'SHANGHAI'),'天津':(39.3434,117.3616,'TIANJIN'),
 '重庆':(29.5630,106.5516,'CHONGQING'),'成都':(30.5728,104.0668,'CHENGDU'),'武汉':(30.5928,114.3055,'WUHAN'),
 '宜昌':(30.6919,111.2865,'YICHANG'),'杭州':(30.2741,120.1551,'HANGZHOU'),'南京':(32.0603,118.7969,'NANJING'),
 '苏州':(31.2989,120.5853,'SUZHOU'),'宁波':(29.8683,121.5440,'NINGBO'),'广州':(23.1291,113.2644,'GUANGZHOU'),
 '深圳':(22.5431,114.0579,'SHENZHEN'),'珠海':(22.2707,113.5767,'ZHUHAI'),'汕头':(23.3541,116.6819,'SHANTOU'),
 '惠州':(23.1115,114.4162,'HUIZHOU'),'厦门':(24.4798,118.0894,'XIAMEN'),'福州':(26.0745,119.2965,'FUZHOU'),
 '长沙':(28.2282,112.9388,'CHANGSHA'),'郑州':(34.7466,113.6254,'ZHENGZHOU'),'西安':(34.3416,108.9398,'XIAN'),
 '济南':(36.6512,117.1201,'JINAN'),'青岛':(36.0671,120.3826,'QINGDAO'),'沈阳':(41.8057,123.4315,'SHENYANG'),
 '大连':(38.9140,121.6147,'DALIAN'),'哈尔滨':(45.8038,126.5349,'HARBIN'),'长春':(43.8171,125.3235,'CHANGCHUN'),
 '昆明':(25.0389,102.7183,'KUNMING'),'大理':(25.6065,100.2676,'DALI'),'丽江':(26.8550,100.2270,'LIJIANG'),
 '贵阳':(26.6470,106.6302,'GUIYANG'),'南宁':(22.8170,108.3665,'NANNING'),'桂林':(25.2736,110.2900,'GUILIN'),
 '北海':(21.4733,109.1193,'BEIHAI'),'三亚':(18.2528,109.5119,'SANYA'),'海口':(20.0444,110.1999,'HAIKOU'),
 '南昌':(28.6820,115.8579,'NANCHANG'),'合肥':(31.8206,117.2272,'HEFEI'),'太原':(37.8706,112.5489,'TAIYUAN'),
 '石家庄':(38.0428,114.5149,'SHIJIAZHUANG'),'兰州':(36.0611,103.8343,'LANZHOU'),'西宁':(36.6171,101.7782,'XINING'),
 '银川':(38.4872,106.2309,'YINCHUAN'),'乌鲁木齐':(43.8256,87.6168,'URUMQI'),'拉萨':(29.6520,91.1721,'LHASA'),
 '呼和浩特':(40.8426,111.7492,'HOHHOT'),'香港':(22.3193,114.1694,'HONG KONG'),'澳门':(22.1987,113.5439,'MACAU'),
 '台北':(25.0330,121.5654,'TAIPEI'),'高雄':(22.6273,120.3014,'KAOHSIUNG'),'黄山':(29.7147,118.3376,'HUANGSHAN'),
 '洛阳':(34.6197,112.4540,'LUOYANG'),'开封':(34.7972,114.3076,'KAIFENG'),'扬州':(32.3932,119.4129,'YANGZHOU'),
 '无锡':(31.4912,120.3119,'WUXI'),'常州':(31.8107,119.9740,'CHANGZHOU'),'温州':(27.9938,120.6994,'WENZHOU'),
 '绍兴':(30.0303,120.5802,'SHAOXING'),'嘉兴':(30.7469,120.7555,'JIAXING'),'湖州':(30.8927,120.0861,'HUZHOU'),
 '义乌':(29.3068,120.0750,'YIWU'),'景德镇':(29.2687,117.1784,'JINGDEZHEN'),'九江':(29.7051,116.0019,'JIUJIANG'),
 '张家界':(29.1171,110.4792,'ZHANGJIAJIE'),'凤凰':(27.9480,109.5999,'FENGHUANG'),'西双版纳':(22.0087,100.7975,'XISHUANGBANNA'),
 '敦煌':(40.1421,94.6649,'DUNHUANG'),'张掖':(38.9259,100.4498,'ZHANGYE'),'嘉峪关':(39.7720,98.2898,'JIAYUGUAN'),
}

# ---------------------------------------------------------------- input parsing
def parse_text(path):
    """纯文本简写：
       标题: xxx
       起点: 宜昌
       抵达: 成都=4, 上海=3
       地名: 成都=西南交通大学, 上海=上海大学
       景点式插行： a.jpg, b.jpg —— 成都
      （地点后面可以带 (3) 表示抵达次数，或 | 西南交通大学 表示加注地名）
    """
    m = {'places': [], 'visits': {}, 'pois': {}}
    for raw in open(path, encoding='utf-8'):
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        for key, field in (('标题', 'title'), ('副标题', 'subtitle'), ('起点', 'home'), ('底图', 'map')):
            if line.startswith(key + ':'):
                m[field] = line.split(':', 1)[1].strip()
                break
        else:
            if line.startswith('抵达:'):
                for part in re.split(r'[,，]', line.split(':', 1)[1]):
                    if '=' in part:
                        k, v = part.split('=', 1); m['visits'][k.strip()] = int(v)
            elif line.startswith('地名:'):
                for part in re.split(r'[,，]', line.split(':', 1)[1]):
                    if '=' in part:
                        k, v = part.split('=', 1); m['pois'][k.strip()] = v.strip()
            else:
                mm = re.split(r'\s*(?:——|—|\s--\s)\s*', line)
                if len(mm) >= 2:
                    imgs = [x.strip() for x in re.split(r'[,，]', mm[0]) if x.strip()]
                    place = mm[-1].strip()
                    vis = None
                    vis_m = re.search(r'[（(]\s*(\d+)\s*次?\s*[）)]\s*$', place)
                    if vis_m:
                        vis = int(vis_m.group(1)); place = place[:vis_m.start()].strip()
                    poi = None
                    if '|' in place:
                        place, poi = [x.strip() for x in place.split('|', 1)]
                    m['places'].append({'name': place, 'images': imgs, 'visits': vis, 'poi': poi})
                else:
                    print('  ! 无法解析的行，跳过：', line[:60])
    return m

def load_manifest(path):
    if path.endswith(('.yaml', '.yml', '.json')):
        import yaml
        data = yaml.safe_load(open(path, encoding='utf-8'))
    else:
        data = parse_text(path)
    places = data.get('places', [])
    # 合并 抵达 / 地名
    for p in places:
        if p.get('visits') is None and p['name'] in (data.get('visits') or {}):
            p['visits'] = data['visits'][p['name']]
        if not p.get('poi') and p['name'] in (data.get('pois') or {}):
            p['poi'] = data['pois'][p['name']]
    return data

# ---------------------------------------------------------------- images
def process_image(src, dst, max_side=1400, quality=80):
    from PIL import Image, ImageOps, ImageEnhance
    im = ImageOps.exif_transpose(Image.open(src)).convert('RGB')
    try:
        ex = Image.open(src).getexif()
        dt = ex.get(36867) or ex.get(306)
    except Exception:
        dt = None
    if not dt:
        dt = datetime.datetime.fromtimestamp(os.path.getmtime(src)).strftime('%Y:%m:%d %H:%M:%S')
    date = dt[:10].replace(':', '.')
    if max(im.width, im.height) > max_side:
        im.thumbnail((max_side, max_side), Image.LANCZOS)
    im.save(dst, quality=quality, optimize=True, progressive=True)
    return date, im.width, im.height

# ---------------------------------------------------------------- build
def build(manifest_path, out_dir):
    from PIL import Image
    data = load_manifest(manifest_path)
    title = data.get('title', '旅行足迹')
    kicker = data.get('kicker', 'TRAVEL FOOTPRINT')
    subtitle = data.get('subtitle', '点一点地图上的城市，翻翻我在那里留下的画面。')
    places = data.get('places', [])
    if not places:
        sys.exit('manifest 里没有 places / 图片——地点 行')
    out_dir = os.path.abspath(out_dir)
    img_dir = os.path.join(out_dir, 'img')
    if os.path.isdir(img_dir):
        shutil.rmtree(img_dir)
    os.makedirs(img_dir)

    # 底图
    if data.get('map'):
        mpath = os.path.expanduser(data['map']); custom_map = True
    else:
        mpath = DEFAULT_MAP; custom_map = False
    bg = Image.open(mpath).convert('RGB')
    if bg.width > 1600:
        bg = bg.resize((1600, round(bg.height*1600/bg.width)), Image.LANCZOS)
    bg.save(os.path.join(img_dir, 'map.jpg'), quality=88, optimize=True)

    # 城市坐标
    focus = [str(x) for x in (data.get('focus') or [])]
    home_name = data.get('home')
    if not home_name:
        home_name = max(places, key=lambda p: len(p.get('images', [])))['name']
    cities = []; photos = []; seq = 0
    for idx, p in enumerate(places):
        name = p['name']
        lat, lon, en = CITY.get(name, (None, None, p.get('en') or ('CITY%d' % (idx+1))))
        if p.get('lat') is not None: lat = p['lat']
        if p.get('lon') is not None: lon = p['lon']
        if p.get('xy'):
            x, y = p['xy']
        elif lat is not None and lon is not None:
            if custom_map and not data.get('anchors_ok'):
                sys.exit('自定义底图时请为每个地点写 xy: [x%, y%]（当前：%s）' % name)
            x, y = geo_xy(lat, lon)
        else:
            sys.exit('不认识的地点「%s」：请在 manifest 里补 lat/lon 或 xy' % name)
        x = max(1.0, min(99.0, float(x))); y = max(1.0, min(99.0, float(y)))
        images = p.get('images') or []
        if p.get('images_dir'):
            d = os.path.expanduser(p['images_dir'])
            images = images + [os.path.join(d, f) for f in sorted(os.listdir(d))
                               if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.heic'))]
        n = 0
        for src in images:
            src = os.path.expanduser(src)
            if not os.path.exists(src):
                print('  ! 找不到图片，跳过：', src); continue
            dst_name = '%02d.jpg' % seq; seq += 1
            date, w, h = process_image(src, os.path.join(img_dir, dst_name))
            photos.append({'city': name, 'src': 'img/' + dst_name, 'date': date, 'w': w, 'h': h})
            n += 1
        if not n:
            print('  ! %s 没有可用图片' % name)
        cities.append({'id': 'c%d' % idx, 'name': name, 'en': en, 'x': round(x, 1), 'y': round(y, 1),
                       'big': name in focus, 'home': name == home_name,
                       'poi': p.get('poi') or None, 'visits': p.get('visits')})
    if not photos:
        sys.exit('没有任何可用照片')

    js = ('const CITIES=' + json.dumps(cities, ensure_ascii=False) + ';\n'
          'const PHOTOS=' + json.dumps(photos, ensure_ascii=False) + ';\n')
    open(os.path.join(out_dir, 'data.js'), 'w', encoding='utf-8').write(js)

    html = open(TEMPLATE, encoding='utf-8').read()
    html = (html.replace('__TITLE__', title).replace('__KICKER__', kicker)
                .replace('__SUBTITLE__', subtitle)
                .replace('<body>', '<body data-foot="%s">' % (data.get('footright') or ''), 1))
    open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(html)
    total = sum(os.path.getsize(os.path.join(img_dir, f)) for f in os.listdir(img_dir)) / 1048576
    print('✓ 生成完成：%s' % out_dir)
    print('  %d 座地点 · %d 张照片 · %.1f MB' % (len(cities), len(photos), total))
    for c in cities:
        cnt = sum(1 for p in photos if p['city'] == c['name'])
        print('   - %-6s (%4.1f%%,%4.1f%%)  %d 张%s%s' % (c['name'], c['x'], c['y'], cnt,
              '  抵达%s次' % c['visits'] if c['visits'] else '', '  · ' + c['poi'] if c['poi'] else ''))
    return out_dir

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='旅行足迹 · 网站生成器')
    ap.add_argument('manifest')
    ap.add_argument('--out', default='./site')
    ap.add_argument('--deploy-repo', default=None, help='生成后直接上线 GitHub Pages（给 repo 名）')
    ap.add_argument('--repo-private', action='store_true')
    a = ap.parse_args()
    out = build(a.manifest, a.out)
    if a.deploy_repo:
        import subprocess
        subprocess.run([sys.executable, os.path.join(HERE, 'deploy_pages.py'), out, a.deploy_repo] +
                       (['--private'] if a.repo_private else []), check=True)
