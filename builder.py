import sys
import json
import argparse
import shutil
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

import config
import loader
import prompts
import extractor
import validator
import ollama_client


def make_run_dir():
    config.RUNS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = config.RUNS_DIR / ts
    run_dir.mkdir()
    return run_dir


def topological_sort(tasks):
    by_name = {t["name"]: t for t in tasks}
    if len(by_name) != len(tasks):
        raise ValueError("duplicate task names")
    visited = set()
    order = []

    def visit(name, stack):
        if name in visited:
            return
        if name in stack:
            raise ValueError(f"circular dependency involving {name}")
        if name not in by_name:
            raise ValueError(f"unknown dependency: {name}")
        stack.add(name)
        for dep in by_name[name].get("depends_on", []):
            visit(dep, stack)
        stack.remove(name)
        visited.add(name)
        order.append(by_name[name])

    for t in tasks:
        visit(t["name"], set())
    return order


def backup_file(path):
    if not path.exists():
        return None
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = path.with_suffix(path.suffix + f".backup.{ts}")
    shutil.copy2(path, backup_path)
    backups = sorted(path.parent.glob(path.name + ".backup.*"))
    while len(backups) > config.MAX_BACKUPS_PER_FILE:
        backups[0].unlink()
        backups = backups[1:]
    return backup_path


def safe_name(name):
    return name.replace("/", "_").replace("\\", "_").replace(" ", "_")


def run_task(task, run_dir, log):
    name = task["name"]
    target_file = task["target_file"]
    action = task["action"]
    print(f"\n[{name}] {action} {target_file}")

    try:
        existing, exists = loader.read_target(target_file, action)
    except (FileNotFoundError, ValueError) as e:
        log.append({"task": name, "status": "skip", "reason": str(e)})
        print(f"  SKIP: {e}")
        return

    if exists and existing.count("\n") > config.MAX_FILE_LINES:
        reason = f"file too large for full-rewrite ({existing.count(chr(10))} lines)"
        log.append({"task": name, "status": "skip", "reason": reason})
        print(f"  SKIP: {reason}")
        return

    prompt = prompts.build(task, existing)
    print(f"  calling {config.MODEL}...")
    try:
        raw = ollama_client.generate(prompt)
    except Exception as e:
        log.append({"task": name, "status": "error", "reason": f"ollama: {e}"})
        print(f"  ERROR: {e}")
        return

    code = extractor.extract_code(raw)
    target_path = loader.resolve(target_file)

    ok, reason = validator.validate(code, existing, task, target_path)
    if not ok:
        debug_path = run_dir / f"{safe_name(name)}.rejected.txt"
        debug_path.write_text(raw, encoding="utf-8")
        log.append({"task": name, "status": "skip", "reason": f"validation: {reason}", "rejected": str(debug_path)})
        print(f"  SKIP: {reason}")
        print(f"  raw output saved: {debug_path}")
        return

    backup = backup_file(target_path) if exists else None
    target_path.parent.mkdir(parents=True, exist_ok=True)

    if action == "append":
        with open(target_path, "a", encoding="utf-8") as f:
            if existing and not existing.endswith("\n"):
                f.write("\n")
            f.write(code)
            if not code.endswith("\n"):
                f.write("\n")
    else:
        target_path.write_text(code, encoding="utf-8")

    log.append({
        "task": name,
        "status": "ok",
        "target": str(target_path),
        "backup": str(backup) if backup else None,
        "lines": code.count("\n") + 1,
    })
    print(f"  OK -> {target_path}")
    if backup:
        print(f"  backup: {backup.name}")


def main():
    parser = argparse.ArgumentParser(description="Safe file-aware local coding agent")
    parser.add_argument("plan", help="path to plan JSON (relative to plans/ if not found)")
    parser.add_argument("--dry-run", action="store_true", help="save prompts only, no Ollama call, no writes")
    args = parser.parse_args()

    plan_path = Path(args.plan)
    if not plan_path.exists():
        plan_path = config.PLANS_DIR / args.plan
    if not plan_path.exists():
        print(f"plan not found: {args.plan}")
        sys.exit(1)

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    tasks = topological_sort(plan["tasks"])
    run_dir = make_run_dir()
    log = []

    print(f"plan: {plan_path}")
    print(f"model: {config.MODEL}")
    print(f"tasks: {len(tasks)}")
    print(f"run dir: {run_dir}")

    if args.dry_run:
        for t in tasks:
            if t["action"] == "create":
                existing = ""
            else:
                try:
                    existing, _ = loader.read_target(t["target_file"], t["action"])
                except Exception as e:
                    print(f"[{t['name']}] read failed: {e}")
                    continue
            p = prompts.build(t, existing)
            (run_dir / f"{safe_name(t['name'])}.prompt.txt").write_text(p, encoding="utf-8")
        print(f"\ndry run: prompts saved to {run_dir}")
        return

    for task in tasks:
        run_task(task, run_dir, log)

    log_path = run_dir / "log.json"
    log_path.write_text(json.dumps(log, indent=2), encoding="utf-8")

    ok = sum(1 for e in log if e["status"] == "ok")
    skip = sum(1 for e in log if e["status"] == "skip")
    err = sum(1 for e in log if e["status"] == "error")
    print(f"\nDONE: {ok} ok, {skip} skipped, {err} errors")
    print(f"log: {log_path}")


if __name__ == "__main__":
    main()
