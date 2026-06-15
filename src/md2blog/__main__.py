"""md2blog — Markdown to Blog static site generator."""

__version__ = "0.1.0"


def main():
    """CLI entry point."""
    import argparse
    from pathlib import Path

    from md2blog.generator import build
    from md2blog.models import SiteConfig

    parser = argparse.ArgumentParser(
        prog="md2blog",
        description="Generate a static blog from Markdown files.",
    )
    parser.add_argument(
        "input_dir",
        type=Path,
        help="Directory containing .md files",
    )
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory to write the generated site",
    )
    parser.add_argument(
        "--template-dir",
        type=Path,
        default=None,
        help="Custom template directory (header.html, footer.html, etc.)",
    )
    parser.add_argument(
        "--site-title",
        default="My Blog",
        help="Site title (default: 'My Blog')",
    )
    parser.add_argument(
        "--site-url",
        default="http://localhost:8000",
        help="Site base URL (default: 'http://localhost:8000')",
    )
    parser.add_argument(
        "--site-description",
        default="A blog.",
        help="Site description (default: 'A blog.')",
    )

    args = parser.parse_args()

    cfg = SiteConfig(
        title=args.site_title,
        url=args.site_url,
        description=args.site_description,
    )

    count = build(args.input_dir, args.output_dir, args.template_dir, cfg)
    print(f"Built {count} pages -> {args.output_dir.resolve()}")


if __name__ == "__main__":
    main()
