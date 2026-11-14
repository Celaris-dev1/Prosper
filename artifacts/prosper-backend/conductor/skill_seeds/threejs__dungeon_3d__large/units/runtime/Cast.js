// Casting for templates that build their characters in code (no model files): the pipeline's model shop
// (conductor/model_shop) makes brief-specific models and names them in window.PROSPER_CAST as { castName: shopModel }.
//
//   const rig = castInto('mech', buildMech());
//
// keeps the template's own rig (its groups, userData hooks such as legs or an arm, and its glow sprites) so every line
// of template code that moves it still works, hides the rig's meshes, and puts the shop model inside it, scaled to the
// rig's height. With no cast for that name, or no shop models on the page, the rig comes back unchanged.
// A template lists the names it offers in asset_manifest/castable.json: { "mech": "the player's hover mech", ... }.
import * as THREE from 'three';

const _box = new THREE.Box3(), _size = new THREE.Vector3();

export function castInto(name, rig, { keepGlow = true } = {}) {
  const cast = typeof globalThis !== 'undefined' && globalThis.PROSPER_CAST && globalThis.PROSPER_CAST[name];
  const PM = cast && globalThis.ProsperModels;
  if (!rig || !PM || !PM.has || !PM.has(cast)) return rig;
  try {
    rig.updateMatrixWorld(true);
    _box.setFromObject(rig).getSize(_size);
    const h = Math.max(0.2, _size.y), base = _box.min.y - rig.position.y;
    const model = PM.make(cast);
    const mb = new THREE.Box3().setFromObject(model), ms = mb.getSize(new THREE.Vector3());
    model.scale.multiplyScalar(h / Math.max(1e-6, ms.y));
    model.position.y = base - mb.min.y * (h / Math.max(1e-6, ms.y));
    rig.traverse((o) => {
      if (!o.isMesh) return;
      const m = Array.isArray(o.material) ? o.material[0] : o.material;
      const glow = keepGlow && m && (m.blending === THREE.AdditiveBlending || (m.transparent && m.opacity < 0.6));
      if (!glow) o.visible = false;
    });
    model.traverse((o) => { if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; } });
    model.userData.castModel = true;
    rig.add(model);
    rig.userData.cast = cast; rig.userData.castModel = model; rig.userData.parts = model.userData.parts || {};
  } catch (e) {
    console.warn('[cast]', name, e && e.message);
  }
  return rig;
}
