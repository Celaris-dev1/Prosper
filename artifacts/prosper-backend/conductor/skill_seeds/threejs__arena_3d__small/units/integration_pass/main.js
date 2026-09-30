import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { installProbe } from '../prosper/prosper-probe.js';
import { Effects } from '../fx_system/Effects.js';
import { ArenaWorld } from '../arena_world/ArenaWorld.js';
import { PlayerController } from '../player_controller/PlayerController.js';
import { EnemyAI } from '../enemy_ai/EnemyAI.js';
import { Hud } from '../hud_ui/Hud.js';
import { NetSession } from '../net_client/NetSession.js';
import { RemotePlayers } from '../net_client/RemotePlayers.js';

const WAVES_TO_WIN = 5;
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
document.body.style.cssText = 'margin:0;overflow:hidden;background:#02030a';
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene(); scene.name = 'arena';
const camera = new THREE.PerspectiveCamera(52, 1, 0.1, 400);
const fx = new Effects(scene);
const world = new ArenaWorld(scene, renderer);
const player = new PlayerController(scene, world, fx);
const enemies = new EnemyAI(scene, world, fx);
let mode = 'menu', score = 0, camYaw = 0, waveDelay = 0, lastHealth = 100;

// bloom makes every emissive part (neon strips, cores, bolts, beacons) glow
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloom = new UnrealBloomPass(new THREE.Vector2(512, 288), 0.42, 0.38, 0.72);
composer.addPass(bloom);
composer.addPass(new OutputPass());

const remotes = new RemotePlayers(scene);
let net = null;
const params = new URLSearchParams(location.search);
const hud = new Hud(() => { if (mode !== 'playing') { leaveOnline(); start(); } }, () => startOnline());
installProbe(renderer, { sceneName: () => (mode === 'playing' ? 'arena' : mode) });

function publish() {
  window.__prosperState = { mode, score, wave: enemies.wave, health: player.health, enemies: enemies.list.length };
}
function start() {
  score = 0; waveDelay = 0; camYaw = 0; lastHealth = 100; player.reset(); enemies.clear(); enemies.spawnWave();
  mode = 'playing'; hud.showPlaying(); publish();
}
async function startOnline(guest = '', room = 'arena1') {
  if (mode === 'playing') return;
  hud.setStatus('connecting...');
  try { net = await new NetSession().start(params.get('room') || room, guest); }
  catch (e) { net = null; hud.setStatus('online play needs the game server (' + (e.message || 'offline') + ')'); return; }
  start();
}
function leaveOnline() { if (net) { net.close(); net = null; } remotes.clear(); window.__prosperNet = undefined; }

function finish(won) {
  mode = 'over'; hud.showOver(score, enemies.wave, won); publish();
  fx.burst(player.position.clone().setY(1.2), won ? 0x27e6ff : 0xff2e9a, 80, 12);
}

addEventListener('keydown', (e) => { if (e.code === 'Enter' && mode !== 'playing') start(); });
addEventListener('mousemove', (e) => { if (mode === 'playing' && (e.buttons & 2)) camYaw -= e.movementX * 0.005; });
addEventListener('contextmenu', (e) => e.preventDefault());
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h); composer.setSize(w, h); bloom.resolution.set(Math.max(256, w >> 1), Math.max(144, h >> 1));
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

const clock = new THREE.Clock();
const camTarget = new THREE.Vector3(), look = new THREE.Vector3();
function frame() {
  requestAnimationFrame(frame);
  const dt = Math.min(clock.getDelta(), 0.05);   // long frames (slow machines) slow the game down, never teleport it
  world.update(dt); fx.update(dt);
  if (net) remotes.update(dt, net.remotes, mode === 'playing');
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
    if (net) {
      net.sendInput(player.intent.x, player.intent.z);
      const l = net.local;       // the server is the authority on position: glide to it, snap if far
      if (l) {
        const dx = l.x - player.position.x, dz = l.z - player.position.z;
        if (Math.hypot(dx, dz) > 2.5) { player.position.x = l.x; player.position.z = l.z; }
        else { player.position.x += dx * Math.min(1, dt * 6); player.position.z += dz * Math.min(1, dt * 6); }
      }
    }
    hud.update(score, player.health, enemies.wave);
    publish();
  } else if (mode === 'menu') { camYaw += dt * 0.12; }   // the menu orbits the arena
  // chase camera: behind and above the player (orbits the centre on the menu), with a little shake
  const focus = mode === 'menu' ? look.set(0, 1, 0) : player.position;
  camTarget.set(Math.sin(camYaw) * 11 + focus.x, 6.6 + (mode === 'menu' ? 4 : 0), Math.cos(camYaw) * 11 + focus.z);
  camera.position.lerp(camTarget, Math.min(1, dt * 6));
  if (fx.shakeAmt > 0) camera.position.add(new THREE.Vector3((Math.random() - 0.5) * fx.shakeAmt, (Math.random() - 0.5) * fx.shakeAmt, (Math.random() - 0.5) * fx.shakeAmt));
  camera.lookAt(focus.x, 1.4, focus.z);
  composer.render(dt);
}
hud.showMenu(); publish(); frame();
// ?online=1[&guest=NAME][&room=ROOM] joins a room straight away (the multiplayer gate uses this)
if (params.get('online')) startOnline(params.get('guest') || '', params.get('room') || 'arena1');
