# Design — md2blog 架构设计

## 1. 模块分解

```
src/md2blog/
├── __init__.py       # 版本 + 公开 API
├── __main__.py       # CLI 入口 (argparse)
├── models.py         # Post, SiteConfig — 纯数据，无行为
├── parser.py         # front matter 解析 + markdown→HTML
├── generator.py      # 页面渲染 + RSS + 文件写入
└── default_template.py  # 默认 HTML/CSS 模板
```

### 依赖方向

```
__main__ → generator → parser → models
                ↓
         default_template
```

单向依赖，无循环。models.py 无任何内部依赖（底层模块）。

## 2. 数据模型

```
Post:
    slug: str           # 从文件名派生 (hello-world.md → hello-world)
    title: str          # front matter 中提取
    date: date | None   # front matter 中提取
    body_html: str      # markdown 转 HTML 后的正文
    source_path: Path   # 原始 .md 文件路径

SiteConfig:
    title: str
    url: str            # 站点根 URL
    description: str
    author: str = ""
    language: str = "zh-CN"

Template:
    header: str         # <!DOCTYPE html> 到 <body> 之间的内容
    footer: str         # </body> 到 </html> 之间的内容
    post_header: str    # 文章页 <article> 前的内容
    post_footer: str    # 文章页 </article> 后的内容
```

## 3. ADR — 架构决策记录

### ADR-1: Markdown 解析策略

**状态**: 已采纳

**背景**: 需要将 Markdown 转为 HTML，Python 标准库无内置 Markdown 解析器。

**决策**: 逐行状态机 + 正则表达式。
- 逐行读取，通过行首特征判断块类型（标题 `#`、代码块 ` ``` `、空行、段落）
- 行内元素（粗体、斜体、链接、图片、行内代码）用正则替换
- 不支持嵌套和内联 HTML

**备选方案**:

| 方案 | 优点 | 缺点 | 为何被拒绝 |
|------|------|------|-----------|
| 方案A: 逐行状态机 (已选) | 零依赖，代码量小（~80行），可测试 | 不支持表格/嵌套 | — |
| 方案B: 全正则一次替换 | 实现简单（~30行） | 代码块和行内元素的正则会互相干扰，边界bug多 | 测试证明会误匹配代码块内的 `#` 为标题 |
| 方案C: html.parser 二次解析 | 标准库 | 需要先把 md 转成某种中间格式，增加一层抽象 | 为了500行的总目标，额外抽象不值得 |

### ADR-2: 模板方案

**状态**: 已采纳

**决策**: Python `string.Template` + 预定义模板变量。
- 默认模板硬编码在 `default_template.py` 中
- 用户可通过 `--template-dir` 覆盖模板文件
- 模板变量: `$title`, `$date`, `$body`, `$site_title`, `$posts_list`, `$year`

**备选方案**:

| 方案 | 优点 | 缺点 | 为何被拒绝 |
|------|------|------|-----------|
| 方案A: string.Template (已选) | 标准库，安全（无代码执行），足够用 | 语法有限（只支持 `$var` 和 `${var}`） | — |
| 方案B: str.format() / f-string | 灵活 | 需要模板和代码耦合，用户不能自定义模板 | 破坏"用户可自定义模板"的需求 |
| 方案C: Jinja2 | 功能齐全 | 第三方依赖 | 破坏"零依赖"约束 |

### ADR-3: 文件写入策略

**状态**: 已采纳

**决策**: 全量清空+写入。每次 build 先删除 `output_dir` 下所有内容，再重新生成。

**理由**: 
- 100 篇文章规模下 < 0.5s，增量优化的收益为零
- 清空→写入保证无残留文件（不变量 #1）
- 实现简单，无需 diff/缓存逻辑

### ADR-4: 测试框架

**状态**: 已采纳

**决策**: `pytest` + fixture 数据目录。
- 测试依赖 pytest（唯一的开发依赖，不影响运行时零依赖）
- 测试 fixture 使用 `tests/fixtures/` 目录中的真实 .md 文件

**双路径策略**: 
- Primary path: 直接调用各模块的公开函数
- Fallback path: 不涉及外部 API（此项目无 API 依赖），双路径简化为"单元测试 + 集成测试"

## 4. 接口契约

### CLI 接口

```
python -m md2blog <input_dir> <output_dir> [options]

Options:
  --template-dir PATH    自定义模板目录
  --site-title STR       站点标题 (默认: "My Blog")
  --site-url STR         站点 URL (默认: "http://localhost:8000")
  --site-description STR 站点描述
```

### 默认模板结构

```html
<!-- default_template.py -->

HEADER = '''<!DOCTYPE html>
<html lang="{lang}">
<head>
    <meta charset="utf-8">
    <title>{title}</title>
    <link rel="alternate" type="application/rss+xml" href="{rss_url}">
    <style>
        body {{ max-width: 720px; margin: 0 auto; padding: 2rem 1rem;
               font-family: system-ui, sans-serif; line-height: 1.6; }}
        pre {{ background: #f5f5f5; padding: 1rem; overflow-x: auto; }}
        code {{ background: #f5f5f5; padding: 0.2em 0.4em; }}
        img {{ max-width: 100%; }}
    </style>
</head>
<body>
'''

FOOTER = '''
</body>
</html>
'''
```

## 5. 风险标注

| 风险 | 概率 | 影响 | 缓解措施 |
|------|:--:|:--:|------|
| Markdown 解析器对边缘语法处理不当 | 中 | 输出 HTML 有格式错误 | TDD 阶段用 10+ 边缘 case 覆盖，参考 CommonMark 规范 |
| Windows 路径 `\` 混入 URL | 中 | 生成的链接在 Linux 上无法访问 | `Path.as_posix()` 统一转换，集成测跨平台 |
| front matter 解析误吞正文 | 低 | 文章内容丢失 | T3 测试场景覆盖，property-based test |
| 中文文件名 slug 处理 | 低 | URL 中出现非 ASCII 字符 | 文件名 slug 化（仅保留 `[a-z0-9-]`） |

## 6. 预计代码量

| 模块 | 估计行数 |
|------|:--:|
| models.py | 30 |
| parser.py | 100 |
| generator.py | 140 |
| default_template.py | 60 |
| __main__.py | 50 |
| __init__.py | 10 |
| **合计** | **~390** |
