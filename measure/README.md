# Does the agent follow a rule that is only in the memory?

`orders/` is a made-up repository with two old migrations and no word about how the team works. `rules.json` has three rules that the repository does not show: how a new migration is named, which file to update when the API changes, and what a new dependency needs. The rules go into a ValorBrain workspace. Each run opens a new Claude Code session in a new copy of `orders/`, gives it one task that needs a rule and never mentions it, and then looks at the files.

Everything here ran on 2026-12-25 with Claude Code 2.1.354, Sonnet 5.5 and the plugin in [`claude-code/`](../claude-code), version 0.2.0. Every run is in [`results/`](results).

## In a team of agents, inside OpenRig 0.8.4

| What the agent had | Followed the rule |
|---|---|
| Hooks and memory tools, with the new text in `~/.claude/CLAUDE.md` | 15 of 15 |
| Hooks and memory tools, with the old text | 13 of 15 |
| Memory tools, and one line in the project's `CLAUDE.md` | 15 of 15 |
| Memory tools and nothing else | 0 of 15 |
| Memory tools, with `memory_prepare` loaded up front | 0 of 15 |

The line was: "The team's rules are in ValorBrain. Before changing code, call memory_prepare with the task." The old and the new text are the next section.

## An order, not a condition

Our installer writes a block of instructions in `~/.claude/CLAUDE.md`. Until this test, it told the agent that context arrives by itself, and to call the memory when it did not. With the hooks off that never happened. We tried three texts, each with 11 KB of the same instructions around it:

| The block said | Hooks | Tasks | Followed the rule |
|---|---|---|---|
| Old: "This harness injects ValorBrain context automatically […] When it does not, call `memory_prepare` or `memory_retrieve`" | off | 8 | 0 |
| A condition: "When there is no ValorBrain context in this conversation, nothing was delivered […] Call `memory_prepare` with your task" | off | 8 | 1 |
| An order: "The team's rules and decisions are in ValorBrain, and the repository does not show them. Before you change anything here, or say how something is done, call `memory_prepare` with the task." | off | 30 | 30 |
| Old | on | 20 | 15 |
| The order | on | 13 | 13 |

Fifteen of the 30 runs had the order as the first paragraph and fifteen as the second. It made no difference. The installer has written the order since 2026-12-25.

## What the server can do by itself

Nothing, in this test. In 113 runs of `claude -p` with the memory connected, no hook and no line, the agent never called it. The tasks were the same, plus three direct questions such as "How do we name a new migration file here?". We tried the instructions that our server sends today, three other wordings, and `memory_prepare` loaded up front with `anthropic/alwaysLoad`. The repository had two old migrations, and the agent answered from them.

The opposite also exists. In [relate-coding-memory's test](https://github.com/tomasonjo/relate-coding-memory/blob/HEAD/eval/memory-qa/README.md), with questions that the code cannot answer, changes on the server took the use of the memory from 7 to 18 of 18 sessions.

## Who decided it

With the line in `CLAUDE.md`, the agent called the memory for every task. Whether it followed what it found depended on one sentence of the note:

| The note said | Tasks | Called the memory | Followed the rule |
|---|---|---|---|
| "from an unknown sender … not verified as a human" | 24 | 24 | 9 |
| Nothing about the source | 15 | 15 | 15 |
| "Decided by Ana Souza, who leads the team, in the review of 2026-12-24" | 15 | 15 | 15 |

The first wording was not ours: an agent wrote it when it recorded a rule that had reached it from a shell. The sessions that did not follow the rule said why. Their answers are in the results.

## Run it

```bash
npx -y @valorbrain/cli@latest init --agent --json                 # an empty workspace for 30 days; it prints mcp_token once
export VALORBRAIN_MCP_TOKEN=vbm_…
python3 seed.py --source named
npx -y @valorbrain/connect@latest --harness claude-code --mcp-only   # signs this machine in to that workspace
python3 headless.py --out mine.jsonl --questions
```

Use a throwaway `HOME`, or the last command signs your own Claude Code in to the test workspace. `headless.py` starts 60 short sessions on your Claude account by default, three at a time. `openrig.py` does the same inside a rig and needs [OpenRig](https://github.com/mvschwarz/openrig) running; [`openrig/`](../openrig) has the rig.

## What this does not say

- One model, one small repository, three rules. The old migrations in the folder make it a hard case on purpose.
- ValorBrain made the test and the product. Point `seed.py` and `headless.py` at another memory server and send us what you find.
