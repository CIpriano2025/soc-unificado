---
name: grill-with-docs
description: A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go. Calls domain-modeling skill to capture terms and decisions.
---

# Grill with Docs

Run a grilling session using the domain-modeling skill. Use when the user wants to:
- Stress-test an architectural decision
- Sharpen fuzzy terminology before coding
- Record an ADR for a significant design choice
- Build or update the project glossary (CONTEXT.md)

## When to invoke

User says: "grill this", "stress test this design", "let's think through this", "debate this approach", "what are the tradeoffs", or when starting a complex feature that needs domain clarity before coding.

## How it works

1. **Read domain-modeling skill** for detailed instructions on CONTEXT.md and ADRs
2. **Challenge assumptions** — act as a skeptical architect questioning every term and tradeoff
3. **Write as you go** — update CONTEXT.md glossary, create ADRs when decisions crystallize
4. **Output** — a clear decision record with documented tradeoffs, not just code

## Guidelines for the session

- **Be relentless.** Push back on vague terms. Force precision.
- **In scenarios.** "What happens when X and Y conflict?" "What about Z edge case?"
- **Document inline.** Don't batch — capture terms and decisions as they resolve.
- **ADR sparingly.** Only for hard-to-reverse, surprising, tradeoff-driven decisions.

## File structure

Creates/updates these files in the project:

```
CONTEXT.md                     ← glossary of project terms
docs/adr/0001-*.md             ← architectural decision records
```
