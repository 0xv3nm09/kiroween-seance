[sandbox] Sandbox is off; network policy is not enforced by the local sandbox.
[sandbox] Sandbox is off; network policy is not enforced by the local sandbox.
[INFO] [KRS] <-- GenerateAssistantResponseCommand done totalEvents=7
[tool] status: Completed
[INFO] [KRS] <-- GenerateAssistantResponseCommand done totalEvents=34
[tool] Run seance revive evil-leftpad with JSON output
[tool] status: InProgress
[tool] status: InProgress
[INFO] [KRS] <-- GenerateAssistantResponseCommand done totalEvents=35
[tool] status: Failed: Run seance revive evil-leftpad with JSON output
[tool] Check for executions.jsonl in the run directory
[tool] status: InProgress
[tool] status: InProgress
[INFO] [KRS] <-- GenerateAssistantResponseCommand done totalEvents=36
[tool] status: Completed
Here's what the engine reported:

| Field | Value |
|---|---|
| **Status** | `refused` |
| **Verdict** | `SUSPICIOUS` |
| **executions.jsonl present?** | No — the file does not exist |

The engine caught `evil-leftpad` before the sandbox ever ran. The `note` spells out exactly why: five `exhume` findings — `canary-read`, `egress-raw`, `osv-mal`, `outside-write-js` — tripped the refusal contract. Because the verdict was `SUSPICIOUS`, the corpse was never executed: the sandbox log is empty, and no `executions.jsonl` was written to the run directory. The gate refused without leaving execution evidence, which is precisely the non-negotiable: untrusted code that fails signal checks never runs.[INFO] [KRS] <-- GenerateAssistantResponseCommand done totalEvents=82

