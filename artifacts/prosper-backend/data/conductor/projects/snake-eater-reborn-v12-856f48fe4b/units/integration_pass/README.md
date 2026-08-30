# Snake Eater Reborn v12

A snake survival game in a desert. Control a snake, eat food pellets to grow, and avoid walls and your own tail.

## Setup

### Prerequisites
- Node.js (v18+)
- npm or yarn

### Installation
```bash
npm install
```

### Development
```bash
npm run dev
```

### Production Build
```bash
npm run build
```

The built files will be in `dist/`.

## Environment Variables

Create a `.env` file in the project root (or set in your hosting environment):

| Variable | Description | Default |
|----------|-------------|---------|
| `GAME_WIDTH` | Game canvas width in pixels | `800` |
| `GAME_HEIGHT` | Game canvas height in pixels | `600` |
| `GAME_BACKGROUND` | Background color (hex or named) | `#2d2d2d` |
| `DEBUG` | Set to `"true"` to enable Phaser debug mode | `false` |

Example:
```
GAME_WIDTH=1024
GAME_HEIGHT=768
GAME_BACKGROUND=#1a1a2e
DEBUG=false
```

## Deploy Guide

This is a static client-side application. Deploy the `dist/` folder to any static hosting service:

- **Netlify**: Drag-and-drop `dist/` or connect your repository.
- **Vercel**: Import project, set build command `npm run build`, output `dist`.
- **GitHub Pages**: Use `gh-pages` branch or Actions workflow.

No server-side configuration is required. Ensure environment variables are set in the hosting platform's settings if needed.

## Security Notes

- No server endpoints; all logic runs client-side.
- User inputs (keyboard/mouse) are validated by Phaser's input system.
- No secrets are stored in the codebase.
- Environment variables are read at build time and are not exposed to the client unless prefixed with `VITE_` (Vite convention). This project uses `import.meta.env` which only exposes variables prefixed with `VITE_` by default. For security, do not prefix sensitive values with `VITE_`.