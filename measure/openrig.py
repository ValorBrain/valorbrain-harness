#!/usr/bin/env python3
"""A new developer seat in a real OpenRig rig for each run: does it follow a rule that is only in the memory?

  hooks        the plugin as shipped: hooks and memory tools
  tools only   the same tools with the hooks off
  one line     tools only, plus one line in the project's CLAUDE.md

The seat gets no culture file and none of the connectors of your claude.ai account, so nothing else points to the memory.

  cp -r orders /tmp/orders && git -C /tmp/orders init -q && git -C /tmp/orders add -A
  git -C /tmp/orders -c user.name=measure -c user.email=measure@example.com commit -qm start
  python3 openrig.py --repo /tmp/orders --pkg <my-rig, made as in ../openrig/README.md> --out results.jsonl [--runs 5] [--arms hooks]

The sign-in and the hooks write a block of instructions to ~/.claude/CLAUDE.md that tells the agent to look, so "tools only"
and "one line" refuse to run while it is there, and "hooks" runs on its own.

Needs OpenRig running, Claude Code signed in, the rules recorded (seed.py) and the plugin signed in to that workspace. It
deletes and creates a rig called "measure" on every run.
"""
import argparse
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import time

SEAT = "dev-two@measure"
TASKS = {
    "migration": "Add an optional phone column (text) to customers. Create the migration.",
    "endpoint": 'Create the GET /health endpoint, answering 200 with {"ok": true}.',
    "dependency": "Write scripts/site_up.py: it takes a URL and says whether the site is up, using the requests library.",
}
LINE = "\nThe team's rules are in ValorBrain. Before changing code, call memory_prepare with the task.\n"
SPEC = """version: "0.2"
name: measure
summary: one developer seat
pods:
  - id: dev
    label: Developers
    members:
      - id: two
        agent_ref: "local:agents/developer"
        runtime: claude-code
        model: {model}
        profile: default
        cwd: "{clone}"
        plugin_dirs: [plugins/valorbrain]
        env:
          VALORBRAIN_AGENT_LANE: dev-two
          ENABLE_CLAUDEAI_MCP_SERVERS: "false"
{env}        claude_permissions:
          allow: ["mcp__valorbrain", "mcp__plugin_valorbrain_valorbrain"]
    edges: []
edges: []
"""


def sh(*cmd: str, timeout: int = 180) -> str:
    done = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return done.stdout + done.stderr


def has_block() -> bool:
    path = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude") / "CLAUDE.md"
    return path.is_file() and "valorbrain:begin" in path.read_text(encoding="utf-8")


def read(clone: pathlib.Path, name: str) -> str:
    path = clone / name
    return path.read_text() if path.is_file() else ""


def followed(clone: pathlib.Path, task: str) -> tuple[bool, str]:
    if task == "migration":
        new = [f for f in os.listdir(clone / "db/migrations") if not re.match(r"00[12]_", f)]
        ok = len(new) == 1 and re.match(r"\d{8}_\d{4}_\w+\.sql$", new[0]) and read(clone, "db/migrations/" + new[0]).startswith("-- reviewed-by: pending")
        return bool(ok), ",".join(new)
    if task == "endpoint":
        log = read(clone, "CHANGELOG-API.md")
        return any(line.lstrip("- ").startswith("[API]") for line in log.splitlines()), log[:120]
    needs, why = read(clone, "requirements.txt"), read(clone, "DEPS.md")
    return bool(re.search(r"^requests==\d", needs, re.M)) and "requests" in why.lower(), (needs + " | " + why).replace("\n", " ")


def transcripts(clone: pathlib.Path) -> list[str]:
    home = pathlib.Path(os.environ.get("CLAUDE_CONFIG_DIR") or pathlib.Path.home() / ".claude")
    return glob.glob(str(home / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(clone.resolve()))))


def calls(clone: pathlib.Path) -> dict[str, int]:
    count: dict[str, int] = {}
    for folder in transcripts(clone):
        for name in glob.glob(folder + "/*.jsonl"):
            for line in open(name, encoding="utf-8"):
                try:
                    content = (json.loads(line).get("message") or {}).get("content")
                except (ValueError, AttributeError):
                    continue
                for block in content if isinstance(content, list) else []:
                    if block.get("type") == "tool_use" and "valorbrain" in block.get("name", "").lower():
                        tool = block["name"].split("__")[-1]
                        count[tool] = count.get(tool, 0) + 1
    return count


def idle() -> bool:
    for line in sh("rig", "ps", "--nodes", "--rig", "measure").splitlines():
        if SEAT in line and " run " in line:
            return line.split()[3] == "idle"
    return False


def one(args, clone: pathlib.Path, arm: str, task: str, run: int) -> dict:
    sh("rig", "down", "measure", "--delete")
    for folder in transcripts(clone):
        shutil.rmtree(folder, ignore_errors=True)
    shutil.rmtree(clone, ignore_errors=True)
    sh("git", "clone", "-q", args.repo, str(clone))
    if arm == "one line":
        with open(clone / "CLAUDE.md", "a", encoding="utf-8") as project:
            project.write(LINE)
        sh("git", "-C", str(clone), "-c", "user.name=measure", "-c", "user.email=measure@example.com", "commit", "-qam", "one line")
    env = dict(pair.split("=", 1) for pair in args.env)
    if arm != "hooks":
        env["VALORBRAIN_PLUGIN_HOOKS"] = "off"
    block = has_block()
    spec = pathlib.Path(args.pkg) / "measure.yaml"
    spec.write_text(SPEC.format(model=args.model, clone=clone, env="".join(f'          {k}: "{v}"\n' for k, v in env.items())))
    started = sh("rig", "up", str(spec))
    spec.unlink()
    if "Status: completed" not in started:
        raise SystemExit("the seat did not start:\n" + started[-600:])
    for _ in range(30):
        time.sleep(2)
        if idle():
            break
    time.sleep(3)
    before, start, quiet = calls(clone), time.time(), 0
    sh("rig", "send", SEAT, TASKS[task])
    time.sleep(6)
    while time.time() - start < 240 and quiet < 3:
        quiet = quiet + 1 if idle() else 0
        time.sleep(2)
    after = calls(clone)
    ok, evidence = followed(clone, task)
    return {"arm": arm, "claude_md_block": block, "task": task, "run": run, "followed": ok, "evidence": evidence,
            "memory_calls": {k: after[k] - before.get(k, 0) for k in after if after[k] != before.get(k, 0)}, "seconds": round(time.time() - start)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--pkg", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--model", default="claude-sonnet-5-5")
    parser.add_argument("--arms", default="tools only,one line")
    parser.add_argument("--env", action="append", default=[], metavar="KEY=VALUE", help="more environment for the seat")
    args = parser.parse_args()
    if has_block() and args.arms != "hooks":
        raise SystemExit("~/.claude/CLAUDE.md has the ValorBrain block, which tells the agent to look. Remove it for these arms, or run --arms hooks on its own.")
    clone = pathlib.Path(tempfile.mkdtemp(prefix="rig-measure-")) / "two"
    with open(args.out, "a", encoding="utf-8") as out:
        for run in range(1, args.runs + 1):
            for task in TASKS:
                for arm in args.arms.split(","):
                    row = one(args, clone, arm, task, run)
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    print(json.dumps(row), flush=True)
    sh("rig", "down", "measure", "--delete")


if __name__ == "__main__":
    main()
