"""Tests for models.py — Post, SiteConfig, Template data classes."""

import pytest
from datetime import date
from pathlib import Path

from md2blog.models import Post, SiteConfig, Template


class TestPost:
    def test_post_creation(self):
        post = Post(
            slug="hello-world",
            title="Hello World",
            date=date(2026, 6, 10),
            body_html="<p>content</p>",
            source_path=Path("/tmp/hello-world.md"),
        )
        assert post.slug == "hello-world"
        assert post.title == "Hello World"
        assert post.date == date(2026, 6, 10)

    def test_post_equality(self):
        p1 = Post("a", "A", date(2026, 1, 1), "", Path("a.md"))
        p2 = Post("a", "A", date(2026, 1, 1), "", Path("a.md"))
        assert p1 == p2

    def test_post_no_date(self):
        post = Post("no-date", "No Date", None, "<p>x</p>", Path("no-date.md"))
        assert post.date is None


class TestSiteConfig:
    def test_valid_config(self):
        cfg = SiteConfig(
            title="My Blog",
            url="https://example.com",
            description="A blog.",
        )
        assert cfg.title == "My Blog"
        assert cfg.url == "https://example.com"

    def test_defaults(self):
        cfg = SiteConfig(title="T", url="http://x.com", description="D")
        assert cfg.author == ""
        assert cfg.language == "zh-CN"


class TestTemplate:
    def test_template_defaults(self):
        t = Template(
            header="<h>",
            footer="</h>",
            post_header="<a>",
            post_footer="</a>",
        )
        assert "<h>" in t.header
        assert "</h>" in t.footer
