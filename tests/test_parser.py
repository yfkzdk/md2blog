"""Tests for parser.py — front matter + markdown→HTML conversion."""

from md2blog.parser import parse_front_matter, markdown_to_html


class TestParseFrontMatter:
    """T1, T8: front matter parsing."""

    def test_valid_front_matter(self):
        """T1: file with valid front matter returns (metadata, body)."""
        content = "---\ntitle: Hello\ndate: 2026-01-01\n---\n\nBody text."
        meta, body = parse_front_matter(content)

        assert meta == {"title": "Hello", "date": "2026-01-01"}
        assert body.strip() == "Body text."

    def test_no_front_matter(self):
        """T8: file without front matter returns empty dict and full body."""
        content = "Just some text.\nNo dashes here."
        meta, body = parse_front_matter(content)

        assert meta == {}
        assert body == content

    def test_malformed_front_matter(self):
        """Front matter with missing closing --- is treated as no front matter."""
        content = "---\ntitle: Broken\n\nBody."
        meta, body = parse_front_matter(content)

        assert meta == {} or meta == {"title": "Broken"}
        # Should not crash

    def test_empty_file(self):
        """Empty input returns empty metadata and body."""
        meta, body = parse_front_matter("")
        assert meta == {}
        assert body == ""


class TestMarkdownToHTML:
    """T2, T10, T12: markdown→HTML conversion."""

    def test_heading(self):
        """T2: # heading → <h1>."""
        assert markdown_to_html("# Hello") == "<h1>Hello</h1>"

    def test_paragraph(self):
        """Plain text is wrapped in <p>."""
        result = markdown_to_html("A paragraph.")
        assert "<p>" in result and "A paragraph." in result

    def test_bold_and_italic(self):
        """**bold** → <strong>, *italic* → <em>."""
        result = markdown_to_html("This is **bold** and *italic*.")
        assert "<strong>bold</strong>" in result
        assert "<em>italic</em>" in result

    def test_link(self):
        """[text](url) → <a href='url'>text</a>."""
        result = markdown_to_html("A [link](https://example.com) here.")
        assert "<a href=\"https://example.com\">link</a>" in result

    def test_image(self):
        """![alt](url) → <img src='url' alt='alt'>."""
        result = markdown_to_html("An ![img](photo.jpg).")
        assert "<img src=\"photo.jpg\" alt=\"img\">" in result

    def test_inline_code(self):
        """`code` → <code>code</code>."""
        result = markdown_to_html("Use `print()` to log.")
        assert "<code>print()</code>" in result

    def test_code_block(self):
        """``` block → <pre><code> block.</code></pre>."""
        result = markdown_to_html("```python\nprint()\n```")
        assert "<pre><code>" in result
        assert "print()" in result
        assert "</code></pre>" in result

    def test_empty_string(self):
        """T10: empty input returns empty string."""
        assert markdown_to_html("") == ""

    def test_multiple_paragraphs(self):
        """Paragraphs separated by blank line produce separate <p> tags."""
        result = markdown_to_html("Para 1.\n\nPara 2.")
        assert result.count("<p>") == 2
        assert result.count("</p>") == 2

    def test_no_double_escape(self):
        """Already-escaped content is not double-escaped."""
        result = markdown_to_html("x < 5 & y > 3")
        assert "&amp;lt;" not in result
