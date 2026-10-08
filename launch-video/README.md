# Prosper launch video

A 60-second, 1920x1080, 30 fps Remotion project. Composition id: `ProsperLaunch` (1800 frames).

## Preview

```bash
npm install
npx remotion studio
```

Open the URL it prints and select `ProsperLaunch`.

## Scene timing

| Time    | Scene       | File                      |
|---------|-------------|---------------------------|
| 0-4 s   | Hook        | `src/scenes/Hook.tsx`     |
| 4-9 s   | Old way     | `src/scenes/OldWay.tsx`   |
| 9-12 s  | Wordmark    | `src/scenes/Wordmark.tsx` |
| 12-20 s | Prompt      | `src/scenes/Prompt.tsx`   |
| 20-30 s | Pipeline    | `src/scenes/Pipeline.tsx` |
| 30-42 s | Footage     | `src/scenes/Footage.tsx`  |
| 42-50 s | Numbers     | `src/scenes/Numbers.tsx`  |
| 50-55 s | Ownership   | `src/scenes/Ownership.tsx`|
| 55-60 s | End         | `src/scenes/End.tsx`      |

Scene boundaries live in `SCENES` in `src/Video.tsx`. Colours are in `src/theme.ts`.
The shared backdrop (black, grid, gradient, glow) is `src/Background.tsx`.

## Drop in real footage

Put files in `public/footage/` named `clip1.mp4` to `clip8.mp4`. Slot N uses `clipN.mp4`
when it exists and falls back to the dark placeholder when it does not. Nothing else needs
to change. Slot titles and the 2D/3D tag come from `src/footage.ts`.

## Fill in stats

Edit `src/stats.ts`:

```ts
export const stats = { builds: 50, passed: null, medianMinutes: null };
```

Set `passed` and `medianMinutes` to real numbers. While a value is `null` the video shows
"—" with an amber PLACEHOLDER tag, so unmeasured numbers cannot ship by accident.

## Add audio (optional)

Put any of these in `public/audio/`. Missing files are skipped:

- `bed.mp3`: background music bed, played at volume 1 for the whole video (file is pre-levelled to about -18 LUFS)
- `tick.wav`: plays on each pipeline gate
- `click.wav`: plays when the Send button is clicked

No music is included or downloaded. Add your own licensed track.

## Fonts

The three families are self-hosted in `public/fonts/` and registered in `src/fonts.ts`:

- Newsreader italic (headlines), `newsreader-italic.woff2`
- Zalando Sans (UI), `zalando-sans.woff2`
- Geist Mono (logs), `geist-mono.woff2`

Each is the latin subset of the Google Fonts variable font. They were downloaded from the
Google Fonts CSS API. Google's CDN is not loaded at render time, so renders work offline
and behind TLS-intercepting proxies.

## Render

Stills (for checking a frame):

```bash
npx remotion still ProsperLaunch out/stills/f0500.png --frame=500
```

Full draft:

```bash
npx remotion render ProsperLaunch out/draft.mp4 --concurrency=2
```

`--concurrency=2` keeps CPU use modest. If Remotion cannot find a browser, pass
`--browser-executable=<path to chrome or headless_shell>`.

## Checks

```bash
npm run typecheck   # tsc --noEmit
```
