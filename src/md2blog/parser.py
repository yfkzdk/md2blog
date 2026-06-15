"""Markdown parser — front matter extraction + markdown-to-HTML conversion.

Zero dependencies beyond Python stdlib. Uses a line-by-line state machine for
block-level elements and regex substitutions for inline elements.
"""

import re
import html as _html


# ── Front matter ────────────────────────────────────────────────────────────

def parse_front_matter(content: str) -> tuple[dict, str]:
    """Extract YAML-style front matter from markdown content.

    Returns (metadata_dict, body_text). Front matter is delimited by --- on
    its own line at the start of the file. Malformed front matter degrades
    gracefully: the content is returned as-is with empty metadata.

    Pre:  content is a string (possibly empty)
    Post: returns (dict, str); dict keys are lowercase; body preserves original
          line endings
    """
    if not content.startswith("---\n"):
        return {}, content

    parts = content.split("\n---", 1)
    if len(parts) < 2:
        return {}, content

    header_block = parts[0][4:]  # strip leading "---\n"
    body = parts[1].lstrip("\n")

    meta = {}
    for line in header_block.strip().split("\n"):
        if ":" in line:
            key, _, value = line.partition(":")
            meta[key.strip().lower()] = value.strip()

    return meta, body


# ── Inline elements ─────────────────────────────────────────────────────────

_INLINE_RULES: list[tuple[str, str]] = [
    # order matters: code before other inline so backticks inside aren't
    # mistaken for other syntax
    (r"``(.+?)``", r"<code>\1</code>"),          # double-backtick code
    (r"`(.+?)`", r"<code>\1</code>"),             # single-backtick code
    (r"!\[([^\]]*)\]\(([^)]+)\)", r'<img src="\2" alt="\1">'),  # image
    (r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>'),       # link
    (r"\*\*(.+?)\*\*", r"<strong>\1</strong>"),    # bold
    (r"\*(.+?)\*", r"<em>\1</em>"),                # italic
]


def _apply_inline_rules(text: str) -> str:
    """Apply inline formatting rules to a single line of text."""
    # Escape HTML first
    text = _html.escape(text, quote=False)
    for pattern, replacement in _INLINE_RULES:
        text = re.sub(pattern, replacement, text)
    return text


# ── Block-level parsing ─────────────────────────────────────────────────────

def markdown_to_html(body: str) -> str:
    """Convert markdown body text to HTML.

    Pre:  body is a string (possibly empty or multi-line)
    Post: returns HTML5 fragment as a string; never raises
          unsupported markdown constructs pass through as escaped text

    Supported: headings (#), paragraphs, **bold**, *italic*, `code`,
               ```code blocks```, [links](url), ![images](url)
    Not supported: tables, footnotes, raw HTML passthrough
    """
    lines = body.split("\n")
    result: list[str] = []
    in_code_block = False
    code_block_lines: list[str] = []
    paragraph_lines: list[str] = []

    def flush_paragraph():
        nonlocal paragraph_lines
        if paragraph_lines:
            text = " ".join(paragraph_lines)
            text = _apply_inline_rules(text)
            result.append(f"<p>{text}</p>")
            paragraph_lines = []

    for line in lines:
        # Code block boundary
        if line.startswith("```"):
            if not in_code_block:
                flush_paragraph()
                in_code_block = True
                code_block_lines = []
            else:
                code_text = "\n".join(code_block_lines)
                escaped = _html.escape(code_text)
                result.append(f"<pre><code>{escaped}\n</code></pre>")
                in_code_block = False
                code_block_lines = []
            continue

        if in_code_block:
            code_block_lines.append(line)
            continue

        # Heading
        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            flush_paragraph()
            level = len(heading_match.group(1))
            text = _apply_inline_rules(heading_match.group(2))
            result.append(f"<h{level}>{text}</h{level}>")
            continue

        # Blank line — end current paragraph
        if line.strip() == "":
            flush_paragraph()
            continue

        # Regular paragraph line
        paragraph_lines.append(line)

    # End of input: flush any remaining content
    if in_code_block:
        code_text = "\n".join(code_block_lines)
        escaped = _html.escape(code_text)
        result.append(f"<pre><code>{escaped}\n</code></pre>")
    flush_paragraph()

    return "\n".join(result)
