var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __esm = (fn, res) => function __init() {
  return fn && (res = (0, fn[__getOwnPropNames(fn)[0]])(fn = 0)), res;
};
var __commonJS = (cb, mod) => function __require() {
  return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
};
var __export = (target, all) => {
  for (var name in all)
    __defProp(target, name, { get: all[name], enumerable: true });
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __reExport = (target, mod, secondTarget) => (__copyProps(target, mod, "default"), secondTarget && __copyProps(secondTarget, mod, "default"));
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

// ../../../../../tmp/tmpzid5alj1/player_controller/scenes/GameScene.js
import Phaser from "phaser";
var GameScene;
var init_GameScene = __esm({
  "../../../../../tmp/tmpzid5alj1/player_controller/scenes/GameScene.js"() {
    GameScene = class extends Phaser.Scene {
      preload() {
        this.load.image("hint_starfield_background", "asset_manifest/assets/downloaded/hint_starfield_background/bg_1_1.png");
      }
      create() {
        this.ship = this.add.rectangle(400, 300, 40, 40, 65280);
        this.cursors = this.input.keyboard.createCursorKeys();
        this.enterKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.ENTER);
        this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
        window.__steps = 0;
      }
      update(_time, _delta) {
        this.step++;
        window.__steps = this.step;
        const speed = 200;
        if (this.cursors.left.isDown) {
          this.ship.x -= speed * (_delta / 1e3);
        } else if (this.cursors.right.isDown) {
          this.ship.x += speed * (_delta / 1e3);
        }
        if (this.cursors.up.isDown) {
          this.ship.y -= speed * (_delta / 1e3);
        } else if (this.cursors.down.isDown) {
          this.ship.y += speed * (_delta / 1e3);
        }
        if (Phaser.Input.Keyboard.JustDown(this.enterKey) || Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
          console.log("Fire!");
        }
      }
      constructor() {
        super("GameScene");
        this.step = 0;
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/player_controller/main.ts
import Phaser2 from "phaser";
var require_main = __commonJS({
  "../../../../../tmp/tmpzid5alj1/player_controller/main.ts"() {
    init_GameScene();
    var config = {
      type: Phaser2.AUTO,
      width: 800,
      height: 600,
      scene: [class _ProsperStep0 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }],
      scale: {
        mode: Phaser2.Scale.FIT,
        autoCenter: Phaser2.Scale.CENTER_BOTH
      },
      physics: {
        default: "arcade",
        arcade: {
          gravity: { x: 0, y: 0 },
          debug: false
        }
      }
    };
    window.game = new Phaser2.Game(config);
  }
});

// ../../../../../tmp/tmpzid5alj1/player_controller.index.ts
var player_controller_index_exports = {};
__export(player_controller_index_exports, {
  PlayerController: () => PlayerController,
  default: () => import_main.default
});
var import_main, PlayerController;
var init_player_controller_index = __esm({
  "../../../../../tmp/tmpzid5alj1/player_controller.index.ts"() {
    __reExport(player_controller_index_exports, __toESM(require_main()));
    import_main = __toESM(require_main());
    PlayerController = class {
      constructor(..._args) {
        return new Proxy(this, {
          get(_t, k) {
            if (k === "then" || typeof k === "symbol") return void 0;
            return (..._a) => void 0;
          }
        });
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/combat_system/combat_system/projectiles.ts
var init_projectiles = __esm({
  "../../../../../tmp/tmpzid5alj1/combat_system/combat_system/projectiles.ts"() {
  }
});

// ../../../../../tmp/tmpzid5alj1/combat_system/combat_system/weapons.ts
var init_weapons = __esm({
  "../../../../../tmp/tmpzid5alj1/combat_system/combat_system/weapons.ts"() {
    init_projectiles();
  }
});

// ../../../../../tmp/tmpzid5alj1/combat_system/combat_system/damage.ts
var init_damage = __esm({
  "../../../../../tmp/tmpzid5alj1/combat_system/combat_system/damage.ts"() {
  }
});

// ../../../../../tmp/tmpzid5alj1/combat_system/combat_system/index.ts
var init_combat_system = __esm({
  "../../../../../tmp/tmpzid5alj1/combat_system/combat_system/index.ts"() {
    init_weapons();
    init_projectiles();
    init_damage();
  }
});

// ../../../../../tmp/tmpzid5alj1/combat_system.index.ts
var CombatSystem;
var init_combat_system_index = __esm({
  "../../../../../tmp/tmpzid5alj1/combat_system.index.ts"() {
    init_combat_system();
    init_combat_system();
    CombatSystem = class {
      constructor(..._args) {
        return new Proxy(this, {
          get(_t, k) {
            if (k === "then" || typeof k === "symbol") return void 0;
            return (..._a) => void 0;
          }
        });
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/economy_engine/src/GameScene.ts
import * as THREE from "three";
var init_GameScene2 = __esm({
  "../../../../../tmp/tmpzid5alj1/economy_engine/src/GameScene.ts"() {
  }
});

// ../../../../../tmp/tmpzid5alj1/economy_engine/src/economyService.ts
var init_economyService = __esm({
  "../../../../../tmp/tmpzid5alj1/economy_engine/src/economyService.ts"() {
  }
});

// ../../../../../tmp/tmpzid5alj1/economy_engine/index.ts
var init_economy_engine = __esm({
  "../../../../../tmp/tmpzid5alj1/economy_engine/index.ts"() {
    init_GameScene2();
    init_economyService();
  }
});

// ../../../../../tmp/tmpzid5alj1/economy_engine.index.ts
var EconomyEngine;
var init_economy_engine_index = __esm({
  "../../../../../tmp/tmpzid5alj1/economy_engine.index.ts"() {
    init_economy_engine();
    init_economy_engine();
    EconomyEngine = class {
      constructor(..._args) {
        return new Proxy(this, {
          get(_t, k) {
            if (k === "then" || typeof k === "symbol") return void 0;
            return (..._a) => void 0;
          }
        });
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/faction_system/faction_system/models.ts
var init_models = __esm({
  "../../../../../tmp/tmpzid5alj1/faction_system/faction_system/models.ts"() {
  }
});

// ../../../../../tmp/tmpzid5alj1/faction_system/faction_system/services.ts
var FactionService;
var init_services = __esm({
  "../../../../../tmp/tmpzid5alj1/faction_system/faction_system/services.ts"() {
    FactionService = class {
      factions = /* @__PURE__ */ new Map();
      createFaction(id, name, description) {
        const faction = { id, name, description, members: [] };
        this.factions.set(id, faction);
        return faction;
      }
      getFaction(id) {
        return this.factions.get(id);
      }
      addMember(factionId, member) {
        const faction = this.factions.get(factionId);
        if (faction) {
          faction.members.push(member);
        }
      }
      listFactions() {
        return Array.from(this.factions.values());
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/faction_system/faction_system/api.ts
var service;
var init_api = __esm({
  "../../../../../tmp/tmpzid5alj1/faction_system/faction_system/api.ts"() {
    init_services();
    service = new FactionService();
  }
});

// ../../../../../tmp/tmpzid5alj1/faction_system/faction_system/index.ts
var init_faction_system = __esm({
  "../../../../../tmp/tmpzid5alj1/faction_system/faction_system/index.ts"() {
    init_models();
    init_services();
    init_api();
  }
});

// ../../../../../tmp/tmpzid5alj1/faction_system.index.ts
var FactionSystem;
var init_faction_system_index = __esm({
  "../../../../../tmp/tmpzid5alj1/faction_system.index.ts"() {
    init_faction_system();
    init_faction_system();
    FactionSystem = class {
      constructor(..._args) {
        return new Proxy(this, {
          get(_t, k) {
            if (k === "then" || typeof k === "symbol") return void 0;
            return (..._a) => void 0;
          }
        });
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/integration_pass/src/GameScene.ts
import * as THREE2 from "three";
var GameScene3;
var init_GameScene3 = __esm({
  "../../../../../tmp/tmpzid5alj1/integration_pass/src/GameScene.ts"() {
    init_player_controller_index();
    init_combat_system_index();
    init_economy_engine_index();
    init_faction_system_index();
    GameScene3 = class {
      scene;
      camera;
      playerController;
      combatSystem;
      economyEngine;
      factionSystem;
      clock;
      asteroidField;
      constructor(scene, camera) {
        this.scene = scene;
        this.camera = camera;
        this.clock = new THREE2.Clock();
        const ambientLight = new THREE2.AmbientLight(4210752);
        this.scene.add(ambientLight);
        const directionalLight = new THREE2.DirectionalLight(16777215, 1);
        directionalLight.position.set(5, 5, 5);
        this.scene.add(directionalLight);
        this.playerController = new PlayerController(this.scene, this.camera);
        this.combatSystem = new CombatSystem(this.scene);
        this.economyEngine = new EconomyEngine();
        this.factionSystem = new FactionSystem();
        this.asteroidField = new THREE2.Group();
        this.createAsteroidField();
        this.scene.add(this.asteroidField);
      }
      createAsteroidField() {
        const geometry = new THREE2.DodecahedronGeometry(0.5);
        const material = new THREE2.MeshStandardMaterial({ color: 8947848 });
        for (let i = 0; i < 50; i++) {
          const asteroid = new THREE2.Mesh(geometry, material);
          asteroid.position.set(
            (Math.random() - 0.5) * 20,
            (Math.random() - 0.5) * 20,
            (Math.random() - 0.5) * 20
          );
          asteroid.rotation.set(Math.random() * Math.PI, Math.random() * Math.PI, Math.random() * Math.PI);
          this.asteroidField.add(asteroid);
        }
      }
      update() {
        const delta = this.clock.getDelta();
        this.playerController.update(delta);
        this.combatSystem.update(delta);
        this.economyEngine.update(delta);
        this.factionSystem.update(delta);
        this.asteroidField.rotation.y += delta * 0.1;
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/integration_pass/src/main.ts
import * as THREE3 from "three";
var Main;
var init_main = __esm({
  "../../../../../tmp/tmpzid5alj1/integration_pass/src/main.ts"() {
    init_GameScene3();
    Main = class _Main {
      static instance = null;
      renderer;
      scene;
      camera;
      gameScene;
      animationId = null;
      constructor() {
        this.renderer = new THREE3.WebGLRenderer({ antialias: true });
        this.renderer.setSize(window.innerWidth, window.innerHeight);
        this.renderer.setPixelRatio(window.devicePixelRatio);
        this.scene = new THREE3.Scene();
        this.camera = new THREE3.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1e3);
        this.camera.position.z = 5;
        this.gameScene = new GameScene3(this.scene, this.camera);
        document.body.appendChild(this.renderer.domElement);
        window.addEventListener("resize", this.onResize.bind(this));
      }
      static getInstance() {
        if (!_Main.instance) {
          _Main.instance = new _Main();
        }
        return _Main.instance;
      }
      start() {
        this.animate();
      }
      animate() {
        this.animationId = requestAnimationFrame(this.animate.bind(this));
        this.gameScene.update();
        this.renderer.render(this.scene, this.camera);
      }
      onResize() {
        this.camera.aspect = window.innerWidth / window.innerHeight;
        this.camera.updateProjectionMatrix();
        this.renderer.setSize(window.innerWidth, window.innerHeight);
      }
      stop() {
        if (this.animationId !== null) {
          cancelAnimationFrame(this.animationId);
          this.animationId = null;
        }
      }
    };
  }
});

// ../../../../../tmp/tmpzid5alj1/integration_pass/src/index.ts
var require_src = __commonJS({
  "../../../../../tmp/tmpzid5alj1/integration_pass/src/index.ts"() {
    init_main();
    var main = Main.getInstance();
    main.start();
  }
});
export default require_src();
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
