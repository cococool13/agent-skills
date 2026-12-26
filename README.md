# Agent skills

Install a workflow for the job you’re doing in Cursor, Claude Code, Codex, or another coding agent.

## Start here (2 minutes)

```sh
npx skills add cococool13/agent-skills
```

Choose the skills and agents you use. Review any example paths before running a skill. Keep personal defaults in your own `~/.agents/AGENTS.md`.

## Personal skills (31)

| Job | Skills |
| --- | --- |
| Build and release | [Start a product](skills/new-build-recipe/SKILL.md), [audit a repo](skills/repo-upgrade/SKILL.md), [review a branch or PR](skills/review/SKILL.md), [ship a change](skills/ship/SKILL.md), [deploy to Cloudflare](skills/deploy-cloudflare/SKILL.md), [resolve a scanner block](skills/gitleaks-preflight/SKILL.md), [reframe for a Move 37](skills/move-37/SKILL.md) |
| Audit and harden | [Audit an iPhone app](skills/app-upgrade/SKILL.md), [audit a Mac app](skills/mac-app-upgrade/SKILL.md), [audit a website](skills/website-upgrade/SKILL.md) |
| iOS simulators | [Manage the simulator pool](skills/sim-pool/SKILL.md), [slim a simulator](skills/slim-sim/SKILL.md) |
| Writing and docs | [Glaze a product](skills/glaze/SKILL.md), [Humanize prose](skills/human-writing/SKILL.md), [draft copy with Neon](skills/neon-writer/SKILL.md), [style a document](skills/doc-style/SKILL.md), [rewrite a prompt](skills/prompt-rewrite/SKILL.md), [make a prompt deeper](skills/be-ambitious/SKILL.md) |
| Agent setup and browser | [Audit your agent setup](skills/ai-stack-audit/SKILL.md), [configure agent setup](skills/agent-setup/SKILL.md), [maintain your skill library](skills/maintain-skill-library/SKILL.md), [create a hook](skills/create-hook/SKILL.md), [log a papercut](skills/log-papercut/SKILL.md), [catch up on unfinished work](skills/catch-up/SKILL.md), [route browser and Mac automation](skills/agent-browsing/SKILL.md), [build a canvas](skills/canvas/SKILL.md), [pick a UI component library](skills/use-ui-libraries/SKILL.md) |
| Media and editing | [Edit a video cut](skills/edit-the-cut/SKILL.md), [generate images with Gemini](skills/gemini-image-gen/SKILL.md) |
| Launch and research | [Test a launch](skills/launch-qa/SKILL.md), [check billing and analytics](skills/stack-check/SKILL.md), [choose a research tool](skills/web-research-routing/SKILL.md), [research UI from real products](skills/mobbin-design/SKILL.md), [simplify screens and flows](skills/subtract/SKILL.md), [fix typography](skills/typography/SKILL.md) |
| Machine and devices | [Clean up your Mac](skills/mac-cleanup/SKILL.md), [debloat and speed up a TV](skills/tv-debloat/SKILL.md) |

## Third-party skills I use (from their authors)

Installed directly from upstream with `npx skills add <owner/repo>` (never copied into this repo):

| Area | Upstream repos |
| --- | --- |
| Apple, App Store & subscriptions | [rorkai/app-store-connect-cli-skills](https://github.com/rorkai/app-store-connect-cli-skills) (`asc-*`) · [RevenueCat/ai-toolkit](https://github.com/RevenueCat/ai-toolkit) · [ParthJadhav/app-store-screenshots](https://github.com/ParthJadhav/app-store-screenshots) · [Siddhu7007/screen-time-api-agent-skill](https://github.com/Siddhu7007/screen-time-api-agent-skill) · [appllama/appllama-skills](https://github.com/appllama/appllama-skills) |
| Design, motion & UI craft | [emilkowalski/skills](https://github.com/emilkowalski/skills) · [greensock/gsap-skills](https://github.com/greensock/gsap-skills) · [motiondivision/ai-kit](https://github.com/motiondivision/ai-kit) · [nutlope/hallmark](https://github.com/nutlope/hallmark) · [pbakaus/impeccable](https://github.com/pbakaus/impeccable) · [referodesign/refero_skill](https://github.com/referodesign/refero_skill) · [figma/mcp-server-guide](https://github.com/figma/mcp-server-guide) · [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) · [NiazMorshed2007/reanimate](https://github.com/NiazMorshed2007/reanimate) · [heydamir/unslop](https://github.com/heydamir/unslop) · [felipebasurto/unslop-ui](https://github.com/felipebasurto/unslop-ui) |
| Video & media | [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) · [mirage-hq/Tesseract](https://github.com/mirage-hq/Tesseract) · [google-gemini/gemini-skills](https://github.com/google-gemini/gemini-skills) |
| Engineering, review & security | [mattpocock/skills](https://github.com/mattpocock/skills) · [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) · [t3dotgg/tstack](https://github.com/t3dotgg/tstack) · [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) · [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills) · [vercel-labs/skills](https://github.com/vercel-labs/skills) |
| ASO | [alexszczurek/before-skills](https://github.com/alexszczurek/before-skills) · [Kronop/vibe-aso](https://github.com/Kronop/vibe-aso) |

App-owned and project-local companion skills installed separately: Ardia (`ardia`, `cua-driver`) and Stacks (`stacks`, `grokbot-handoff`).
