---
name: gemini-image-gen
description: "Make or edit an image with Google Nano Banana through the local gemini-image-gen command. For video, music, speech or masks use gemini-api-cli."
---

# Gemini image generation

For any image generation in any project, use this CLI. Do not use Midjourney, DALL-E, Imagen (shut down), or the `gemini` MCP `generate_content` tool (it returns multi-megabyte base64 and blows the context window).

```bash
gemini-image-gen \
  --out /absolute/path/to/file.png \
  --prompt "Your prompt" \
  --aspect 1:1 \
  --size 1K
```

- Installed at `~/.local/bin/gemini-image-gen` (symlinked to `~/.claude/bin/gemini-image-gen`).
- Default `--model latest` picks the current Nano Banana (today `gemini-nano-banana-3`) from a live model list when `GEMINI_API_KEY` is in the environment, otherwise a docs fallback, cached 24h. Refresh with `--refresh-models` or `--list-models`.
- `--model pro` is Nano Banana Pro (`gemini-3-pro-image`); `--model lite` is `gemini-3.1-flash-lite-image` when you need speed and volume.
- You can still pass a full model id.
- Sizes: `1K` (default, cheapest), `2K`, `4K`, `8K`. Aspects include `1:1`, `16:9`, `9:16`, `4:5`, `4:3`.
- Nano Banana 3 controls: `--background auto|opaque|transparent` (RGBA PNG) and `--task upscale|svg_layering`. For binary `--mask` edits, search grounding, or `--previous-interaction-id` multi-turn editing, use `gemini-api image` (`gemini-api-cli` skill).
- Edits: add one or more `--ref /path/to/image.png`.
- People: `--person none|adult|all`.
- Auth is Vertex ADC; the command already knows the Google Cloud project. Do not print, echo, or log API keys or tokens.
- If the model returns more than one image, the CLI saves the last unless you pass `--all`.
- Reply with the saved path, dimensions, byte size, and model id. Never paste image bytes or base64.

For video, use Google's latest video models: Gemini Omni (`gemini-omni-1.2-flash`) or Veo 3.1 GA (`veo-3.1-generate-001`). Veo 3.1 previews on the Gemini API were shut down.

For photoreal product shots (phone stacks, device backs, materials), describe camera, lens, lighting, surface, and what must not look synthetic. Start at `1K` for drafts; use `2K` for finals.
