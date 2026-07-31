import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from frontmatter import split_frontmatter  # noqa: E402
from markdown import Markdown  # noqa: E402

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent / "data"


def _load_data(name):
    """Read data/<name>.md frontmatter as a dict. Used for site-wide content
    (e.g. the resume) that isn't a Pelican article or page in its own right."""
    text = (DATA_DIR / f"{name}.md").read_text(encoding="utf-8")
    metadata, _ = split_frontmatter(text)
    return metadata


def _load_data_body(name):
    """Read data/<name>.md and render its Markdown body (not the
    frontmatter) to HTML. Used for flowing prose sections like About."""
    text = (DATA_DIR / f"{name}.md").read_text(encoding="utf-8")
    _, body = split_frontmatter(text)
    return Markdown(output_format="html5").convert(body)


def _lastmod(item):
    """Jinja filter: the date that should drive sitemap <lastmod> — the
    Modified: front matter field if present, else the content's date.
    Never filesystem mtime, since Cloudflare clones fresh on every build."""
    return item.modified if getattr(item, "modified", None) else item.date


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


PROJECT_ORDER = _load_data("project_order").get("order", [])


def _order_by_slug_list(articles, slugs):
    """Jinja filter: sort articles by their position in a slug list (e.g.
    PROJECT_ORDER), instead of a per-article order field. Articles whose
    slug is missing from the list are appended alphabetically, with a
    build warning, rather than failing the build."""
    position = {slug: i for i, slug in enumerate(slugs)}
    known = sorted(
        (a for a in articles if a.slug in position), key=lambda a: position[a.slug]
    )
    unknown = [a for a in articles if a.slug not in position]
    if unknown:
        logger.warning(
            "Projects missing from data/project_order.md (appended "
            "alphabetically): %s",
            ", ".join(sorted(a.slug for a in unknown)),
        )
    return known + sorted(unknown, key=lambda a: a.title)


AUTHOR = "Leif Kjos"
SITENAME = "Leif Kjos"
SITEURL = ""

PATH = "content"

TIMEZONE = "America/Los_Angeles"
DEFAULT_LANG = "en"

from yaml_reader import YAMLMarkdownReader  # noqa: E402

READERS = {"md": YAMLMarkdownReader}

DEFAULT_PAGINATION = False

JINJA_FILTERS = {
    "markdown": _render_markdown,
    "project_order": _order_by_slug_list,
    "lastmod": _lastmod,
}
JINJA_GLOBALS = {
    "RESUME": _load_data("resume"),
    "PROJECT_ORDER": PROJECT_ORDER,
    "ABOUT": _load_data_body("about"),
    "SKILLS": _load_data("skills"),
    "SERVICES": _load_data("services"),
}

THEME = "theme"

# Preserve the old Django site's /projects/<slug>/ URLs for SEO continuity.
ARTICLE_URL = "projects/{slug}/"
ARTICLE_SAVE_AS = "projects/{slug}/index.html"

# Portfolio images copied into content/images/ by scripts/import_content.py
STATIC_PATHS = ["images", "extra/robots.txt", "extra/_redirects"]

# Serve these at the site root instead of under their content/ path.
EXTRA_PATH_METADATA = {
    "extra/robots.txt": {"path": "robots.txt"},
    "extra/_redirects": {"path": "_redirects"},
}

# Single-page portfolio site: no tag/category/author/archive listing pages,
# no per-tag/category/author pages, and no Atom/RSS feeds.
DIRECT_TEMPLATES = ["index", "sitemap"]
SITEMAP_SAVE_AS = "sitemap.xml"
CATEGORY_SAVE_AS = ""
TAG_SAVE_AS = ""
AUTHOR_SAVE_AS = ""
FEED_ALL_ATOM = None
CATEGORY_FEED_ATOM = None
AUTHOR_FEED_ATOM = None
AUTHOR_FEED_RSS = None
TRANSLATION_FEED_ATOM = None
