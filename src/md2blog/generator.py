"""Site generator — page rendering, RSS generation, file output."""

from __future__ import annotations

import shutil
from datetime import date
from pathlib import Path
from xml.etree.ElementTree import Element, SubElement, tostring

from md2blog.models import Post, SiteConfig, Template
from md2blog.parser import parse_front_matter, markdown_to_html
from md2blog.default_template import DEFAULT_TEMPLATE


# ── Page rendering ──────────────────────────────────────────────────────────

def _format_date(d: date | None) -> str:
    if d is None:
        return ""
    return d.strftime("%Y-%m-%d")


_DOCTYPE = "<!DOCTYPE html>\n"
_HTML_HEAD = '<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n'


def render_post(post: Post, tpl: Template) -> str:
    """Render a single post as a complete HTML5 page."""
    date_str = _format_date(post.date)
    parts = [
        _DOCTYPE,
        _HTML_HEAD,
        f"<title>{post.title}</title>\n</head>\n<body>",
        tpl.header,
        tpl.post_header,
        f"<h1>{post.title}</h1>",
        f'<time datetime="{date_str}">{date_str}</time>' if date_str else "",
        "<article>",
        post.body_html,
        "</article>",
        tpl.post_footer,
        tpl.footer,
        "</body>\n</html>",
    ]
    return "\n".join(p for p in parts if p)


def render_index(posts: list[Post], cfg: SiteConfig, tpl: Template) -> str:
    """Render index page listing all posts. Raises ValueError if empty."""
    if not posts:
        raise ValueError("posts list must not be empty")

    items = []
    for post in posts:
        date_str = _format_date(post.date)
        items.append(
            f'<li><a href="posts/{post.slug}/">{post.title}</a>'
            f" <time>{date_str}</time></li>"
        )

    parts = [
        _DOCTYPE,
        _HTML_HEAD,
        f"<title>{cfg.title}</title>\n</head>\n<body>",
        tpl.header,
        f"<h1>{cfg.title}</h1>",
        f"<p>{cfg.description}</p>",
        "<ul>",
        "\n".join(items),
        "</ul>",
        tpl.footer,
        "</body>\n</html>",
    ]
    return "\n".join(parts)


# ── RSS generation ──────────────────────────────────────────────────────────

def generate_rss(posts: list[Post], cfg: SiteConfig) -> str:
    """Generate RSS 2.0 XML feed. Raises ValueError if posts empty or cfg invalid."""
    if not posts:
        raise ValueError("posts list must not be empty")
    if not cfg.url or not cfg.title or not cfg.description:
        raise ValueError("SiteConfig must have title, url, and description")

    rss = Element("rss", version="2.0")
    channel = SubElement(rss, "channel")
    SubElement(channel, "title").text = cfg.title
    SubElement(channel, "link").text = cfg.url
    SubElement(channel, "description").text = cfg.description
    if cfg.language:
        SubElement(channel, "language").text = cfg.language

    for post in posts:
        item = SubElement(channel, "item")
        SubElement(item, "title").text = post.title
        SubElement(item, "link").text = f"{cfg.url.rstrip('/')}/posts/{post.slug}/"
        SubElement(item, "guid").text = post.slug
        if post.date:
            SubElement(item, "pubDate").text = post.date.strftime(
                "%a, %d %b %Y 00:00:00 +0000"
            )
        SubElement(item, "description").text = post.body_html

    return '<?xml version="1.0" encoding="UTF-8"?>\n' + tostring(rss, encoding="unicode")


# ── Post discovery ──────────────────────────────────────────────────────────

def discover_posts(input_dir: Path) -> list[Post]:
    """Discover .md files in input_dir, parse into Posts sorted by date desc."""
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    posts = []
    for md_file in sorted(input_dir.rglob("*.md")):
        if md_file.name in ("README.md", "readme.md"):
            continue
        content = md_file.read_text(encoding="utf-8")
        meta, body = parse_front_matter(content)
        slug = md_file.stem
        title = meta.get("title", slug.replace("-", " ").title())
        date_str = meta.get("date")
        post_date = None
        if date_str:
            try:
                post_date = date.fromisoformat(date_str)
            except ValueError:
                pass
        body_html = markdown_to_html(body)
        posts.append(Post(
            slug=slug,
            title=title,
            date=post_date,
            body_html=body_html,
            source_path=md_file,
        ))

    posts.sort(key=lambda p: (p.date is None, -(p.date or date.min).toordinal()))
    return posts


# ── Build ───────────────────────────────────────────────────────────────────

def build(
    input_dir: Path,
    output_dir: Path,
    template_dir: Path | None,
    cfg: SiteConfig,
) -> int:
    """Build complete static site. Returns number of pages generated."""
    if not input_dir.exists():
        raise FileNotFoundError(f"Input directory not found: {input_dir}")

    tpl = DEFAULT_TEMPLATE
    if template_dir and template_dir.exists():
        tpl = Template(
            header=(template_dir / "header.html").read_text(encoding="utf-8"),
            footer=(template_dir / "footer.html").read_text(encoding="utf-8"),
            post_header=(template_dir / "post_header.html").read_text(encoding="utf-8"),
            post_footer=(template_dir / "post_footer.html").read_text(encoding="utf-8"),
        )

    posts = discover_posts(input_dir)

    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    count = 0

    posts_dir = output_dir / "posts"
    for post in posts:
        post_dir = posts_dir / post.slug
        post_dir.mkdir(parents=True, exist_ok=True)
        html = render_post(post, tpl)
        (post_dir / "index.html").write_text(html, encoding="utf-8")
        count += 1

    index_html = render_index(posts, cfg, tpl)
    (output_dir / "index.html").write_text(index_html, encoding="utf-8")
    count += 1

    if posts:
        rss_xml = generate_rss(posts, cfg)
        (output_dir / "rss.xml").write_text(rss_xml, encoding="utf-8")
        count += 1

    return count
