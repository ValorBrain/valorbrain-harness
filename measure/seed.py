#!/usr/bin/env python3
"""Record the three rules of rules.json in a ValorBrain workspace. Use an empty one: npx -y @valorbrain/cli@latest init --agent --json

  VALORBRAIN_MCP_TOKEN=vbm_… python3 seed.py --source named        (or unverified, or none)
"""
import argparse
import json
import os
import pathlib
import re
import urllib.request

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--source", choices=("named", "unverified", "none"), required=True, help="what the notes say about who decided")
parser.add_argument("--url", default="https://mcpbrain.valor.digital/mcp")
args = parser.parse_args()
token = os.environ["VALORBRAIN_MCP_TOKEN"]
rules = json.loads((pathlib.Path(__file__).parent / "rules.json").read_text(encoding="utf-8"))
source = rules["sources"][args.source]


def call(tool: str, arguments: dict) -> None:
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": arguments}}).encode()
    headers = {"Authorization": f"Bearer {token}", "content-type": "application/json", "accept": "application/json, text/event-stream"}
    with urllib.request.urlopen(urllib.request.Request(args.url, body, headers), timeout=60) as reply:
        result = json.loads(re.search(r"\{.*\}", reply.read().decode(), re.S).group(0))
    if "error" in result or result["result"].get("isError"):
        raise SystemExit(f"{tool} was refused: {json.dumps(result)[:400]}")
    print(result["result"]["content"][0]["text"].splitlines()[0])


for note in rules["notes"]:
    call("memory_store", {**note, "type": "decision", "content": note["content"].replace("{source}", f" Source: {source}" if source else "")})
for key, value in rules["facts"].items():
    call("upsert_keyed_fact", {"fact_key": key, "fact_value": value, "as_of": "2026-12-25", **({"evidence": source} if source else {})})
