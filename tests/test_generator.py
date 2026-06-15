"""Tests for generator.py — page rendering, RSS, file output, build."""

import pytest
from datetime import date
from pathlib import Path
from md2blog.models import Post, SiteConfig, Template
from md2blog.generator import (
    render_post,
    render_index,
    generate_rss,
    discover_posts,
    build,
)


FIXTURES = Path(__file__).parent / "fixtures"


class TestRenderPost:
    """T4: render single post as full HTML5 page."""

    def test_render_post(self):
        post = Post("hello", "Hello", date(2026, 6, 10), "<p>body</p>", Path("x.md"))
        tpl = Template("<header>nav</header>", "<footer>end</footer>", "<article>", "</article>")
        result = render_post(post, tpl)

        assert "<!DOCTYPE html>" in result
        assert "<title>Hello</title>" in result
        assert "<h1>Hello</h1>" in result
        assert "<time" in result and "2026-06-10</time>" in result
        assert "<article>" in result
        assert "<p>body</p>" in result
        assert "</html>" in result
        assert "<header>nav</header>" in result
        assert "<footer>end</footer>" in result


class TestRenderIndex:
    """T5: render index page with post list."""

    def test_render_index(self):
        posts = [
            Post("a", "Post A", date(2026, 6, 12), "", Path("a.md")),
            Post("b", "Post B", date(2026, 6, 10), "", Path("b.md")),
        ]
        cfg = SiteConfig("Blog", "http://x.com", "desc")
        tpl = Template("<header>nav</header>", "<footer>end</footer>", "", "")
        result = render_index(posts, cfg, tpl)

        assert "Blog" in result
        assert "Post A" in result
        assert "Post B" in result
        # Post A (date 12) should appear before Post B (date 10)
        idx_a = result.index("Post A")
        idx_b = result.index("Post B")
        assert idx_a < idx_b

    def test_render_index_empty(self):
        """T11: empty posts raises ValueError."""
        tpl = Template("<h>", "</h>", "<a>", "</a>")
        with pytest.raises(ValueError):
            render_index([], SiteConfig("X", "http://x.com", "D"), tpl)


class TestGenerateRSS:
    """T6: generate valid RSS 2.0 XML."""

    def test_generate_rss(self):
        posts = [
            Post("a", "Post A", date(2026, 6, 12), "<p>A</p>", Path("a.md")),
        ]
        cfg = SiteConfig("My Blog", "https://example.com", "A blog description")
        result = generate_rss(posts, cfg)

        assert '<?xml version="1.0"' in result
        assert "<rss version=\"2.0\">" in result
        assert "<title>My Blog</title>" in result
        assert "<link>https://example.com</link>" in result
        assert "<description>A blog description</description>" in result
        assert "<item>" in result
        assert "<title>Post A</title>" in result

    def test_generate_rss_empty_posts(self):
        cfg = SiteConfig("X", "http://x.com", "D")
        with pytest.raises(ValueError):
            generate_rss([], cfg)

    def test_generate_rss_missing_config(self):
        """T14: missing required config raises ValueError."""
        posts = [Post("a", "A", date(2026, 1, 1), "", Path("a.md"))]
        cfg = SiteConfig("X", "", "")  # empty url
        with pytest.raises(ValueError):
            generate_rss(posts, cfg)


class TestDiscoverPosts:
    """T3: discover posts from directory."""

    def test_discover_posts(self):
        posts = discover_posts(FIXTURES)
        slugs = [p.slug for p in posts]
        assert "hello-world" in slugs
        assert "second-post" in slugs
        assert "no-frontmatter" in slugs

    def test_discover_posts_date_order(self):
        """T9: posts ordered by date descending, no-date posts last."""
        posts = discover_posts(FIXTURES)
        dates = [p.date for p in posts]
        # Posts with dates come before posts without dates
        none_indices = [i for i, d in enumerate(dates) if d is None]
        date_indices = [i for i, d in enumerate(dates) if d is not None]
        if none_indices and date_indices:
            assert max(date_indices) < min(none_indices)

    def test_discover_posts_nonexistent_dir(self):
        """T13: nonexistent directory raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            discover_posts(Path("/nonexistent/path/xyz"))


class TestBuild:
    """T7, T15, T16: end-to-end build process."""

    def test_build_output(self, tmp_path):
        output_dir = tmp_path / "output"
        cfg = SiteConfig("Test Blog", "https://test.com", "Test description")
        result = build(FIXTURES, output_dir, None, cfg)

        assert result > 0  # generated pages count
        assert (output_dir / "index.html").exists()
        assert (output_dir / "rss.xml").exists()
        # Each post gets its own directory
        post_dirs = list(output_dir.glob("posts/*/index.html"))
        assert len(post_dirs) == 4  # 4 fixture .md files

    def test_build_idempotent(self, tmp_path):
        """T16: consecutive builds produce same result, no residuals."""
        output_dir = tmp_path / "output"
        cfg = SiteConfig("Test Blog", "https://test.com", "Test description")

        build(FIXTURES, output_dir, None, cfg)
        files_after_first = set(
            str(p.relative_to(output_dir)) for p in output_dir.rglob("*") if p.is_file()
        )

        build(FIXTURES, output_dir, None, cfg)
        files_after_second = set(
            str(p.relative_to(output_dir)) for p in output_dir.rglob("*") if p.is_file()
        )

        assert files_after_first == files_after_second

    def test_build_nonexistent_input(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            build(Path("/nonexistent"), tmp_path / "out", None,
                  SiteConfig("X", "http://x.com", "D"))
