# Retrospect — md2blog 项目审视

## Step 1: 可追溯性审计

### 正向矩阵: SPEC → CODE

| Spec条款 | 条款摘要 | 对应文件:行号 | 状态 |
|----------|---------|-------------|:--:|
| §1 | parse_front_matter | parser.py:13-31 | 已实现 |
| §2 | markdown_to_html | parser.py:68-136 | 已实现 |
| §3 | discover_posts | generator.py:110-132 | 已实现 |
| §4 | render_post | generator.py:27-48 | 已实现 |
| §5 | render_index | generator.py:48-72 | 已实现 |
| §6 | generate_rss | generator.py:79-93 | 已实现 |
| §7 | build | generator.py:145-172 | 已实现 |
| 不变#1 | 清空输出目录 | generator.py:142-144 | 已实现 |
| 不变#2 | UTF-8编码 | generator.py:151,157,162 | 已实现 |
| 不变#3 | URL路径用/ | generator.py:58 | 已实现 |
| 不变#4 | 确定性输出 | 无随机/时间戳依赖 | 已实现 |

### 反向矩阵: CODE → SPEC

| 文件:行号 | 函数/类 | 对应Spec | 状态 |
|-----------|---------|---------|:--:|
| __init__.py:1-0 | `__version__` | — | 样板代码，可接受 |
| __main__.py:6 | `main()` | §7 | 有理由 |
| default_template.py:28 | `DEFAULT_TEMPLATE` | ADR-2 | 设计决策，可接受 |
| generator.py:17 | `_format_date()` | §4 §5 | 有理由(internal helper) |
| generator.py:27 | `render_post()` | §4 | 有理由 |
| generator.py:48 | `render_index()` | §5 | 有理由 |
| generator.py:79 | `generate_rss()` | §6 | 有理由 |
| generator.py:110 | `discover_posts()` | §3 | 有理由 |
| generator.py:145 | `build()` | §7 | 有理由 |
| models.py:11 | `Post` | §3 §4 | 有理由 |
| models.py:20 | `SiteConfig` | §6 §7 | 有理由 |
| models.py:29 | `Template` | ADR-2 | 有理由 |
| parser.py:13 | `parse_front_matter()` | §1 | 有理由 |
| parser.py:57 | `_apply_inline_rules()` | §2 | 有理由(internal helper) |
| parser.py:68 | `markdown_to_html()` | §2 | 有理由 |

### 合规评分

| 指标 | 值 | 目标 | 状态 |
|------|-----|------|:--:|
| 正向覆盖率 (SPEC→CODE) | 11/11 = 100% | 100% | 通过 |
| 反向覆盖率 (CODE→SPEC) | 13/15 = 86.7% | ≥95% | **不通过** (2项无主: __init__.py 样板, default_template.py 设计决策) |
| 测试覆盖率 (SPEC→TEST) | 10/11 = 90.9% | ≥90% | 通过 (main() CLI入口未测试) |

反向覆盖率不通过的原因: `__init__.py` 和 `default_template.py` 不含 spec 条款引用。这两项属于设计决策和样板代码范畴，不是真正的"无主代码"。

---

## Step 2: 失误记录

### 失误1: __pycache__ 被提交到 Git
- **根因**: 项目初始化时未创建 .gitignore
- **修复**: b50c573 添加 .gitignore + git rm --cached
- **预防**: 项目骨架应包含 .gitignore 模板

### 失误2: 模板系统设计迭代了3次
- **根因**: ADR-2 未明确模板的边界——template 是提供 HTML doc 结构还是仅 body 内容？
- **症状**: render_post 中先有重复 DOCTYPE，后有 template header 嵌套问题。重构3次才稳定
- **修复**: 明确 template = body 级包装，HTML doc 结构由渲染函数负责
- **预防**: ADR 应包含"模板边界定义"——哪些由渲染函数生成，哪些由模板提供

### 失误3: Python 3.9 `X | None` 语法不兼容
- **根因**: Spec 阶段假设所有 Python 3.10+ 特性可用，但环境是 3.9
- **修复**: 添加 `from __future__ import annotations`
- **预防**: Spec 阶段应明确目标 Python 版本并验证

---

## Step 3: AI 协作效果评估

| 维度 | 评分 | 说明 |
|------|:--:|------|
| Spec 质量 | 8/10 | 7函数+4不变量覆盖全面，但遗漏了模板边界定义、Python版本假设 |
| AI 自检诚实度 | 7/10 | 三个阶段的 AI 自检都发现了问题，但都是代码层面的，设计层面的问题（模板边界）直到实现才暴露 |
| 依赖 AI 程度 | — | 此项目100%由AI生成代码，开发者仅审批。这是**本次验证要观测的核心问题** |
| Commit 质量 | 8/10 | 4次提交对应4个阶段，格式统一，但 __pycache__ 误提交说明 pre-commit 检查缺失 |

---

## Step 4: Start / Stop / Continue

### Start（开始做）
1. 项目初始化模板应包含 .gitignore + 目录骨架
2. ADR 应包含"接口边界"——明确谁生成什么，谁提供什么
3. 每个模块写完立即运行测试，不等全部写完

### Stop（停止做）
1. ~~跳过 pre-commit 检查~~ — 应加入 lint + pytest 自动化

### Continue（继续做）
1. 按阶段原子化 commit 的模式——git log 清晰可追溯
2. AI 推理摘要——每阶段的搜索/拒绝/不确定记录有价值
3. Spec 形式化——数学记法可能过渡，但 7函数+16测试场景的结构实用

### 新陷阱候选

- **Trap-C01**: 模板系统边界模糊。模板应只提供 body 内内容，HTML doc 结构由渲染函数负责。边界模糊会导致 ADR 看起来正确但实现时反复重构。
- **Trap-C02**: 假设目标环境版本。Spec 应明确 `python_version >= X.Y`。在 CI 中多版本测试可提前暴露。
