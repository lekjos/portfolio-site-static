# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "markdownify",
#   "pyyaml",
# ]
# ///
"""One-shot import of Django `Main` app dumpdata JSON into Pelican content.

Reads ../../portfolio-site/main_content.json (dumpdata of the Project/Image/
Embed models) and ../../portfolio-site/PortfolioSite/media/images/, and
writes one Markdown file per project into content/projects/, plus copies
referenced images into content/images/. Project order lives in
data/project_order.md (a single ordered slug list), not per-file, so this
script only creates that file if it's missing -- it never overwrites manual
reordering on a rerun.

Run with: uv run scripts/import_content.py
"""

import datetime
import json
import re
import shutil
from pathlib import Path

import yaml
from markdownify import markdownify

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DJANGO_ROOT = PROJECT_ROOT.parent / "portfolio-site"
JSON_PATH = DJANGO_ROOT / "main_content.json"
MEDIA_IMAGES_DIR = DJANGO_ROOT / "PortfolioSite" / "media" / "images"

CONTENT_DIR = PROJECT_ROOT / "content"
PROJECTS_DIR = CONTENT_DIR / "projects"
OUT_IMAGES_DIR = CONTENT_DIR / "images"
PROJECT_ORDER_PATH = PROJECT_ROOT / "data" / "project_order.md"

# Tags markdownify can round-trip faithfully for this dataset's HTML. Anything
# outside this set falls back to raw HTML rather than an approximated
# conversion.
ALLOWED_TAGS = {
    "p", "a", "ul", "ol", "li", "strong", "b", "em", "i", "br",
    "h1", "h2", "h3", "h4", "h5", "h6", "blockquote", "code", "pre", "img",
}

TAG_RE = re.compile(r"<\s*/?\s*([a-zA-Z0-9]+)")


def _yaml_str_presenter(dumper, data):
    if "\n" in data:
        return dumper.represent_scalar("tag:yaml.org,2002:str", data, style="|")
    return dumper.represent_scalar("tag:yaml.org,2002:str", data)


yaml.add_representer(str, _yaml_str_presenter, Dumper=yaml.SafeDumper)


def load_dumpdata(path):
    """dumpdata JSON here is preceded by a couple of stray log lines."""
    with open(path, encoding="utf-8") as f:
        lines = f.readlines()
    start = next(i for i, l in enumerate(lines) if l.strip().startswith("["))
    return json.loads("".join(lines[start:]))


def html_tags_used(html):
    return {m.group(1).lower() for m in TAG_RE.finditer(html)}


def convert_html(html, label, lossy_log):
    """Convert HTML to Markdown, or fall back to raw HTML if it contains
    tags we can't confidently round-trip."""
    if not html:
        return ""
    unknown = html_tags_used(html) - ALLOWED_TAGS
    if unknown:
        lossy_log.append(f"{label}: kept as raw HTML (unsupported tags: {sorted(unknown)})")
        return html
    return markdownify(html, heading_style="ATX").strip()


def parse_date(iso_str):
    dt = datetime.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def parse_tags(keywords):
    if not keywords:
        return None
    seen = []
    for kw in keywords.split(","):
        kw = kw.strip()
        if kw and kw not in seen:
            seen.append(kw)
    return seen or None


def build_media_index(media_dir):
    """basename.lower() -> actual on-disk filename, for case-insensitive lookup."""
    index = {}
    for path in media_dir.iterdir():
        if path.is_file():
            index[path.name.lower()] = path.name
    return index


