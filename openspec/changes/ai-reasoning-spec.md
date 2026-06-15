# AI 推理摘要 — Spec 阶段

## 我搜索了什么
- 关键词: "static site generator python stdlib", "makesite.py", "md2blog zero dependency"
- 来源1: [makesite.py](https://github.com/sunainapai/makesite) — 130行，使用字符串Template，无依赖
- 来源2: [md2blog](https://github.com/caishen-ai/caishen-blog) — 350行，零依赖，含RSS+sitemap
- 来源3: [build-your-own-x Static Site Generator](https://github.com/danistefanovic/build-your-own-x) — 教程汇总
- 来源4: Python 3.10+ 标准库文档 — `html` 模块、`pathlib`、`argparse`、`xml.etree.ElementTree`

## 我拒绝了什么方案
1. **用 Python-Markdown 第三方库** → 拒绝。破坏"零依赖"约束。标准库的 `html.escape` + 正则/手动解析足够覆盖目标语法。
2. **用 Jinja2 模板引擎** → 拒绝。同样是第三方依赖。Python 的 `string.Template` 和 f-string 足够用。
3. **支持 GFM 表格** → 拒绝。表格解析逻辑复杂（≥100行），放入范围外。
4. **增量构建** → 拒绝。全量构建在100篇文章规模下足够快（<1s），引入增量逻辑会加 ~200 行代码且容易出缓存不一致的 bug。

## 我不确定什么
1. **markdown_to_html 的自实现范围**: 支持的语法边界（标题/粗体/斜体/链接/图片/代码块）我列了6种，但实现时可能发现某一种需要多行正则或状态机，会让代码膨胀。建议先实现4种核心语法（标题/段落/粗体/链接），其余按需迭代。
2. **front matter 解析的健壮性**: YAML 的子集解析用正则够不够？如果遇到 `title: "包含:冒号"` 这种边缘情况，简单的 split(':') 会出错。建议在 TDD 阶段用 property-based testing 覆盖。
3. **Windows 路径 vs URL 路径**: 不变量 #3 要求所有路径用 `/`，但 Windows 的 `pathlib.Path` 输出 `\`。需要显式转换，可能在 discover_posts 和 build 之间出现路径不一致。这是跨平台 bug 的高发区。
