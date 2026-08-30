// ../../../../../../tmp/tmpqh2vay6i/game-frontend/frontend/src/main.js
import Phaser3 from "phaser";

// ../../../../../../tmp/tmpqh2vay6i/game-frontend/frontend/src/scenes/LoginScene.js
import Phaser from "phaser";

// ../../../../../../tmp/tmpqh2vay6i/game-frontend/frontend/src/api.js
var API_BASE_URL = window.API_BASE_URL || "http://localhost:8000";
function getToken() {
  return localStorage.getItem("token");
}
async function request(endpoint, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...options.headers
  };
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers
  });
  if (!response.ok) {
    let errorMessage = `Request failed: ${response.status}`;
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorMessage;
    } catch (e) {
    }
    throw new Error(errorMessage);
  }
  const contentType = response.headers.get("content-type");
  if (contentType && contentType.includes("application/json")) {
    return response.json();
  }
  return response;
}
async function login(username, password) {
  const data = await request("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password })
  });
  if (data.access_token) {
    localStorage.setItem("token", data.access_token);
  }
  return data;
}
async function logout() {
  localStorage.removeItem("token");
}
async function getGameState() {
  return request("/game/state");
}
async function movePlayer(direction) {
  return request("/game/move", {
    method: "POST",
    body: JSON.stringify({ direction })
  });
}
async function collectCoin(coinId) {
  return request("/game/collect", {
    method: "POST",
    body: JSON.stringify({ coin_id: coinId })
  });
}

// ../../../../../../tmp/tmpqh2vay6i/game-frontend/frontend/src/scenes/LoginScene.js
var LoginScene = class extends Phaser.Scene {
  constructor() {
    super("LoginScene");
  }
  create() {
    this.add.text(400, 150, "Coin Collector Login", { fontSize: "32px", fill: "#fff" }).setOrigin(0.5);
    this.add.text(300, 250, "Username:", { fontSize: "20px", fill: "#fff" });
    this.usernameInput = this.add.text(420, 250, "", { fontSize: "20px", fill: "#fff", backgroundColor: "#444", padding: { x: 5, y: 5 } });
    this.usernameInput.setInteractive();
    this.usernameInput.on("pointerdown", () => this.setActiveInput("username"));
    this.add.text(300, 320, "Password:", { fontSize: "20px", fill: "#fff" });
    this.passwordInput = this.add.text(420, 320, "", { fontSize: "20px", fill: "#fff", backgroundColor: "#444", padding: { x: 5, y: 5 } });
    this.passwordInput.setInteractive();
    this.passwordInput.on("pointerdown", () => this.setActiveInput("password"));
    const loginButton = this.add.text(400, 420, "Login", { fontSize: "24px", fill: "#fff", backgroundColor: "#2a6" }).setOrigin(0.5).setPadding(10).setInteractive();
    loginButton.on("pointerdown", () => this.handleLogin());
    this.errorText = this.add.text(400, 500, "", { fontSize: "16px", fill: "#f00" }).setOrigin(0.5);
    this.activeInput = null;
    this.keyboard = this.input.keyboard;
    this.keyboard.on("keydown", this.handleKeyDown, this);
  }
  setActiveInput(field) {
    this.activeInput = field;
    this.usernameInput.setBackgroundColor("#555");
    this.passwordInput.setBackgroundColor("#555");
    if (field === "username") this.usernameInput.setBackgroundColor("#666");
    if (field === "password") this.passwordInput.setBackgroundColor("#666");
  }
  handleKeyDown(event) {
    if (!this.activeInput) return;
    if (event.keyCode === 8) {
      const current = this.activeInput === "username" ? this.usernameInput.text : this.passwordInput.text;
      const newText = current.slice(0, -1);
      if (this.activeInput === "username") this.usernameInput.setText(newText);
      else this.passwordInput.setText(newText);
    } else if (event.keyCode === 13) {
      this.handleLogin();
    } else if (event.key.length === 1) {
      const char = event.key;
      if (char.charCodeAt(0) >= 32 && char.charCodeAt(0) <= 126) {
        const current = this.activeInput === "username" ? this.usernameInput.text : this.passwordInput.text;
        const newText = current + char;
        if (this.activeInput === "username") this.usernameInput.setText(newText);
        else this.passwordInput.setText(newText);
      }
    }
  }
  async handleLogin() {
    const username = this.usernameInput.text.trim();
    const password = this.passwordInput.text;
    if (!username || !password) {
      this.errorText.setText("Please enter username and password");
      return;
    }
    this.errorText.setText("");
    try {
      await login(username, password);
      this.scene.start("GameScene");
    } catch (error) {
      this.errorText.setText(error.message);
    }
  }
};

