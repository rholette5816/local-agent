import ast
from pathlib import Path
import config


def validate(new_content, original_content, task, target_path):
    if not new_content or not new_content.strip():
        return False, "empty output"

    new_lines = new_content.count("\n") + 1
    action = task["action"]

    if action == "modify" and original_content:
        orig_lines = original_content.count("\n") + 1
        ratio = new_lines / max(orig_lines, 1)
        min_ratio = task.get("min_line_ratio", config.MIN_LINE_RATIO)
        if ratio < min_ratio:
            return False, f"output too short: {new_lines} vs {orig_lines} original (ratio {ratio:.2f})"

    ext = Path(target_path).suffix.lower()

    if ext in config.PYTHON_EXTS and action != "append":
        try:
            ast.parse(new_content)
        except SyntaxError as e:
            return False, f"python syntax error: {e}"

    if ext in config.JS_EXTS and action != "append":
        ok, reason = _check_braces(new_content)
        if not ok:
            return False, reason

    for sym in task.get("expected_symbols", []):
        haystack = (original_content + "\n" + new_content) if action == "append" else new_content
        if sym not in haystack:
            return False, f"expected symbol missing: {sym}"

    return True, "ok"


def _check_braces(text):
    for open_c, close_c in [("{", "}"), ("(", ")"), ("[", "]")]:
        if text.count(open_c) != text.count(close_c):
            return False, f"unbalanced {open_c}{close_c}"
    return True, "ok"
