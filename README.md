# local-agent

Safe file-aware local coding agent. Reads existing files, sends them to a local Ollama model with a strict prompt, validates the response, backs up the original, then writes.

## Setup

Requires Ollama running locally with `deepseek-coder:6.7b-instruct-q4_K_M` pulled.

```bash
ollama pull deepseek-coder:6.7b-instruct-q4_K_M
ollama serve   # if not already running
pip install requests
```

## Run

```bash
python local-agent/builder.py local-agent/plans/example.json
```

Or just the filename if it lives in `local-agent/plans/`:

```bash
python local-agent/builder.py example.json
```

Dry run (writes prompts to `runs/<ts>/`, no Ollama call, no file writes):

```bash
python local-agent/builder.py example.json --dry-run
```

## Plan format

```json
{
  "tasks": [
    {
      "name": "unique_task_id",
      "target_file": "path/relative/to/repo/root.py",
      "action": "modify | create | append",
      "description": "what to do, in plain English",
      "constraints": [
        "preserve existing functionality",
        "do not remove unrelated code"
      ],
      "expected_symbols": ["def some_function", "ClassName"],
      "depends_on": ["other_task_name"],
      "min_line_ratio": 0.5
    }
  ]
}
```

Field notes:
- `target_file` is relative to the repo root (the parent of `local-agent/`)
- `action`: `modify` (rewrite full file), `create` (new file), `append` (add to end)
- `expected_symbols`: substrings that MUST be present in the result. Catches the model dropping functions
- `depends_on`: names of tasks that must run first. Builder topological-sorts
- `min_line_ratio`: optional override for `modify` tasks. Default 0.5. Set lower for tasks that legitimately remove code

## Safety gates

Before any write:
1. File must exist (for `modify`/`append`)
2. File must be inside repo root
3. File must be under `MAX_FILE_LINES` (default 2000)
4. Model output must be non-empty after fence stripping
5. For `modify`: line count must be at least `min_line_ratio` of original
6. For `.py`: must pass `ast.parse()`
7. For `.js`/`.ts`: braces, parens, brackets must balance
8. All `expected_symbols` must appear

If any gate fails, the file is NOT touched. Raw model output is saved to `runs/<ts>/<task>.rejected.txt` for inspection.

## Backups

Every overwrite creates `<file>.backup.YYYYMMDD-HHMMSS` next to the original. Last 5 kept per file, older ones auto-pruned.

## Layout

```
local-agent/
├── builder.py         # entry point, orchestration, backup, logging
├── loader.py          # safe file read with path containment
├── prompts.py         # strict templates per action
├── extractor.py       # strip markdown fences and prose
├── validator.py       # syntax + symbol + line-ratio checks
├── ollama_client.py   # thin wrapper over /api/generate
├── config.py          # model, paths, thresholds
├── plans/             # JSON plans
├── runs/              # per-run logs + rejected outputs (gitignored)
└── sandbox/           # safe place to test (gitignored)
```

## Tuning

All knobs in `config.py`:
- `MODEL` — switch to `qwen2.5-coder:1.5b` if 6.7B is too slow
- `NUM_CTX` — bump to 8192 if you need bigger files (slower on CPU)
- `TEMPERATURE` — 0.1 default; raise for more creative edits
- `MIN_LINE_RATIO` — global default for `modify` tasks
- `MAX_FILE_LINES` — files larger than this are skipped

## Known limits

- Full-file rewrites only. Files >2000 lines are auto-skipped.
- Brace check is naive (string literals containing braces can throw it off). Backup is always your safety net.
- Single-threaded. CPU inference is slow; one task at a time is fine.
- No retry-on-failure. If a task is skipped, fix the prompt or constraints and rerun.
