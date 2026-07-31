import datetime

from markdown import Markdown

from frontmatter import split_frontmatter
from pelican.readers import BaseReader
from pelican.utils import pelican_open


class YAMLMarkdownReader(BaseReader):
    """Markdown reader whose frontmatter is parsed as real YAML.

    Pelican's built-in MarkdownReader only understands flat `key: value`
    metadata (via python-markdown's meta extension), so nested structures
    (lists of dicts) aren't representable. This reader treats the region
    between the first two `---` lines as a YAML document, which lets
    metadata like `gallery` and `embeds` be native YAML lists.
    """

    enabled = bool(Markdown)
    file_extensions = ["md"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        settings = self.settings["MARKDOWN"]
        settings.setdefault("extension_configs", {})
        settings.setdefault("extensions", [])

    def read(self, source_path):
        with pelican_open(source_path) as text:
            raw_metadata, body = split_frontmatter(text)

        md = Markdown(**self.settings["MARKDOWN"])
        content = md.convert(body)

        formatted_fields = self.settings["FORMATTED_FIELDS"]
        metadata = {}
        for name, value in raw_metadata.items():
            name = name.lower()
            if isinstance(value, (datetime.date, datetime.datetime)):
                # YAML auto-parses ISO-like strings (e.g. our `date` field)
                # into datetime objects; Pelican's own date processor wants
                # a plain string to re-parse.
                value = str(value)
            if name in formatted_fields and isinstance(value, str):
                md.reset()
                value = md.convert(value)
            metadata[name] = self.process_metadata(name, value)

        return content, metadata

    def disabled_message(self) -> str:
        return "yaml_reader requires the 'markdown' and 'pyyaml' packages"
