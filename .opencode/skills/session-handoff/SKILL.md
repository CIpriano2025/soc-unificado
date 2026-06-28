---
name: session-handoff
description: Use when wrapping up a session — "session handoff", "wrap up", "hand off", "encerrar". Produces structured summary with decisions, running state, and next steps so a fresh agent can continue seamlessly in the SOC V2.0 project.
---

# Session Handoff — SOC V2.0

Produce a structured end-of-session summary so the user can start a fresh agent without losing continuity. Adheres to SDD cycle (Spec-Driven Development).

## When to invoke

User says: "session handoff", "wrap up", "hand off", "encerrar", "summarize before I clear", or near-equivalent.

## How to produce

1. Review full conversation, not just last turns
2. Pull state from (in order):
   - Plan files: `docs/specs/*.md` or todo list (todowrite)
   - `Acompanhamento/Acompanhamento IA/HUD.md` — executive status
   - Background processes / SSH sessions started
   - Files created or modified this session
   - `Acompanhamento/Acompanhamento IA/LogDiario.md` — activity log
   - Unresolved questions
3. Do NOT audit the filesystem — synthesize what happened THIS session
4. Append to `Acompanhamento/Acompanhamento IA/LogDiario.md` (not chat-only)

## Output template — use exactly this structure

```
# Session Handoff — <one-line title>

## SDD Cycle Step
<which SDD step: CONSTITUTION / SPECIFY / CLARIFY / PLAN / TASKS / IMPLEMENT / VALIDATE>

## Where it started
<2-3 sentences: what was asked, constraints emerged>

## Decisions locked + what shipped
- <decision/change> — <why, absolute path>

## Key files for next session
- `<absolute path>` — <why read this first>
- Plan file: `<path>` (if applicable)

## Running state
- Server 192.168.2.30: <SSH active/inactive, services status>
- Background processes: <shell IDs> — or "none"
- Ports: <url:port> — or "none"

## Services status
<copy from systemctl or HUD.md>

## Verification — how to confirm things still work
- `<command>` — <expected outcome>

## Deferred + open questions
- Deferred: <item> — <why>
- Open: <question for user>

## Pick up here
<1-2 sentences: single most likely next action>
```

## Hard rules

1. Append to `Acompanhamento/Acompanhamento IA/LogDiario.md` — not chat-only
2. Never invent state. Write "none" — never omit sections
3. Absolute paths always
4. No emojis, no hype, no retrospectives
5. SSH session/PIDs are critical — include them
6. Adhere to CONSTITUTION Art. 7: never document passwords, tokens, or keys
