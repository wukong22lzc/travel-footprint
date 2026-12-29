---
name: travel-footprint-map
description: "旅行足迹：图片——地点清单 → 可点开相册的地图网页（并发布上线）。"
version: 1.0.0
author: Edward Liu
license: MIT
platforms: [macos, linux]
metadata:
  hermes:
    tags: [travel, footprint, map, webpage, photo-gallery, github-pages, chalkboard, 旅行足迹]
    related_skills: [github, maps, travel-journal-pdf, cover-poster-render]
---

# 旅行足迹（Travel Footprint）

把「照片 + 地点」变成一页能够按城市点开、翻看照片的地图网页。成品即 `Edward's 2026` 那一版：
蓝调黑板手绘中国地图背景、以起点城市为原点向其他城市发射虚线弧、城市标签（含可选的「抵达 N 次」「学校/景点小注记」）、
点击城市滑出相册抽屉、点照片进灯箱（←→ / Esc / 手机滑动）、手机与缩放时点位不变。

## When to Use

- 用户给 **标题 + 一堆照片并说明每张/每组照片在哪个城市**，要一页「旅行足迹 / 城市足迹」网页，要别人能打开（上线链接）。
- 用户还想指定：哪些城市旁标「抵达 N 次」、哪些城市额外挂一个地名（上海大学 / 西南交通大学 / 西湖…）、谁是大字重点城市。
- 用户说「按这个模板再做一份」「换个年份/换个人」→ 直接复用本 skill。
- NOT：只要本地文件不上线的相册 → 普通 HTML/截图；行程排版出 PDF → `travel-journal-pdf`。

## 输入格式（核心约定）

Agent 先把用户的话整理成 **manifest（YAML）** 或 **纯文本简写**，两种都支持。

### A. YAML（推荐，字段最全）

```yaml
title: Edward's 2026            # 页面大标题（结尾若为四位年份自动标蓝）
kicker: 2026 · CITY FOOTPRINT   # 左上小字（可选）
subtitle: 点一点地图上的城市，翻翻我在那里留下的画面。   # 可选
home: 宜昌                       # 起点（虚线从它发出、字号最大）；不写=照片最多的城市
focus: [成都, 上海]              # 重点城市（字号次大）；其余城市小号
places:
  - name: 成都
    images: [~/Pictures/a.jpeg, ~/Pictures/b.jpeg]   # 或 images_dir: ~/Pictures/成都
    visits: 4                    # 可选：城市名旁「抵达 4 次」
    poi: 西南交通大学            # 可选：城市名下的小注记
  - name: 上海
    images: [...] 
    visits: 3
    poi: 上海大学
  - name: 乌鲁木齐               # 城市表里没有的：补 lat/lon，或直接给地图坐标 xy: [x%, y%]
    lat: 43.8256
    lon: 87.6168
    xy: [20.3, 28.1]             # 手绘底图上的百分比位置（可覆盖自动坐标）
```

### B. 纯文本简写（对应「图片——地点」的说法）

```
标题: Edward's 2026
起点: 宜昌
抵达: 成都=4, 上海=3
地名: 成都=西南交通大学, 上海=上海大学
~/Pictures/travel2026/a.jpeg, ~/Pictures/travel2026/b.jpeg —— 成都
~/Pictures/travel2026/c.jpeg —— 上海（3）
~/Pictures/travel2026/d.jpeg —— 杭州 | 西湖
```

- `图片, 图片 —— 地点`：一行 = 一个地点的一组照片；`（3）` 表示抵达 3 次，`| 西湖` 表示加注地名。
- 想换自己的底图：`底图: /path/map.png`（换底图后必须给每个地点写 `xy: [x, y]`，因为坐标拟合只对自带的手绘中国地图有效）。

## 管线（agent 要做的）

1. **整理输入**：把用户的话拆成 places / visits / pois / home / focus；同一地点的多张照片写进同一个 `images`。把 manifest 写到 `$TMPDIR/<slug>.yaml` 或项目目录。
2. **生成站点**（约 10 秒）：
   ```bash
   PYTHONPATH=~/Library/Python/3.9 python3 ~/.hermes/skills/creative/travel-footprint-map/scripts/build_site.py \
       manifest.yaml --out ./site --deploy-repo <repo-name>
   ```
   - 依赖：PyYAML、Pillow（本机都在 `~/Library/Python/3.9`，所以带 `PYTHONPATH`）。
   - 脚本会：EXIF 转正 + 长边 ≤1400 + `quality=80 progressive` → `site/img/00.jpg…`；读 EXIF 拍摄时间做日期（缺则用文件 mtime）；按城市表/二次拟合算地图坐标；写 `site/data.js`、`site/index.html`；拷贝/压缩底图 `site/img/map.jpg`。
   - `--deploy-repo` 省略时就只生成本地目录（可先本地验收再发布）。
3. **本地上线前自检**（Playwright + Chrome）：
   - 桌面 1440 / 1024、手机 390 各截图一张；用 `page.evaluate` 检查 `.lab` 之间、`.lab` 与 `.dot` 的 bbox 是否相交（应为 `[]`）；
   - 点一个 `.chip[data-city=…]`（0×0 的 `.mk` 按钮 Playwright 会判 not visible，用 `page.evaluate(\"document.querySelector('.mk[data-city=…]').click()\")` 或 chip 点），确认 `#d-grid .card` 数 = 该城市照片数；点一张照片确认灯箱能开；`pageerror` 为空。
