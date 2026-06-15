"""Data models for md2blog — Post, SiteConfig, Template."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass
class Post:
    slug: str
    title: str
    date: date | None
    body_html: str
    source_path: Path


@dataclass
class SiteConfig:
    title: str
    url: str
    description: str
    author: str = ""
    language: str = "zh-CN"


@dataclass
class Template:
    header: str
    footer: str
    post_header: str
    post_footer: str
