# MD2Blog — Markdown Static Site Generator

## 目标

将一目录下的 Markdown 文件转换为纯静态 HTML 博客站点。
解决"不需要数据库、不需要后端、用 Markdown 写博客并一键生成站点"的问题。

成功标准：
- 给定一个包含 `.md` 文件的目录，运行一条命令生成完整静态站点
- 生成产物包含：文章页、首页索引、RSS feed
- 零外部依赖（Python 标准库）

## 边界

### 范围内
- 递归扫描输入目录中所有 `.md` 文件
- 解析 Markdown 为 HTML（标准库实现，不依赖第三方库）
- 生成每篇文章的独立 HTML 页面
- 生成首页（文章列表，按日期倒序）
- 生成 RSS 2.0 feed
- 支持 YAML front matter（title, date）
- 自定义 HTML 模板（header/footer）
- CLI 入口：输入目录 + 输出目录参数

### 范围外
- Hot reload / 文件监听
- 标签/分类系统
- 分页
- 搜索
- 评论系统
- 图片处理
- 代码高亮

### 非功能性约束
- Python 3.10+ 标准库，零 pip install
- 单次运行时间 < 2s（100篇文章以内）
- 生成的 HTML 为合法的 HTML5
- 源文件 500 行以内

## 函数规格

### parse_front_matter(content: str) -> tuple[dict, str]
```
前置: content 为 .md 文件的完整文本内容
后置: 返回 (metadata_dict, body_text)
       若文件以 '---\n' 开头，解析 YAML-style front matter（title, date）
       若文件不以 '---\n' 开头，metadata 为空 dict，body 为全部内容
异常: 无——格式不完整时降级处理（当作无 front matter），不抛异常
幂等: 是
```

### markdown_to_html(body: str) -> str
```
前置: body 为纯文本 Markdown 内容
后置: 返回合法的 HTML5 片段
      支持: 标题(#), 段落, 粗体(**), 斜体(*), 链接, 图片, 行内代码, 代码块(```)
      不支持: 表格, 脚注, HTML 标签透传
异常: 无——无法解析的行原样输出 [text]，不抛异常
幂等: 是（多次调用同样输入得到同样输出）
```

### discover_posts(input_dir: Path) -> list[Post]
```
前置: input_dir 存在且为目录
后置: 返回 Post 列表，每个 Post 包含: slug, title, date, body_html, source_path
      文件按 date 降序排列
      date 缺失的排在最后
异常: FileNotFoundError — input_dir 不存在
幂等: 是（目录未变时）
```

### render_post(post: Post, template: Template) -> str
```
前置: post 有有效的 title, date, body_html
后置: 返回完整 HTML5 页面字符串
      包含 <!DOCTYPE html>, <html>, <head>, <body>
      标题注入到 <title> 和 <h1>
      日期格式化为 YYYY-MM-DD
异常: 无
```

### render_index(posts: list[Post], template: Template) -> str
```
前置: posts 非空
后置: 返回首页 HTML 字符串
      包含所有文章的链接列表（标题+日期）
      按日期降序
异常: ValueError — posts 为空列表
```

### generate_rss(posts: list[Post], site_config: dict) -> str
```
前置: posts 非空, site_config 包含 title, url, description
后置: 返回合法的 RSS 2.0 XML 字符串
      每个 post 为一个 <item>
异常: ValueError — posts 为空或 site_config 缺少必填字段
```

### build(input_dir: Path, output_dir: Path, template_dir: Path | None, site_config: dict) -> int
```
前置: input_dir 存在, output_dir 可创建, site_config 有 title+url+description
后置: output_dir 下生成完整静态站点
      - /posts/<slug>/index.html (#) 每篇文章
      - /index.html 首页
      - /rss.xml RSS feed
      返回生成的页面总数
异常: FileNotFoundError — input_dir 不存在
      OSError — output_dir 无法创建
```

## 不变量

1. 输出目录在下一次 build 前被清空（确保无残留文件）
2. 所有生成的 HTML 文件 encoding 为 UTF-8
3. 文件路径使用 `/` 分隔符（URL 标准），与操作系统无关
4. 同一输入始终产生相同的输出（确定性，无随机/时间戳差异）

## 测试场景推导

| ID | 场景类型 | 规格依据 | 输入 | 期望输出 |
|----|---------|---------|------|---------|
| T1 | 正常路径 | parse_front_matter §1 | 带有效 front matter 的 md 文件 | ({"title":"X","date":"2026-01-01"}, "body") |
| T2 | 正常路径 | markdown_to_html §2 | `# Hello` | `<h1>Hello</h1>` |
| T3 | 正常路径 | discover_posts §3 | 含 3 个 .md 的目录 | 3 个 Post, 按日期降序 |
| T4 | 正常路径 | render_post §4 | 有效 Post | 完整 HTML5 页面 |
| T5 | 正常路径 | render_index §5 | 2 个 Post | HTML 包含 2 个 `<li>` 链接 |
| T6 | 正常路径 | generate_rss §6 | 2 个 Post + 配置 | 合法 RSS 2.0 XML |
| T7 | 正常路径 | build §7 | 有效目录+配置 | 返回生成页面数, output_dir 含文件 |
| T8 | 边界 | §1 | 无 front matter 的 md 文件 | metadata 为空 dict, body 为原文 |
| T9 | 边界 | §1 | front matter 中缺 date | Post 排在列表最后 |
| T10 | 边界 | §2 | 空字符串 | 空字符串 |
| T11 | 边界 | §5 | posts 为空列表 | ValueError |
| T12 | 边界 | §2 | 包含不支持语法的 md（表格） | 降级保留原文，不崩溃 |
| T13 | 异常 | §3 | input_dir 不存在 | FileNotFoundError |
| T14 | 异常 | §6 | site_config 缺 url | ValueError |
| T15 | 不变量 | #2 #3 | Windows 环境运行 | 输出 HTML UTF-8, 路径 / 分隔 |
| T16 | 不变量 | #1 | 连续两次 build | 第二次结果覆盖第一次，无残留 |

## 项目结构（预期）

```
md2blog/
├── src/
│   └── md2blog/
│       ├── __init__.py
│       ├── __main__.py      # CLI 入口
│       ├── parser.py        # front matter + markdown 解析
│       ├── models.py        # Post, SiteConfig 数据类
│       ├── generator.py     # 页面生成 + RSS
│       └── templates/       # 默认模板
├── tests/
│   ├── test_parser.py
│   ├── test_models.py
│   └── test_generator.py
├── openspec/
│   └── changes/
│       └── proposal.md     # 本文件
└── README.md
```
