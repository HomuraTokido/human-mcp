# Human MCP

[English](README.md) · 简体中文

**你明明可以喊我点一下，为什么非要自己花那么多 token？**

为了点一个按钮，agent 可能要先截图，找到按钮，移过去点一下，再截一张图检查结果。有时候，我的鼠标都已经停在那个按钮上了。

这种时候，我希望它在**第一次截图之前**就问我一声。

可一个小时以后，我可能在看电影。还是那个按钮，这次我懒得理它。我可以点拒绝，也可以什么都不做。等不到我，agent 就自己花 token 把活干完。

这就是我写 Human MCP 的原因。**我这一秒钟的注意力值多少钱，我自己最清楚。** 哪怕 agent 完全有能力独立完成任务，我也希望有机会顺手帮它一下。

## 同一个按钮，三种回答

假设我已经让 agent 导出一份报表，只剩最后一步需要在图形界面操作。

> **Agent** · 能帮我点一下报表窗口里的「导出 CSV」吗？我来检查下载结果。

| 我的回答 | Agent 接下来该做什么 |
| --- | --- |
| 接受 `accepted` | 检查 CSV 有没有下载好。我答应帮忙的时候，可能还没来得及点。 |
| 拒绝 `rejected` | 自己用 Computer Use 导出。我拒绝的是帮忙，报表我还要。 |
| 没理它 `timeout` | 按拒绝处理，自己继续。别再喊一遍，也别换个更吵的方式叫我。 |

如果一条命令或一次 API 调用就能导出，那就直接做。遇到给摄像头插电这种确实得有人动手的事，先做完能独立完成的部分，再告诉我卡在哪里。需要另行授权的操作仍须获得授权。

这个项目最有意思的几行在 [工具描述](human_mcp.py#L11-L24) 里。它告诉 agent 什么时候值得喊人，没人帮忙又该怎么办。它无法拦截截图，也不能强制模型照做。求助本身也要花时间，尤其是等了半天没人理的时候。能省下足够多的操作，再开口。

## 在 Codex 里试一下

<details>
<summary><strong>让 agent 接入并试一次</strong></summary>

```text
请把 https://github.com/HomuraTokido/human-mcp 接入当前 Codex 环境。先检查 Python 3、Codex CLI 和已有 MCP 配置。
复用已有副本，否则 clone 到当前目录。按 README.zh-CN.md 为当前系统注册 human，使用 human_mcp.py 的绝对路径和 --stdio。保留其他 MCP 配置，遇到同名的其他服务先停下说明。
用 codex mcp get human 核对注册。若当前会话尚未加载工具，请把下面的测试指令留给新会话。
只调用一次 request_human_action，问我是否愿意点「接受」来测试，timeout_seconds 设为 15。报告实际返回的状态。不要操作其他窗口或自动重试。
```

</details>

整个 server 只有一个 Python 文件，仅用标准库。无需额外账户、数据库、独立弹窗或后台服务。它通过 stdio 通信，用客户端原生的 [MCP form elicitation](https://modelcontextprotocol.io/specification/2025-11-25/client/elicitation) 界面向你提问。需要 Python 3 和允许使用 elicitation 的 Codex。

可以 clone 仓库，也可以只下载 [human_mcp.py](https://raw.githubusercontent.com/HomuraTokido/human-mcp/main/human_mcp.py)。如果只下载了单文件，在文件所在目录执行最后一行即可。Windows 和 WSL 的 Codex 配置各自独立，在哪边使用就在哪边注册。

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

注册后请保留文件路径。新建一个 Codex 会话，试试这句话。

> 调用一次 request_human_action，让我点一下接受来测试交互。把 timeout_seconds 设为 15，告诉我你收到的状态。

要取消注册，执行 `codex mcp remove human`。

## 工具接口

```json
{
  "name": "request_human_action",
  "arguments": {
    "message": "能帮我点一下报表窗口里的「导出 CSV」吗？",
    "timeout_seconds": 15
  }
}
```

- `message` 必填，不能全为空白。server 把文本交给客户端展示，不执行其中的命令。
- `timeout_seconds` 可选，正整数，默认 60 秒。同一进程内的请求依次发出，每条从发给客户端时开始计时。客户端的工具超时应为排队和通信留出余量。
- 第一个文本结果为 `accepted`、`rejected` 或 `timeout`。关闭表单按拒绝处理。客户端取消调用时，server 会撤回请求。迟到的回答会被忽略。
- 表单样式、系统通知、撤回后是否自动收起均由客户端控制。客户端不支持表单时，server 返回工具错误，不另开窗口。

## 测试

安装 Codex CLI 后执行 `python3 test_codex.py --test`。测试会检查 stdio、取消和超时，再用临时的 CODEX_HOME 连接真实 Codex app-server，模拟界面回答。无需向模型发起对话。

## 许可证

[MIT + NO CLAUDE (MITNC-1.0)](LICENSE)。源码公开，采用带有排除条款的自定义许可证。使用或再分发前请阅读第 2 条。
