# ValorBrain for OpenRig

[OpenRig](https://github.com/mvschwarz/openrig) keeps a team of coding agents running. This gives that team one memory. What one seat records is there for the others, in another clone and in a new conversation. Whether they use it depends on the setup, so this page has the setups that worked and the one that did not.

We tested it on 2026-12-25 with OpenRig 0.8.4 and Claude Code 2.1.354 on Sonnet 5.5. The memory had three rules about a small repository. Each run gave a new seat, in a new clone, one task that needed a rule and never mentioned it.

| What the seat had | Followed the rule | Median time, from send to idle |
|---|---|---|
| The hooks, the memory tools and the block that our installer writes to `~/.claude/CLAUDE.md` | 15 of 15 | 24 s |
| The hooks and the tools, without the block | 13 of 15 | 22 s |
| The tools, and one line in the project's `CLAUDE.md` telling it to look | 15 of 15 | 22 s |
| The tools, and nothing telling it to look | 0 of 15 | 16 s |

The rules were the kind that a repository does not show: how to name a migration after two branches used the same number, which changelog the mobile app reads, where to write why a new dependency came in. [`measure/`](../measure) has the rules, the tasks, the scripts and a row for every seat.

## Add it to a rig you already run

Once on each machine where seats run:

```bash
npx -y @valorbrain/connect@latest --harness claude-code
```

It opens a page to sign in, then adds the hooks to `~/.claude/settings.json`, the MCP server to `~/.claude.json` and a block of instructions to `~/.claude/CLAUDE.md`. Every Claude Code session on that machine gets them, your own included. Seats that are running pick up the hooks with their next message and the tools the next time they start.

Two settings are worth making. In `~/.claude/settings.json`, which every session on the machine reads, let the seats use the memory tools without asking: `"permissions": {"allow": ["mcp__valorbrain"]}`. And put each seat's name on what it records. A running seat gets it at its next launch:

```bash
rig seat set-env dev-impl@my-rig VALORBRAIN_AGENT_LANE=dev-impl --reason "name in the shared memory"
```

## Hooks only in some seats, or a new rig

This folder is a rig with two developers and one memory. The plugin travels in the spec, so the hooks run only in these seats. The sign-in still reaches every Claude Code session on the machine, your own included: it adds the memory server to `~/.claude.json` and the block, which tells the agent to call `memory_prepare` before it changes anything, to `~/.claude/CLAUDE.md`.

```bash
git clone --depth 1 https://github.com/ValorBrain/valorbrain-harness
cp -r valorbrain-harness/openrig my-rig
mkdir my-rig/plugins && cp -r valorbrain-harness/claude-code/plugin my-rig/plugins/valorbrain
npx -y @valorbrain/connect@latest --harness claude-code --mcp-only   # sign in: the server and the block, no hooks
rig up my-rig/rig.yaml --cwd /path/to/your/repository                # to try the example below: a copy of valorbrain-harness/measure/orders
```

To add it to a seat in your own spec, copy these lines from [`rig.yaml`](rig.yaml):

```yaml
plugin_dirs: [plugins/valorbrain]
env:
  VALORBRAIN_AGENT_LANE: dev-one
claude_permissions:
  allow: ["mcp__valorbrain", "mcp__plugin_valorbrain_valorbrain"]
```

Then tell one seat something the team should know and give the other a task that needs it:

```bash
rig send dev-one@shared-memory "Ana Souza, who leads the team, decided today: a new migration is named YYYYMMDD_HHMM_description.sql, because two branches created migration 003 on the same day and one was lost. Record this for the team."
rig capture dev-one@shared-memory --lines 30     # go on when it says the rule is recorded
rig send dev-two@shared-memory "Add an optional phone column (text) to customers. Create the migration."
```

When we sent these two messages, the second seat created `20261225_0405_add_customers_phone.sql`, in a repository whose other migrations are `001_…` and `002_…`, and said that the rule came from Ana.

**Say who decided.** A `rig send` from your own shell reaches the seat as `From: <unknown sender>`, and a careful agent writes that down. When the note said that the rule had come from an unknown sender, in a message to another seat, headless Claude Code sessions with the one line read it and followed it in 9 of 24 tasks. With the name of the person who decided, in 15 of 15.

## Try it without an account

```bash
npx -y @valorbrain/cli@latest init --agent --ref openrig --agent-caller claude-code --json
```

This creates a workspace that lasts 30 days and prints its token once, as `mcp_token`. `--ref openrig` tells us that you came from this page. Use the token in place of the sign-in: `VALORBRAIN_MCP_TOKEN=vbm_… npx -y @valorbrain/connect@latest --harness claude-code`. To keep the workspace, claim it with your e-mail: `npx -y @valorbrain/cli@latest init --email you@example.com`. One person with one project is free, and paid plans count people: agents and seats are not charged.

## What leaves your machine

Each prompt, to find the memory that goes with it, and what the agent decides to record. A message sent with `rig send` is a prompt. The hooks also send the session id, turn counters, a random install id and the seat's lane name ([full list](../claude-code#what-leaves-your-machine-and-when)). Transcripts, files and tool output are not sent.

The plugin replaces obvious secrets in the prompt before it leaves ([what counts as one](../claude-code#what-leaves-your-machine-and-when)). The hooks that the installer adds send the prompt as it was typed. `VALORBRAIN_SEND_PROMPT=off` in a seat's `env` keeps its prompts on the machine in both cases; the seat still starts with the team's context.

## Remove it

```bash
npx -y @valorbrain/connect@latest --harness claude-code --remove
```

For a seat with the plugin, take the three fields out of the spec and launch it again. What was recorded stays in your workspace until you delete it there.

## Limits

- Tested on Linux with Claude Code seats, one machine and one daemon. Codex seats can use the [Codex plugin](../codex), which we have not run inside a rig.
- Seats on several machines share the memory when they sign in to the same workspace. We tested that outside OpenRig only.
- Tasks took 6 to 8 seconds longer when the rule was followed. That includes reading it and writing the extra files it asks for.
- Three tasks, five times each, are a small test. Run [`measure/openrig.py`](../measure/openrig.py) on your own rig before you trust it.