4. **发布上线**：`scripts/deploy_pages.py ./site <repo-name>`（已登录 `gh`）。
   - 细节：空仓库先 `PUT /contents/README.md` 再建 blob，否则 409 "Git Repository is empty"；`POST /pages` 后等 `/pages/builds/latest` 的 `status: built`（30–60s，期间访问 404）；最后必须用 Playwright 打开线上 URL 实测（200、标题、点城市出卡片）。
   - 交付：链接 + 仓库 + 各城市照片数 + 哪些内容是用户外加的（visits/poi）。

## 设计规格（模板已做好，改文案别改结构）

- 深藏青 `#05070d` 底 + 噪声；强调蓝 `--hot:#5aa6ff`、`--hot2:#a5d3ff`；标题字体 `Chalkboard SE / Yuanti SC / PingFang SC`。
- **地图是通栏全幅（full-bleed），不要做成卡片**：`header` 一个 `.wrap.top`，地图 `.stage` 直接 100% 宽（无圆角、无底色块、无阴影、左右无 padding），下面 `.wrap.bottom` 放提示＋城市 capsule＋页脚。底图 `mix-blend-mode:screen` + 纯黑底（黑像素 = 透明）→ 地图和页面背景无缝，看起来是「页面本身就是地图」。
- 地图容器 `aspect-ratio: 754/658` = 底图 `assets/map_china_chalk.jpg` 裁剪黑边后的实际比例（**必须与底图一致，手机上绝不能改成别的比例**，否则 `left:x%` 的点会整体错位）；`object-fit:cover`；模板 JS 里 `VBW=754, VBH=658` 是射线 SVG 的 viewBox，与底图同坐标系。
- 底图已裁掉四周黑边（原 1024×768 → 内容区 754×658，2× 放大存 1508×1316），地图比旧版大 ~25%，手机更好点。
- 点 = 0×0 的 `<button class=mk>`（放 `left:x% top:y%`），里面 `.dot` 绝对定位 `translate(-50%,-50%)` 居中；**点要小**：普通 6.5px / 重点 8.5px / 起点 10px（放大地图后点不要跟着变大），但 `.mk::before` 透明热区留 36px 保证可点。
- **标签自动布局**：`layoutLabels()` 给每个标签在 8 方向 × 2 半径里挑分数最低的位置（惩罚：标签互叠 > 压别的点 > 出界 > 方向偏好），`resize` / 字体就绪后重跑。所以不需要为每个城市手调偏移；密集区（如珠三角）可用 manifest 的 `xy` 手动拉开 1–2 个百分点。
- 字号：起点 30px、重点城市 26px、其余 16px；`--k` 随宽度缩放（≤1080: .86，≤760: .6），手机上隐藏英文小字 `.en`。
- 射线：SVG `viewBox="0 0 1024 768"`，从起点到其余城市画二次贝塞尔（中点上抬 bow=min(70, len*0.22)），虚线 `stroke-dasharray:7 6`，hover/选中时该线 `.on`、其余 `.dim`。
- 抽屉：桌面右侧 520px + `.scrim` 遮罩；手机底部 86dvh 圆角 sheet；副标题 `已抵达 N 次 · M 张 · 起-止`。瀑布流 `columns:2`，卡片 `.cap` 常显日期；灯箱 `← → Esc` + 触摸滑动。
- 不要写「第 X 张」「独家」之类文案；数字（城市数/照片数）必须与数据一致（模板从 `CITIES/PHOTOS` 自动算）。

## 坐标与地图

- 自带底图 `assets/map_china_chalk.jpg`（1508×1316 = 原黑板地图裁掉黑边后的 754×658 区域 2× 放大；已把和中文重复的 "shanghai" 抹掉、暗部压成纯黑）。
- 城市→坐标：`CITY` 表（约 70 个常用城市，含 lat/lon/EN）+ 对这底图拟合的二次多项式 `CX/CY`（24 个锚点，rmse ≈1.9%）。表里没有就写 `lat/lon`，或直接 `xy` 覆盖。裁剪/换底图后重新拟合：锚点 (lon,lat) → 新图百分比 = `(旧%*原宽/100 - x0)/(x1-x0)*100`，再最小二乘。
- 换底图 = 坐标体系全变：必须每个地点给 `xy`（先用 5% 网格叠加图让 vision 读图上的地标百分比）。
- 底图黑底白线的图可以直接 `screen` 混合；换别的颜色底图时记得调 `.mapbg` 的混合模式。

## 坑

- EXIF GPS 是 `Fraction`，写 JSON 前转 float；无 GPS 的照片按用户给的「图片——地点」走，不猜。
- 文件名含中文/空格没关系；HEIC 先用 `sips -s format jpeg` 转。
- `python3` 直接跑会缺 PIL/PyYAML → 前面加 `PYTHONPATH=~/Library/Python/3.9`。
- GitHub Pages 首次构建前的 404 是正常现象，别急着改代码。
- 部署脚本只 `base_tree` 合并不删除旧文件：换照片数量变少时旧图会留在仓库里（无害；要干净就新 repo）。

## Files

- `scripts/build_site.py` — manifest（YAML/JSON/纯文本）→ 站点目录；内置城市表与地图坐标拟合。
- `scripts/deploy_pages.py` — 目录 → GitHub Pages（gh api，空仓库初始化、Pages 开启、等构建）。
- `templates/index.html` — 页面模板（`__TITLE__ / __KICKER__ / __SUBTITLE__` 占位，其余全靠 `data.js`）。
- `assets/map_china_chalk.jpg` — 默认手绘中国地图底图。
- `examples/manifest-2026.yaml` — Edward's 2026 完整示例（11 城 32 张）。
- `README.md` — 开源仓库说明。
