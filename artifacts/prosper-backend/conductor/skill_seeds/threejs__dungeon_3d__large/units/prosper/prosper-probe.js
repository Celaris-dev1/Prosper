// Pipeline-owned state reporter for the 3D play gate (same window.__prosper shape as the Godot probe).
// Call installProbe(renderer) once, right after creating the WebGLRenderer. Mark every controllable or
// hostile thing (player, enemies, vehicles) with mesh.userData.body = true; hide it (visible = false) while it is not in play. Units must not edit this file.
// A game can publish its own numbers with: window.__prosperState = { score, wave, health }.
const r = (n) => Math.round(n * 100) / 100;

export function installProbe(renderer, opts = {}) {
  let last = null, frames = 0, lastFrames = 0, lastT = performance.now(), fps = 0;
  const orig = renderer.render.bind(renderer);
  // post-processing passes render full-screen quads with an orthographic camera: only the game's own (perspective) render counts
  renderer.render = (scene, camera) => { if (camera.isPerspectiveCamera) { last = { scene, camera }; frames++; } return orig(scene, camera); };

  setInterval(() => {
    if (!last) return;
    const now = performance.now();
    fps = Math.round(((frames - lastFrames) * 1000) / Math.max(1, now - lastT));
    lastFrames = frames; lastT = now;
    const { scene, camera } = last;
    const bodies = [];
    scene.traverse((o) => {
      if (bodies.length >= 64 || !o.userData || !o.userData.body || !o.visible) return;   // hidden things are not in play
      const e = o.matrixWorld.elements;
      bodies.push({ n: (o.name || 'body') + '-' + o.id, p: [r(e[12]), r(e[13]), r(e[14])] });
    });
    const ce = camera.matrixWorld.elements;
    window.__prosper = {
      frames, t: r(now / 1000), fps,
      scene: '', scene_name: (opts.sceneName && opts.sceneName()) || scene.name || 'scene',
      bodies,
      cam: [r(ce[12]), r(ce[13]), r(ce[14]), r(camera.rotation.x), r(camera.rotation.y), r(camera.rotation.z)],
      state: window.__prosperState || {},
      ui: (document.body.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 240),
      uid: (window.__prosperNet && window.__prosperNet.uid) || 1,
      peers: (window.__prosperNet && window.__prosperNet.peers) || [],
      net: window.__prosperNet || null,
    };
  }, 250);
}
