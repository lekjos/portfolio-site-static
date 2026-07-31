import yaml


def split_frontmatter(text):
    """Split a `---`-delimited YAML frontmatter block from the body of a
    text file. Returns (metadata_dict, body_str)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            metadata = yaml.safe_load("\n".join(lines[1:i])) or {}
            body = "\n".join(lines[i + 1 :])
            return metadata, body
    return {}, text