def main():
    data = load_dumpdata(JSON_PATH)

    projects = [d for d in data if d["model"] == "Main.project"]
    images_by_pk = {d["pk"]: d["fields"] for d in data if d["model"] == "Main.image"}
    embeds_by_pk = {d["pk"]: d["fields"] for d in data if d["model"] == "Main.embed"}

    media_index = build_media_index(MEDIA_IMAGES_DIR)

    PROJECTS_DIR.mkdir(parents=True, exist_ok=True)
    OUT_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

    lossy_log = []
    missing_files = []
    case_mismatches = []
    copied_images = set()
    published_count = 0
    draft_count = 0
    projects_written = 0
    ordered_slugs = []

    for project in sorted(projects, key=lambda p: p["fields"]["order"]):
        f = project["fields"]
        slug = f["slug"]
        ordered_slugs.append(slug)

        metadata = {}
        metadata["title"] = f["title"]
        metadata["slug"] = slug
        metadata["date"] = parse_date(f["last_modified"])
        metadata["status"] = "published" if f["published"] else "draft"
        if f["published"]:
            published_count += 1
        else:
            draft_count += 1

        if f.get("short_description"):
            metadata["summary"] = f["short_description"]

        tags = parse_tags(f.get("keywords"))
        if tags:
            metadata["tags"] = tags

        # --- gallery ---
        image_pks = f.get("images") or []
        images = sorted(
            (images_by_pk[pk] for pk in image_pks), key=lambda img: img["order"]
        )
        gallery = []
        for img in images:
            declared_name = Path(img["image"]).name
            actual_name = media_index.get(declared_name.lower())
            if actual_name is None:
                missing_files.append(f"{slug}: {img['image']} (referenced by image {img['title']!r})")
                continue
            if actual_name != declared_name:
                case_mismatches.append(f"{slug}: {img['image']} -> images/{actual_name}")

            src = MEDIA_IMAGES_DIR / actual_name
            dst = OUT_IMAGES_DIR / actual_name
            shutil.copy2(src, dst)
            copied_images.add(actual_name)

            gallery.append(
                {
                    "image": f"images/{actual_name}",
                    "title": img["title"],
                    "caption": convert_html(
                        img.get("caption", ""), f"{slug} image {img['title']!r} caption", lossy_log
                    ),
                }
            )
        metadata["gallery"] = gallery

        # --- embeds ---
        embed_pks = f.get("embeds") or []
        embeds = sorted(
            (embeds_by_pk[pk] for pk in embed_pks), key=lambda e: e["order"]
        )
        metadata["embeds"] = [
            {"title": e["title"], "html": e["html"]} for e in embeds
        ]

        body = convert_html(f["description"], f"{slug} description", lossy_log)

        frontmatter = yaml.dump(
            metadata,
            Dumper=yaml.SafeDumper,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
        )
        out_path = PROJECTS_DIR / f"{slug}.md"
        out_path.write_text(f"---\n{frontmatter}---\n\n{body}\n", encoding="utf-8")
        projects_written += 1

    if PROJECT_ORDER_PATH.exists():
        order_note = f"{PROJECT_ORDER_PATH} already exists; left untouched (manual reordering preserved)."
    else:
        PROJECT_ORDER_PATH.parent.mkdir(parents=True, exist_ok=True)
        order_yaml = yaml.dump(
            {"title": "Project Order", "order": ordered_slugs},
            Dumper=yaml.SafeDumper,
            sort_keys=False,
            allow_unicode=True,
            default_flow_style=False,
        )
        PROJECT_ORDER_PATH.write_text(f"---\n{order_yaml}---\n", encoding="utf-8")
        order_note = f"Created {PROJECT_ORDER_PATH} from Project.order."

    # --- summary ---
    print()
    print("=== Import summary ===")
    print(f"Projects written: {projects_written} ({published_count} published, {draft_count} draft)")
    print(f"Images copied: {len(copied_images)}")
    print(order_note)
    print()
    if case_mismatches:
        print(f"Case-insensitive filename matches ({len(case_mismatches)}):")
        for m in case_mismatches:
            print(f"  - {m}")
    else:
        print("No case mismatches.")
    print()
    if missing_files:
        print(f"MISSING media files ({len(missing_files)}):")
        for m in missing_files:
            print(f"  - {m}")
    else:
        print("No missing media files.")
    print()
    if lossy_log:
        print(f"Lossy / raw-HTML-fallback conversions ({len(lossy_log)}):")
        for l in lossy_log:
            print(f"  - {l}")
    else:
        print("No lossy conversions; all HTML converted cleanly to Markdown.")


if __name__ == "__main__":
    main()
