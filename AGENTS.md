# agent-skills

Source for Cohen's own skills. Validate with `scripts/check.sh`.

- Install third-party skills from upstream with `npx -y skills@latest`; never copy them here. Before replacing one, compare lock ownership, overlays and the source/install diff. A missing lock entry means unknown origin.
- Publishing, weekly updates and guard hooks: `skills/maintain-skill-library/SKILL.md`.
