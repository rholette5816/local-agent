import re

FENCE_LINE_RE = re.compile(r"^```[a-zA-Z0-9_+\-]*\s*$", re.MULTILINE)


def extract_code(raw):
    if not raw:
        return ""
    text = raw.strip()
    if "```" in text:
        parts = re.split(r"^```[a-zA-Z0-9_+\-]*\s*$", text, flags=re.MULTILINE)
        if len(parts) >= 3:
            text = parts[1].strip()
        else:
            text = FENCE_LINE_RE.sub("", text).strip()
    return text
