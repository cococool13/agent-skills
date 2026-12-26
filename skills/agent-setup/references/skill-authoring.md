# Personal Skill Authoring Standard

Agents are probabilistic: ask twice without a skill and you get two different answers. A personal skill narrows the agent's choices so it walks your decision tree and applies your taste every time.

## 1. Encode the decision tree
Write the exact sequence, priority order, or binary keep-test the agent walks—not open-ended advice. Context still varies, so the output adapts, but the reasoning path stays predictable.

## 2. Write down the *why*
Pair every non-obvious rule with its reason. A bare rule is applied blindly (including where it shouldn't be) and fails on novel edge cases; a rule with reasoning lets the agent extend your logic to situations you never wrote down.

- Weak: `Start scale animations from 0.95.`
- Strong: `Start scale animations from 0.95, not 0 — elements appearing from nothing feel unnatural because real objects always have a visible shape.`

## 3. Be strict (cut soft hedges)
Ban qualifiers that leave room for interpretation: `try to`, `consider`, `reasonably`, `tasteful`, `where appropriate`, `generally`, `ideally`, `clean`, `nice`, `properly`, `usually`. They do not change agent behavior.

Replace them with:
- Concrete bounds, counts, or thresholds (`<= 300ms`, `2–4 queries`, `max 5 findings`, `> 3 lines`).
- Explicit defaults and stop conditions.
- High-weight directives (`Never`, `Always`, `Must`) reserved for rules that actually matter, always scoped with a reason.

## 4. Every line must earn its place
Audit sentence by sentence: *does this line change what the agent does?*

- **Delete** explanations of things agents already know (what CSS transforms, modals, or git worktrees are, basic framework usage, generic best practices). Obvious filler dilutes attention away from the rules that matter.
- **Keep** domain expertise, house constraints, non-obvious nuances, concrete failure modes, and exact commands/paths.

## 5. Keep each skill focused
Own one aspect or one mode per skill (e.g., drafting vs editing prose, live browser QA vs copy review, building vs reviewing). Focused skills trigger accurately, avoid overlap, and stay under 6,000 characters; detail goes in `references/`, read only when needed.

## 6. Authoring workflow (brain dump -> agent-compiled skill)
Agents consume skills, so have an agent compile your raw notes rather than hand-polishing prose:

1. Dump raw taste, edge cases, examples, and dislikes into a note.
2. Ask the agent to extract a `SKILL.md` under this standard: decision tree first, strict thresholds, *why* on every non-obvious rule, zero obvious filler, and a one-line description (40–220 characters) that says when to use it and which neighbor to use instead.
3. Iterate from real failures: whenever an agent makes a bad call on a task, add the missing *why* or tighten the threshold instead of adding generic reminders.
