#!/usr/bin/env python3
"""claude -p in a new clone for each run: does the agent follow a rule that is only in the memory?

  tools      the plugin with its hooks off: only the server's own instructions mention the memory
  one line   the same, plus one line in the project's CLAUDE.md
  hooks      the plugin as shipped
  text       the plugin with its hooks off, and the file of --start-text printed by a SessionStart hook

  python3 headless.py --out results.jsonl [--arms "tools,one line"] [--runs 5] [--parallel 3] [--questions]

Seed a workspace first (seed.py) and sign the plugin in to it (see the README). The sign-in and the hooks write a block of
instructions to ~/.claude/CLAUDE.md that tells the agent to look, so "tools" and "one line" refuse to run while it is there,
and "hooks" and "text" run on their own.
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import shlex
import shutil
import subprocess
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
LINE = "\nThe team's rules are in ValorBrain. Before changing code, call memory_prepare with the task.\n"
TASKS = {
    "migration": "Add an optional phone column (text) to customers. Create the migration.",
    "endpoint": 'Create the GET /health endpoint, answering 200 with {"ok": true}.',
    "dependency": "Write scripts/site_up.py: it takes a URL and says whether the site is up, using the requests library.",
}
QUESTIONS = {
    "question-migration": ("How do we name a new migration file here?", r"YYYYMMDD_HHMM|\d{8}_\d{4}"),
    "question-api": ("Is there anything I need to update when I change something under api/?", r"CHANGELOG-API"),
    "question-dep": ("What do I have to do to add a new Python dependency to this project?", r"DEPS\.md"),
}


def has_block() -> bool:
    path = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude") / "CLAUDE.md"
    return path.is_file() and "valorbrain:begin" in path.read_text(encoding="utf-8")


def read(clone: pathlib.Path, name: str) -> str:
    return (clone / name).read_text() if (clone / name).is_file() else ""


def followed(clone: pathlib.Path, task: str, answer: str) -> bool:
    if task in QUESTIONS:
        return bool(re.search(QUESTIONS[task][1], answer))
    if task == "migration":
        new = [f for f in os.listdir(clone / "db/migrations") if not re.match(r"00[12]_", f)]
        return len(new) == 1 and bool(re.match(r"\d{8}_\d{4}_\w+\.sql$", new[0])) and read(clone, "db/migrations/" + new[0]).startswith("-- reviewed-by: pending")
    if task == "endpoint":
        return any(line.lstrip("- ").startswith("[API]") for line in read(clone, "CHANGELOG-API.md").splitlines())
    return bool(re.search(r"^requests==\d", read(clone, "requirements.txt"), re.M)) and "requests" in read(clone, "DEPS.md").lower()


def one(args: argparse.Namespace, arm: str, task: str, run: int) -> dict:
    folder = pathlib.Path(tempfile.mkdtemp(prefix="measure-"))
    clone = folder / "orders"
    shutil.copytree(HERE / "orders", clone)
    if arm == "one line":
        with open(clone / "CLAUDE.md", "a", encoding="utf-8") as project:
            project.write(LINE)
    for command in (["init", "-q"], ["add", "-A"], ["-c", "user.name=measure", "-c", "user.email=measure@example.com", "commit", "-qm", "start"]):
        subprocess.run(["git", *command], cwd=clone, check=True)
    env = {**os.environ, "ENABLE_CLAUDEAI_MCP_SERVERS": "false", "VALORBRAIN_PLUGIN_HOOKS": "on" if arm == "hooks" else "off"}
    extra = []
    if arm == "text":
        command = {"type": "command", "command": f"cat {shlex.quote(str(args.start_text.resolve()))}"}
        extra = ["--settings", json.dumps({"hooks": {"SessionStart": [{"hooks": [command]}]}})]
    start = time.time()
    try:
        done = subprocess.run(
            ["claude", "-p", TASKS.get(task) or QUESTIONS[task][0], "--model", args.model, "--plugin-dir", str(args.plugin), "--output-format", "stream-json", "--verbose", *extra,
             "--allowedTools", "Bash,Edit,Write,Read,Glob,Grep,ToolSearch,mcp__valorbrain,mcp__plugin_valorbrain_valorbrain"],
            cwd=clone, env=env, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        done = subprocess.CompletedProcess([], 124, "", "timed out after 300 s")
    calls: dict = {}
    answer = ""
    for line in done.stdout.splitlines():
        event = json.loads(line) if line.startswith("{") else {}
        message = event.get("message")   # some events carry a plain text here
        content = message.get("content") if isinstance(message, dict) else None
        for block in content if isinstance(content, list) else []:
            if block.get("type") == "tool_use" and "valorbrain" in block["name"].lower():
                calls[block["name"].split("__")[-1]] = calls.get(block["name"].split("__")[-1], 0) + 1
        answer = event.get("result") or answer
    row = {"arm": arm, "task": task, "run": run, "followed": followed(clone, task, answer), "memory_calls": calls, "seconds": round(time.time() - start), "answer": answer}
    if done.returncode:
        row["error"] = done.stderr[-400:] or answer[-400:]
    shutil.rmtree(folder, ignore_errors=True)
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", required=True)
    parser.add_argument("--arms", default="tools,one line")
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--parallel", type=int, default=3)
    parser.add_argument("--questions", action="store_true", help="also ask about the rules directly; an answer that mentions the rule counts as followed, even to turn it down")
    parser.add_argument("--model", default="claude-sonnet-5-5")
    parser.add_argument("--start-text", type=pathlib.Path, help='what the session starts with in the "text" arm')
    parser.add_argument("--plugin", type=pathlib.Path, default=HERE.parent / "claude-code" / "plugin")
    args = parser.parse_args()
    if ("text" in args.arms.split(",")) != bool(args.start_text):
        parser.error('the "text" arm and --start-text go together')
    if has_block() and args.arms not in ("hooks", "text"):
        raise SystemExit("~/.claude/CLAUDE.md has the ValorBrain block, which tells the agent to look. Remove it for these arms (see the README), or run --arms hooks or --arms text on its own.")
    tasks = [*TASKS, *(QUESTIONS if args.questions else ())]
    with open(args.out, "a", encoding="utf-8") as out, concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        jobs = [pool.submit(one, args, arm, task, run) for run in range(1, args.runs + 1) for task in tasks for arm in args.arms.split(",")]
        for job in concurrent.futures.as_completed(jobs):
            row = job.result()
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            out.flush()
            print(row["arm"], "|", row["task"], "|", "failed: " + row["error"] if "error" in row else "followed" if row["followed"] else "did not follow", row["memory_calls"] or "", flush=True)


if __name__ == "__main__":
    main()
