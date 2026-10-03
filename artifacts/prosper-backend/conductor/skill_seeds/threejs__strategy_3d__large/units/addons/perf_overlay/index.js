// Performance overlay: F3 toggles a small panel with fps, draw calls and triangles, red when over the budget. The numbers are also reported
// to the play gate, so a template that blows its budget is visible in the published state.

/** Judge one sample against the budget: returns the list of broken limits (empty = within budget). */
export function overBudget(sample, budget) {
  const out = [];
  if (sample.drawCalls > budget.maxDrawCalls) out.push(`draw calls ${sample.drawCalls} > ${budget.maxDrawCalls}`);
  if (sample.triangles > budget.maxTriangles) out.push(`triangles ${sample.triangles} > ${budget.maxTriangles}`);
  if (sample.fps > 0 && sample.fps < budget.minFps) out.push(`fps ${sample.fps} < ${budget.minFps}`);
  return out;
}

export const addon = {
  id: 'perf_overlay',
  needs: ['renderer', 'uiRoot'],
  install(host, opts) {
    const renderer = host.cap('renderer'), root = host.cap('uiRoot');
    const budget = { maxDrawCalls: opts.maxDrawCalls || 400, maxTriangles: opts.maxTriangles || 600000, minFps: opts.minFps || 30 };
    const box = document.createElement('div');
    box.style.cssText = 'position:absolute;left:8px;bottom:8px;padding:6px 10px;font:12px monospace;background:rgba(0,0,0,.7);color:#9f9;border-radius:6px;display:none;z-index:9;pointer-events:none;white-space:pre';
    box.setAttribute('aria-hidden', 'true'); root.append(box);
    renderer.info.autoReset = false;
    let shown = false, frames = 0, acc = 0, cur = { drawCalls: 0, triangles: 0 }, last = { fps: 0, drawCalls: 0, triangles: 0 }, broken = [];
    const onKey = (e) => { if (e.code === 'F3') { e.preventDefault(); shown = !shown; box.style.display = shown ? 'block' : 'none'; } };
    const win = typeof window !== 'undefined' ? window : globalThis;
    if (win.addEventListener) win.addEventListener('keydown', onKey);
    return {
      update(dt) {
        // post-processing renders several passes a frame and renderer.info resets on every render() call: count a whole frame by
        // resetting by hand (autoReset off) once per update, after reading what the frame drew
        const info = renderer.info.render; cur = { drawCalls: info.calls, triangles: info.triangles }; renderer.info.reset();
        frames++; acc += dt;
        if (acc < 0.5) return;
        last = { fps: Math.round(frames / acc), ...cur };
        frames = 0; acc = 0; broken = overBudget(last, budget);
        box.style.color = broken.length ? '#f88' : '#9f9';
        box.textContent = `${last.fps} fps\n${last.drawCalls} draw calls\n${last.triangles} triangles` + (broken.length ? '\nOVER: ' + broken.join(', ') : '');
      },
      destroy() { renderer.info.autoReset = true; if (win.removeEventListener) win.removeEventListener('keydown', onKey); box.remove(); },
      report: () => ({ ...last, overBudget: broken.length > 0 }),
      selfTest: async () => { const ok = overBudget({ drawCalls: 10, triangles: 10, fps: 60 }, budget).length === 0 && overBudget({ drawCalls: 9999, triangles: 10, fps: 60 }, budget).length === 1; return { ok, detail: 'budget check' }; },
    };
  },
};
