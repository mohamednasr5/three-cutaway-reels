# Voice: Algieba, Egyptian colloquial

**Voice**: Gemini built-in `Algieba`. Model `gemini-2.5-flash-preview-tts`. Brief: مصري عامي، نبرة ودودة وسريعة كأنك
بتشرح لصاحبك، بدون فصحى. (The style prompt in `scripts/gemini_tts.py` encodes exactly this, in English, because
English instructions are followed more reliably and are almost never read aloud.)

## Writing rules for the narration
1. **Colloquial spelling as spoken**: ده/دي، إيه، علشان، كده، مفيش، بتعمل، هتشوف، جوه، ليه. Never: هذا، لأن، حيث، يُعتبر.
2. **Name first**: put the thing being revealed at the start of the sentence ("الأوتار دي بتعدّي…"), because the layer
   fades in at the start of the segment. The viewer must see it when they hear it.
3. **One idea per step**, 80-110 characters (~6-8 s). A step over 230 chars is rejected by `check`.
4. **Hook** (first segment): a question or surprise + invitation to go inside. ≤ 100 chars.
5. **Numbers in the spoken text as words** ("تلات مليمترات" not "3 مم"). Digits are fine in captions only if you
   use the `spoken` field to give the voice the word form.
6. **Tashkeel only where a word is ambiguous** (السُّلاميات، الضفر). Full diacritics make the voice stiff.
7. **Foreign / Latin names**: give the voice an Arabic spelling in `spoken` (page name -> محمد حماد).
8. **Punctuation steers rhythm**: «،» short breath, «.» full stop, «!» energy, «؟» rising question. Avoid long
   parentheses and em-dashes.
9. Be accurate. No invented numbers. If unsure, say it qualitatively ("حوالي").

## Fixed outro (always)
Voice: **تابع صفحة محمد حماد علشان تشوف معلومات كتير**. On screen at the same instant: card with the page name
`mohamed hammad`, "تابع صفحة", follow button, and the signature (المهندس محمد حماد). Configured by
`page`, `page_spoken`, `signature`, `outro_line1`, `outro_line2` in reel.json.

## Troubleshooting
- Voice reads the instruction aloud / speaks English: shorten `voice.style`; keep it ending with "Say".
- Wrong dialect (too formal): add dialect words to the text itself; they steer the voice more than any prompt.
- 429 errors: `voice --delay 8`. Cached lines are never re-requested.
- One line sounds off: change one word in that segment's text (new cache key) and re-run `voice`.
- Always `voicetest "…"` a tricky line before spending a full run.