// ../../../../../../tmp/tmpqh2vay6i/game-frontend/frontend/src/scenes/GameScene.js
import Phaser2 from "phaser";
var GameScene = class extends Phaser2.Scene {
  constructor() {
    super("GameScene");
  }
  async create() {
    this.scoreText = this.add.text(10, 10, "Score: 0", { fontSize: "20px", fill: "#fff" });
    this.coinsLeftText = this.add.text(10, 40, "Coins left: 0", { fontSize: "16px", fill: "#fff" });
    this.logoutButton = this.add.text(750, 10, "Logout", { fontSize: "16px", fill: "#fff", backgroundColor: "#a00", padding: { x: 5, y: 5 } }).setInteractive().on("pointerdown", () => this.handleLogout());
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser2.Input.Keyboard.KeyCodes.SPACE);
    await this.loadGameState();
  }
  async loadGameState() {
    try {
      const state = await getGameState();
      this.renderState(state);
    } catch (error) {
      this.displayError(error.message);
    }
  }
  renderState(state) {
    this.children.list.forEach((child) => {
      if (child !== this.scoreText && child !== this.coinsLeftText && child !== this.logoutButton) {
        child.destroy();
      }
    });
    this.player = this.add.rectangle(state.player.x * 32, state.player.y * 32, 30, 30, 65280);
    this.player.setStrokeStyle(2, 16777215);
    this.coins = [];
    state.coins.forEach((coin) => {
      const coinSprite = this.add.circle(coin.x * 32, coin.y * 32, 12, 16766720);
      coinSprite.setStrokeStyle(2, 16777215);
      coinSprite.setData("id", coin.id);
      this.coins.push(coinSprite);
    });
    this.scoreText.setText(`Score: ${state.score}`);
    this.coinsLeftText.setText(`Coins left: ${state.coins.length}`);
  }
  update(time, delta) {
    if (!this.player) return;
    let direction = null;
    if (Phaser2.Input.Keyboard.JustDown(this.cursors.up)) {
      direction = "up";
    } else if (Phaser2.Input.Keyboard.JustDown(this.cursors.down)) {
      direction = "down";
    } else if (Phaser2.Input.Keyboard.JustDown(this.cursors.left)) {
      direction = "left";
    } else if (Phaser2.Input.Keyboard.JustDown(this.cursors.right)) {
      direction = "right";
    }
    if (direction) {
      this.handleMove(direction);
    }
    if (Phaser2.Input.Keyboard.JustDown(this.spaceKey)) {
      this.handleCollect();
    }
  }
  async handleMove(direction) {
    try {
      const newState = await movePlayer(direction);
      this.renderState(newState);
    } catch (error) {
      this.displayError(error.message);
    }
  }
  async handleCollect() {
    const playerX = this.player.x / 32;
    const playerY = this.player.y / 32;
    const coin = this.coins.find((c) => c.x / 32 === playerX && c.y / 32 === playerY);
    if (!coin) {
      this.displayError("No coin here");
      return;
    }
    const coinId = coin.getData("id");
    try {
      const newState = await collectCoin(coinId);
      this.renderState(newState);
    } catch (error) {
      this.displayError(error.message);
    }
  }
  async handleLogout() {
    await logout();
    this.scene.start("LoginScene");
  }
  displayError(message) {
    this.errorText = this.add.text(400, 300, message, { fontSize: "16px", fill: "#f00", backgroundColor: "#000", padding: { x: 5, y: 5 } }).setOrigin(0.5);
    this.time.delayedCall(2e3, () => {
      this.errorText.destroy();
    });
  }
};

// ../../../../../../tmp/tmpqh2vay6i/game-frontend/frontend/src/main.js
var config = {
  type: Phaser3.AUTO,
  parent: "game-container",
  width: 800,
  height: 600,
  backgroundColor: "#1a1a1a",
  physics: {
      default: "arcade",
      arcade: { gravity: { y: 0 }, debug: false }
    },
    scene: [class _ProsperStep0 extends LoginScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }, class _ProsperStep1 extends GameScene { step(t,d){ if (this.update && !this._prosper_step_ran){ this._prosper_step_ran=true; this.sys.emit('step', t, d); } if (this.update) this.update.call(this, t, d); } }],
  scale: {
    mode: Phaser3.Scale.FIT,
    autoCenter: Phaser3.Scale.CENTER_BOTH
  }
};
window.game = new Phaser3.Game(config);
(() => {
  if (!window.game && window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES.length) {
    window.game = window.Phaser.GAMES[window.Phaser.GAMES.length - 1];
  }
  window.focusGame = window.game || window.focusGame;
})();
