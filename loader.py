from pathlib import Path
import config


def resolve(target_file):
    path = (config.REPO_ROOT / target_file).resolve()
    repo_root = config.REPO_ROOT.resolve()
    try:
        path.relative_to(repo_root)
    except ValueError:
        raise ValueError(f"target_file outside repo: {target_file}")
    return path


def read_target(target_file, action):
    path = resolve(target_file)
    if not path.exists():
        if action == "create":
            return "", False
        raise FileNotFoundError(f"target_file not found: {target_file}")
    return path.read_text(encoding="utf-8"), True
