# Video and speech prompt rules (Gemini Omni / TTS)

Load this file only when rewriting a prompt for video generation (Gemini Omni / Omni 1.2 Flash) or speech generation (Gemini TTS).

## Video (Gemini Omni / Omni 1.2 Flash)
- Write natural, descriptive prose. Avoid comma-stuffed quality tags ("4k, ultra detailed, cinematic masterpiece").
- Structure in order:
  1. Subject and setting
  2. One primary action
  3. Camera direction (e.g., locked off, slow push in, "one continuous tracking shot" to prevent unwanted cuts)
  4. Lighting and visual style
  5. Synchronized audio or dialogue
  6. Format and duration
- State explicitly how reference images or source clips should be used.
- For iterative edits, state explicitly what stays identical and change one thing at a time.

## Speech (Gemini TTS)
- Prompt like a voice director using short labeled sections: **Audio Profile**, **Scene**, and **Director's Notes**.
- Strictly separate spoken lines from directions with a clear delimiter (e.g., `#### TRANSCRIPT`) so directions are never read aloud.
- Use inline cues (`[whispers]`, brief pauses) sparingly.
