import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from frontmatter import split_frontmatter  # noqa: E402
from markdown import Markdown  # noqa: E402

DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_data(name):
    """Read data/<name>.md frontmatter as a dict. Used for site-wide content
    (e.g. the resume) that isn't a Pelican article or page in its own right."""
    text = (DATA_DIR / f"{name}.md").read_text(encoding="utf-8")
    metadata, _ = split_frontmatter(text)
    return metadata


def _render_markdown(text):
    """Jinja filter: render one Markdown string inline, stripping the
    single wrapping <p> that python-markdown adds around short snippets
    like resume bullets."""
    if not text:
        return ""
    html = Markdown(output_format="html5").convert(text).strip()
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[len("<p>") : -len("</p>")]
    return html

AUTHOR = "Leif Kjos"
SITENAME = "Leif Kjos"
SITEURL = ""

PATH = "content"

TIMEZONE = "America/Los_Angeles"
DEFAULT_LANG = "en"

from yaml_reader import YAMLMarkdownReader  # noqa: E402

READERS = {"md": YAMLMarkdownReader}

DEFAULT_PAGINATION = False

JINJA_FILTERS = {"markdown": _render_markdown}
JINJA_GLOBALS = {"RESUME": _load_data("resume")}

THEME = "theme"

# Preserve the old Django site's /projects/<slug>/ URLs for SEO continuity.
ARTICLE_URL = "projects/{slug}/"
ARTICLE_SAVE_AS = "projects/{slug}/index.html"

# Portfolio images copied into content/images/ by scripts/import_content.py
STATIC_PATHS = ["images"]

# Single-page portfolio site: no tag/category/author/archive listing pages,
# no per-tag/category/author pages, and no Atom/RSS feeds.
DIRECT_TEMPLATES = ["index"]
CATEGORY_SAVE_AS = ""
TAG_SAVE_AS = ""
AUTHOR_SAVE_AS = ""
FEED_ALL_ATOM = None
CATEGORY_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None
TRANSLATION_FEED_ATOM = None
