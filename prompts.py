MODIFY_PROMPT = """You are a code editor. Output ONLY the complete updated file content. No explanations, no markdown code fences, no commentary before or after.

RULES:
- Return the FULL file, not a snippet or diff
- Preserve ALL existing functionality
- Only modify what the TASK requires
- Keep all unrelated code, imports, and comments unchanged
- Match existing code style (indentation, naming, line endings)

TASK: {description}

CONSTRAINTS:
{constraints}

EXISTING FILE ({target_file}):
---BEGIN FILE---
{file_content}
---END FILE---

Output the full updated file content now (no fences, no prose):
"""

CREATE_PROMPT = """You are a code generator. Output ONLY the complete file content. No explanations, no markdown code fences, no commentary.

RULES:
- Return the FULL file content
- Match the language and style implied by the file path
- Include all necessary imports

TASK: {description}

CONSTRAINTS:
{constraints}

TARGET FILE: {target_file}

Output the full file content now (no fences, no prose):
"""

APPEND_PROMPT = """You are a code editor. Output ONLY new content to APPEND to the end of the existing file. No explanations, no markdown code fences.

RULES:
- Return ONLY the new lines to add at the end
- Do NOT repeat existing content
- Match the existing code style

TASK: {description}

CONSTRAINTS:
{constraints}

EXISTING FILE ({target_file}):
---BEGIN FILE---
{file_content}
---END FILE---

Output ONLY the new content to append (no fences, no prose):
"""


def build(task, file_content):
    constraints = "\n".join(f"- {c}" for c in task.get("constraints", []))
    action = task["action"]
    if action == "create":
        return CREATE_PROMPT.format(
            description=task["description"],
            constraints=constraints,
            target_file=task["target_file"],
        )
    if action == "append":
        return APPEND_PROMPT.format(
            description=task["description"],
            constraints=constraints,
            target_file=task["target_file"],
            file_content=file_content,
        )
    return MODIFY_PROMPT.format(
        description=task["description"],
        constraints=constraints,
        target_file=task["target_file"],
        file_content=file_content,
    )
