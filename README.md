# Human MCP

English · [简体中文](README.zh-CN.md)

**Why spend tokens figuring out where to click when you could just ask me?**

My agent can take a screenshot, find a button, click it, then take another screenshot to check what happened. Sometimes I'm already looking at that button.

In that moment, I'd like the agent to ask me **before the first screenshot**.

An hour later, I might be watching a movie. The very same click is now an interruption. I can say no, or just ignore the request. The agent can spend the tokens and do the work itself.

That's the idea behind Human MCP. **The person who knows what a second of my attention costs is me.** I want the option to help even when the agent could finish the job on its own.

## One click, three outcomes

Suppose the agent has already been asked to export a report. The only remaining step is in a GUI.

> **Agent** · Could you click “Export CSV” in the report window? I'll check the download.

| Response | What the agent should do |
| --- | --- |
| `accepted` | Check whether the CSV arrived. A yes means I'm willing to help. The file may not exist yet. |
| `rejected` | Handle the export with Computer Use. I declined to lend a hand. |
| `timeout` | Same as a decline. Don't ask again or send a louder notification. |

If a CLI or API can export the file cheaply, just use it. If the step requires physical hands, like plugging in a camera, finish whatever else can be done and explain what's blocked. A request for help never grants permission or overrides a denial.

The interesting part is the [tool description](human_mcp.py#L11-L24). It teaches the agent when to ask and how to continue. The server can't intercept screenshots or force a model to follow that advice. Asking also costs time, especially if nobody answers. Use it where a small favor could save a meaningful amount of work.

## Try it in Codex

<details>
<summary><strong>Let an agent set it up and test one request</strong></summary>

```text
Connect https://github.com/HomuraTokido/human-mcp to this Codex environment. Check Python 3, the Codex CLI and existing MCP entries.
Reuse an existing checkout or clone into the current directory. Follow the README for this OS. Register human with the absolute path to human_mcp.py and --stdio. Preserve other entries. Stop if another service already owns that name.
Verify with codex mcp get human. If the tool is unavailable in this session, leave the next instruction for a fresh session.
Call request_human_action once. Ask me to click Accept to test the interaction, set timeout_seconds to 15 and report the returned status. Do not operate other windows or retry.
```

</details>

One Python file, standard library only. No account, database, separate desktop window or background service. The server speaks stdio and uses the client's [MCP form elicitation](https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation) UI. You'll need Python 3 and a Codex installation that allows elicitation.

Clone once, or download just [human_mcp.py](https://raw.githubusercontent.com/HomuraTokido/human-mcp/main/human_mcp.py). From the directory containing the file, register it in the same environment where Codex runs.

**Bash / WSL**

```bash
git clone https://github.com/HomuraTokido/human-mcp.git
cd human-mcp
codex mcp add human -- python3 "$PWD/human_mcp.py" --stdio
```

**Windows PowerShell**

```powershell
git clone https://github.com/HomuraTokido/human-mcp.git
cd human-mcp
codex mcp add human -- python (Resolve-Path .\human_mcp.py).Path --stdio
```

Keep the file at that path. Start a new Codex conversation and try this prompt.

> Call request_human_action once. Ask me to click “Accept” to test the interaction. Set timeout_seconds to 15 and tell me which status you receive.

To remove the registration, run `codex mcp remove human`.

## Tool contract

```json
{
  "name": "request_human_action",
  "arguments": {
    "message": "Could you click Export CSV in the report window?",
    "timeout_seconds": 15
  }
}
```

- `message` is required, nonblank text. The server passes it to the client without executing it.
- `timeout_seconds` is an optional positive integer, default 60. Requests queue within each server process. The timer starts when the request is sent to the client. Allow extra time in the client's tool timeout for queuing and transport.
- The first text result is `accepted`, `rejected` or `timeout`. Dismissing the form counts as rejection. Client cancellation withdraws the request. Late replies are ignored.
- The client controls presentation, notifications and whether a withdrawn prompt disappears. If form elicitation is unavailable, the server reports a tool error. It never opens its own window.

## Tests

Run `python3 test_codex.py --test` with the Codex CLI installed. This checks stdio, cancellation and timeout handling, then uses a temporary Codex home and the real Codex app-server with simulated UI responses. No model turn is needed.

## License

[MIT + NO CLAUDE (MITNC-1.0)](LICENSE). The source is publicly available under a custom license with exclusions. Read Section 2 before using or redistributing it.
