import * as THREE from 'three';
import { installProbe } from '../prosper/prosper-probe.js';
import { ArenaWorld } from '../arena_world/ArenaWorld.js';
import { PlayerController } from '../player_controller/PlayerController.js';
import { EnemyAI } from '../enemy_ai/EnemyAI.js';
import { Hud } from '../hud_ui/Hud.js';

const WAVES_TO_WIN = 5;
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.1;
document.body.style.cssText = 'margin:0;overflow:hidden;background:#02030a';
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene(); scene.name = 'arena';
const camera = new THREE.PerspectiveCamera(62, 1, 0.1, 300);
const world = new ArenaWorld(scene);
const player = new PlayerController(scene, world);
const enemies = new EnemyAI(scene, world);
let mode = 'menu', score = 0, camYaw = 0, waveDelay = 0, lastPublished = '';

const hud = new Hud(() => { if (mode !== 'playing') start(); });
installProbe(renderer, { sceneName: () => (mode === 'playing' ? 'arena' : mode) });

function publish() {
  window.__prosperState = { mode, score, wave: enemies.wave, health: player.health, enemies: enemies.list.length };
}
function start() {
  score = 0; waveDelay = 0; camYaw = 0; player.reset(); enemies.clear(); enemies.spawnWave();
  mode = 'playing'; hud.showPlaying(); publish();
}
function finish(won) { mode = 'over'; hud.showOver(score, enemies.wave, won); publish(); }

addEventListener('keydown', (e) => { if (e.code === 'Enter' && mode !== 'playing') start(); });
addEventListener('mousemove', (e) => { if (mode === 'playing' && (e.buttons & 2)) camYaw -= e.movementX * 0.005; });
addEventListener('contextmenu', (e) => e.preventDefault());
function resize() { renderer.setSize(innerWidth, innerHeight); camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();

const clock = new THREE.Clock();
const camTarget = new THREE.Vector3();
function frame() {
  requestAnimationFrame(frame);
  const dt = Math.min(clock.getDelta(), 0.05);   // long frames (slow machines) slow the game down, never teleport it
  if (mode === 'playing') {
    if (player.keys.has('KeyQ')) camYaw += dt * 2; if (player.keys.has('KeyR')) camYaw -= dt * 2;
    player.update(dt, camYaw, enemies.list);
    enemies.update(dt, player);
    score += enemies.hit(player.bolts, scene) * 100;
    if (!enemies.list.length) {
      waveDelay += dt;
      if (waveDelay > 1.4) { waveDelay = 0; if (enemies.wave >= WAVES_TO_WIN) finish(true); else enemies.spawnWave(); }
    }
    if (player.health <= 0) finish(false);
    hud.update(score, player.health, enemies.wave);
    publish();
  }
  // chase camera: behind the player, looking slightly ahead
  const back = new THREE.Vector3(Math.sin(camYaw) * 11, 7.5, Math.cos(camYaw) * 11);
  camTarget.copy(player.position).add(back);
  camera.position.lerp(camTarget, Math.min(1, dt * 6));
  camera.lookAt(player.position.x, 1.2, player.position.z);
  renderer.render(scene, camera);
}
hud.showMenu(); publish(); frame();
