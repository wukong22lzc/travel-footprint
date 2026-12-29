# 旅行足迹 · Travel Footprint

把 **「标题 + 图片——地点」** 变成一页可以点开翻照片的城市足迹地图网页，并一键发布到 GitHub Pages。

> 成品示例：[wukong22lzc.github.io/footprint-2026](https://wukong22lzc.github.io/footprint-2026/)

蓝调黑板手绘中国地图（通栏全幅、无卡片边框）+ 从起点城市发射的虚线 + 城市标签（可选「抵达 N 次」与学校/景点小注记）+ 点城市滑出相册、点照片进灯箱；桌面/手机/任意缩放下城市点都不跑位，地图黑边已裁掉并放大，标签自动避让。

## 它能做什么 / 输入什么

| 输入 | 说明 |
|---|---|
| **标题** | 页面大标题（结尾是年份会自动标蓝） |
| **图片——地点** | 每张/每组照片属于哪个城市：`a.jpg, b.jpg —— 成都` |
| **抵达次数**（可选） | 哪些城市旁标「抵达 N 次」：`成都=4, 上海=3` |
| **专门加上的地名**（可选） | 城市名下的小注记：`成都=西南交通大学, 上海=上海大学, 杭州=西湖` |
| 起点 / 重点城市（可选） | `home: 宜昌`、`focus: [成都, 上海]`（虚线原点 + 大字城市） |

输出：`index.html` + `data.js` + `img/`（照片压缩 ≈80% 质量、长边 1400）→ 本地直接打开，或 `--deploy-repo` 直接上线 GitHub Pages。

## 快速开始

```bash
# 1) 写一个 manifest（YAML）或纯文本简写
# 2) 生成站点
python3 scripts/build_site.py examples/manifest-2026.yaml --out ./site
# 3) 上线（需要 gh 已登录；仓库名自取）
python3 scripts/build_site.py examples/manifest-2026.yaml --out ./site --deploy-repo my-footprint
```

依赖：Python 3.9+、`PyYAML`、`Pillow`；上线需要 `gh`（GitHub CLI）已登录。

### 输入格式

YAML（字段最全）：

```yaml
title: Edward's 2026
home: 宜昌
focus: [成都, 上海]
places:
  - name: 宜昌
    images: [~/Pictures/travel2026/a.jpeg, ~/Pictures/travel2026/b.jpeg]
  - name: 成都
    images: [~/Pictures/travel2026/c.jpeg]
    visits: 4
    poi: 西南交通大学
  - name: 上海
    images_dir: ~/Pictures/travel2026/shanghai
    visits: 3
    poi: 上海大学
```

纯文本简写：

```
标题: Edward's 2026
起点: 宜昌
抵达: 成都=4, 上海=3
地名: 成都=西南交通大学, 上海=上海大学
a.jpg, b.jpg —— 成都
c.jpg —— 上海（3）
d.jpg —— 杭州 | 西湖
```

- 城市不认识？补 `lat: / lon:`，或直接给它在地图上的百分比坐标 `xy: [x%, y%]`。
- 想换底图？写 `map: /path/to/map.png`，并为每个地点给 `xy`（内置坐标拟合只适用于自带的手绘中国地图 `assets/map_china_chalk.jpg`）。

## 目录

```
SKILL.md                     Agent 用的操作手册（Hermes skill）
scripts/build_site.py        manifest → 站点（EXIF 日期、压缩、坐标拟合、data.js）
scripts/deploy_pages.py      站点目录 → GitHub Pages（gh api，无需本地 git）
templates/index.html         页面模板（自动标签避让、抽屉相册、灯箱）
assets/map_china_chalk.jpg   默认黑板手绘中国地图（1024×768）
examples/manifest-2026.yaml  完整示例：11 城 · 32 张照片
```

## 作为 Hermes skill 使用

把本目录放进 `~/.hermes/skills/creative/travel-footprint-map/`，之后对 Agent 说：
「用旅行足迹做一份网页：标题 xxx，这些照片分别在 xx/xx/xx，成都标抵达 4 次，上海加上海大学」即可。

## License

MIT
