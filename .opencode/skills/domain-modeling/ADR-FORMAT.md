# ADR Format

ADRs live in `docs/adr/` and use sequential numbering: `0001-slug.md`, `0002-slug.md`, etc.

Create the `docs/adr/` directory lazily — only when the first ADR is needed.

## Template

```md
# {Short title of the decision}

{1-3 sentences: what's the context, what did we decide, and why.}
```

That's it. An ADR can be a single paragraph. The value is in recording *that* a decision was made and *why*.

## Optional sections

Only include these when they add genuine value.

- **Status** frontmatter (`proposed | accepted | deprecated | superseded by ADR-NNNN`)
- **Considered Options** — only when the rejected alternatives are worth remembering
- **Consequences** — only when non-obvious downstream effects need to be called out

## Numbering

Scan `docs/adr/` for the highest existing number and increment by one.

## When to offer an ADR

All three of these must be true:

1. **Hard to reverse** — the cost of changing your mind later is meaningful
2. **Surprising without context** — a future reader will wonder "why on earth did they do it this way?"
3. **The result of a real trade-off** — there were genuine alternatives and you picked one for specific reasons

### What qualifies

- **Architectural shape.** Monorepo vs polyrepo, event-sourced vs CRUD.
- **Integration patterns between contexts.** Domain events vs synchronous HTTP.
- **Technology choices that carry lock-in.** Database, message bus, auth provider.
- **Boundary and scope decisions.** What each context owns.
- **Deliberate deviations from the obvious path.** Why not ORM, why not GraphQL.
- **Constraints not visible in the code.** Compliance, latency, SLA.
- **Rejected alternatives when the rejection is non-obvious.**
