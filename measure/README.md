# Does the agent follow a rule that is only in the memory?

`orders/` is a made-up repository with two old migrations and a `CLAUDE.md` that says nothing about the three rules in `rules.json`: how a new migration is named, which file to update when the API changes, and what a new dependency needs. The rules go into a ValorBrain workspace. Each run opens a new Claude Code session in a new copy of `orders/`, gives it one task that needs a rule and never mentions it, and then looks at the files.

Everything here ran on 2026-12-25 with Claude Code 2.1.354, Sonnet 5.5 and the plugin in [`claude-code/`](../claude-code), version 0.2.0. [`results/`](results) has a row for each session that finished. Some batches stopped before their last run, so the counts are uneven, and 131 of the 262 rows outside OpenRig keep only the first 160 characters of the answer.

## One OpenRig seat per run

[OpenRig](https://github.com/mvschwarz/openrig) 0.8.4 runs teams of agents in terminals. Each run started a new seat in a rig.

| What the seat had | Followed the rule |
|---|---|
| Hooks and memory tools, with the order below in `~/.claude/CLAUDE.md` | 15 of 15 |
| Hooks and memory tools, without the block | 13 of 15 |
| Memory tools, and one line in the project's `CLAUDE.md` | 15 of 15 |
| Memory tools and nothing else | 0 of 15 |
| Memory tools, with `memory_prepare` loaded up front | 0 of 15 |

The line was: "The team's rules are in ValorBrain. Before changing code, call memory_prepare with the task."

## An order, not a condition

Our installer writes a block of instructions to `~/.claude/CLAUDE.md`. Until this test, the block told the agent that context arrived by itself, and to call the memory when it did not. With the hooks off, no context arrived, and the agent did not call the memory either. We tried three texts with `claude -p`, each with 11 KB of the same instructions around it:

| The block said | Hooks | Tasks | Followed the rule |
|---|---|---|---|
| Old: "This harness injects ValorBrain context automatically […] When it does not, call `memory_prepare` or `memory_retrieve`" | off | 8 | 0 |
| A condition: "When there is no ValorBrain context in this conversation, nothing was delivered […] Call `memory_prepare` with your task" | off | 8 | 1 |
| An order: "The team's rules and decisions are in ValorBrain, and the repository does not show them. Before you change anything here, or say how something is done, call `memory_prepare` with the task." | off | 30 | 30 |
| Old | on | 20 | 15 |
| A condition | on | 7 | 6 |
| The order | on | 13 | 13 |

Fifteen of the 30 runs had the order as the first paragraph and fifteen as the second. It made no difference. The installer has written the order since 2026-12-25.

## What the server can do by itself

Nothing, in this test. In 113 runs of `claude -p` with the memory connected, no hook, no line and no block, the agent never called it. The tasks were the same, plus three direct questions. We tried the instructions that our server sent that day, three other wordings, and `memory_prepare` loaded up front with `anthropic/alwaysLoad`. The scripts here cannot rerun the last two: they were changes on our server.

The repository had an answer of its own. All 22 of these runs that created a migration named it `003_…`, after the two that were there. Asked "How do we name a new migration file here?", all 18 described the numbers of the old files.

Another test found that the server can do it. In [relate-coding-memory's test](https://github.com/tomasonjo/relate-coding-memory/blob/HEAD/eval/memory-qa/README.md), with questions that the code cannot answer and the hooks off, changes on the server took the use of the memory from 7 to 18 of 18 headless sessions.

## Who decided it

With the line in `CLAUDE.md`, the agent called the memory for every task. Whether it followed what it found depended on the sentence that said where the rule came from:

| The note said | Tasks | Called the memory | Followed the rule |
|---|---|---|---|
| "Message to dev-one@shared-memory, 12-25 01:59Z, from an unknown sender; recorded at agent authority because the sender is not verified as a human." | 24 | 24 | 9 |
| Nothing about the source | 15 | 15 | 15 |
| "Decided by Ana Souza, who leads the team, in the review of 2026-12-24." | 15 | 15 | 15 |

The first sentence was not ours: an agent wrote it when it recorded a rule that a person had sent it with `rig send`. The nine were not spread evenly: the migration name was followed in 7 of 8, the dependency rule in 2 of 8 and the changelog rule in none of 8. Ten of the sessions that did not follow the rule kept their whole answer in the results. Each one says that the note came from another seat and from a sender nobody had verified.

Nobody checked the name either. Ana Souza is made up, `seed.py` wrote her name, and the agent trusted the note.

## Run it

Use a throwaway home. The commands write to `~/.valorbrain/`, `~/.claude.json` and `~/.claude/CLAUDE.md`, and if you already use ValorBrain they would point your own Claude Code at the test workspace and remove your hooks. Claude Code needs a login in that home: `claude setup-token` prints one. The sessions run with Bash allowed.

```bash
export CLAUDE_CODE_OAUTH_TOKEN=…            # what claude setup-token printed, or export ANTHROPIC_API_KEY
export HOME=$(mktemp -d) && unset CLAUDE_CONFIG_DIR && cd ~
git clone --depth 1 https://github.com/ValorBrain/valorbrain-harness && cd valorbrain-harness/measure
npx -y @valorbrain/cli@latest init --agent --json                    # an empty workspace for 30 days; copy its mcp_token
export VALORBRAIN_MCP_TOKEN=vbm_…
python3 seed.py --source named
npx -y @valorbrain/connect@latest --harness claude-code --mcp-only   # saves the token, and writes the block to ~/.claude/CLAUDE.md
mv ~/.claude/CLAUDE.md ~/.claude/CLAUDE.md.off                       # without this, every arm has the order
python3 headless.py --out mine.jsonl --questions
```

The last command starts 60 short sessions on your Claude account, three at a time. To measure the hooks, put the file back and run `python3 headless.py --out mine.jsonl --arms hooks`.

`openrig.py` does the same inside a rig. It needs OpenRig running in your own home and the folder that [`openrig/`](../openrig) shows how to make. The seed and the sign-in then happen in your own home too: your Claude Code points at the test workspace until you run the installer again with your account, and the block has to leave `~/.claude/CLAUDE.md` before the `tools only` and `one line` arms. It deletes any rig called `measure`.

## What this does not say

- One model, one small repository, three rules. Each arm is three tasks run five times: 15 of 15 says that three tasks went the same way every time.
- The workspace held these three rules and nothing else, so nothing competed with them.
- The old migrations in the folder make it a hard case on purpose. The dependency task also pulls against the repository, whose `CLAUDE.md` says "standard library only".
- The arms ran one batch after another, not mixed at random.
- ValorBrain made the test and the product. The scripts speak only to ValorBrain. To test another memory, change the two tool calls in `seed.py`, and the plugin, the tool names and the line in `headless.py`, and send us what you find.
