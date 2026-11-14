// Camera rigs. Each has update(dt, target...) and writes to the THREE camera. A shake is shared via `Shake`.
import * as THREE from 'three';
import { damp, dampAngle, clamp, a11y } from './util.js';

export class Shake {
  constructor() { this.trauma = 0; }
  add(v) { if (a11y.reducedMotion) return; this.trauma = Math.min(1, this.trauma + v); }
  update(dt) { this.trauma = Math.max(0, this.trauma - dt * 1.6); }
  offset(out = new THREE.Vector3()) {
    if (a11y.reducedMotion) return out.set(0, 0, 0);
    const s = this.trauma * this.trauma * 0.6, t = performance.now() * 0.05;
    return out.set(Math.sin(t * 1.3) * s, Math.sin(t * 1.9) * s, Math.sin(t * 1.1) * s);
  }
}

// Third-person chase camera: behind and above `target`, orbiting with yaw/pitch, smoothed.
// window.PROSPER_CAMERA (set before load) adjusts the template's framing without rebuilding it, so framing can be judged
// and tuned by the pipeline: { distance: x, height: x (multipliers), fov, pitch (chase), tilt (top-down) }.
function camOverride() { return (typeof window !== 'undefined' && window.PROSPER_CAMERA) || {}; }

export class ChaseCam {
  constructor(camera, { distance = 9, height = 4.5, lookHeight = 1.4, stiffness = 6, fov = 55, minPitch = -0.2, maxPitch = 0.9 } = {}) {
    const C = camOverride(); distance *= C.distance ?? 1; height *= C.height ?? 1; fov = C.fov ?? fov;
    Object.assign(this, { camera, distance, height, lookHeight, stiffness, minPitch, maxPitch });
    this.yaw = 0; this.pitch = C.pitch ?? 0.35; this.shake = new Shake();
    this._p = new THREE.Vector3(); this._look = new THREE.Vector3(); this._tmp = new THREE.Vector3();
    camera.fov = fov; camera.updateProjectionMatrix();
  }
  look(dx, dy) { this.yaw -= dx; this.pitch = clamp(this.pitch + dy, this.minPitch, this.maxPitch); }
  // `facing` (optional): ease the camera yaw behind the target's heading (for vehicles)
  update(dt, target, facing) {
    if (facing !== undefined) this.yaw = dampAngle(this.yaw, facing, 2.5, dt);
    const h = this.height * (0.6 + this.pitch), d = this.distance;
    this._p.set(target.x + Math.sin(this.yaw) * d, target.y + h, target.z + Math.cos(this.yaw) * d);
    this.camera.position.x = damp(this.camera.position.x, this._p.x, this.stiffness, dt);
    this.camera.position.y = damp(this.camera.position.y, this._p.y, this.stiffness, dt);
    this.camera.position.z = damp(this.camera.position.z, this._p.z, this.stiffness, dt);
    this.shake.update(dt); this.camera.position.add(this.shake.offset(this._tmp));
    this.camera.lookAt(target.x, target.y + this.lookHeight, target.z);
  }
  // Camera-relative move vector for input {x, y}: forward is away from the camera.
  moveVector(input, out = new THREE.Vector3()) {
    const s = Math.sin(this.yaw), c = Math.cos(this.yaw);
    return out.set(input.x * c - input.y * s, 0, -input.x * s - input.y * c);
  }
}

// Fixed-angle top-down / isometric camera that follows a point (strategy, twin-stick, tower defense).
export class TopDownCam {
  constructor(camera, { height = 22, tilt = 0.95, yaw = 0, stiffness = 5, fov = 40 } = {}) {
    const C = camOverride(); height *= C.height ?? 1; tilt = C.tilt ?? tilt; fov = C.fov ?? fov;
    Object.assign(this, { camera, height, tilt, yaw, stiffness });
    this.center = new THREE.Vector3(); this.shake = new Shake(); this._tmp = new THREE.Vector3();
    camera.fov = fov; camera.updateProjectionMatrix();
  }
  update(dt, target) {
    if (target) { this.center.x = damp(this.center.x, target.x, this.stiffness, dt); this.center.z = damp(this.center.z, target.z, this.stiffness, dt); }
    const back = this.height / Math.tan(this.tilt);
    this.camera.position.set(this.center.x + Math.sin(this.yaw) * back, this.height, this.center.z + Math.cos(this.yaw) * back);
    this.shake.update(dt); this.camera.position.add(this.shake.offset(this._tmp));
    this.camera.lookAt(this.center.x, 0, this.center.z);
  }
  // Ground-plane point under a screen position (for aiming/placing).
  groundAt(ndcX, ndcY, y = 0, out = new THREE.Vector3()) {
    const ray = new THREE.Raycaster(); ray.setFromCamera({ x: ndcX, y: ndcY }, this.camera);
    const t = (y - ray.ray.origin.y) / ray.ray.direction.y;
    return out.copy(ray.ray.origin).addScaledVector(ray.ray.direction, t);
  }
}

// First-person camera at `target` + eye height, driven by yaw/pitch from the input look axis.
export class FirstPersonCam {
  constructor(camera, { eye = 1.6, fov = 75 } = {}) { Object.assign(this, { camera, eye }); this.yaw = 0; this.pitch = 0; this.shake = new Shake(); camera.fov = fov; camera.updateProjectionMatrix(); this._e = new THREE.Euler(0, 0, 0, 'YXZ'); this._t = new THREE.Vector3(); }
  look(dx, dy) { this.yaw -= dx; this.pitch = clamp(this.pitch - dy, -1.4, 1.4); }
  update(dt, target) {
    this.shake.update(dt);
    this.camera.position.set(target.x, target.y + this.eye, target.z).add(this.shake.offset(this._t));
    this._e.set(this.pitch, this.yaw, 0); this.camera.quaternion.setFromEuler(this._e);
  }
}
