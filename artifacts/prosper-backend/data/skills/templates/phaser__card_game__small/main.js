var __defProp = Object.defineProperty;
var __defNormalProp = (obj, key, value) => key in obj ? __defProp(obj, key, { enumerable: true, configurable: true, writable: true, value }) : obj[key] = value;
var __publicField = (obj, key, value) => __defNormalProp(obj, typeof key !== "symbol" ? key + "" : key, value);

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/main.ts
import Phaser5 from "phaser";

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
import Phaser from "phaser";

// conductor/skill_seeds/phaser__card_game__small/units/card_system/CardSystem.ts
var SUIT_META = {
  spades: { type: "attack", color: 3824268 },
  clubs: { type: "heavy_attack", color: 3046706 },
  hearts: { type: "heal", color: 12986408 },
  diamonds: { type: "block", color: 12027662 }
};
function rankNumber(rank) {
  const n = parseInt(rank, 10);
  if (Number.isFinite(n)) return n;
  return { J: 11, Q: 12, K: 13 }[rank] ?? 1;
}
var RANK_COST = {
  A: 1,
  "2": 1,
  "3": 1,
  "4": 1,
  "5": 1,
  "6": 2,
  "7": 2,
  "8": 2,
  "9": 2,
  "10": 2,
  J: 3,
  Q: 3,
  K: 3
};
var RANK_NAME = {
  A: "Ace",
  "2": "Two",
  "3": "Three",
  "4": "Four",
  "5": "Five",
  "6": "Six",
  "7": "Seven",
  "8": "Eight",
  "9": "Nine",
  "10": "Ten",
  J: "Jack",
  Q: "Queen",
  K: "King"
};
function cardValue(rank, type) {
  const r = rankNumber(rank);
  if (type === "attack" || type === "heavy_attack") return Math.round(3 + r / 2);
  if (type === "block") return Math.round(2 + r / 2);
  if (type === "heal") return Math.round(2 + r / 3);
  return 0;
}
var CARD_DEFS = (() => {
  const defs = [];
  const ranks = ["A", "5", "10", "K"];
  const suits = ["spades", "clubs", "hearts", "diamonds"];
  for (const suit of suits) {
    for (const rank of ranks) {
      const suitKey = suit === "spades" ? "spade" : suit === "clubs" ? "club" : suit === "hearts" ? "heart" : "diamond";
      const rankKey = rank === "10" ? "10" : rank.toLowerCase();
      const type = SUIT_META[suit].type;
      const def = {
        id: `${suitKey}_${rankKey}`,
        suit,
        rank,
        name: `${RANK_NAME[rank]} of ${suit}`,
        type,
        cost: RANK_COST[rank],
        value: cardValue(rank, type),
        texture: `card_${suitKey}_${rankKey}`
      };
      defs.push(def);
    }
  }
  return defs;
})();
var CardSystem = class {
  constructor(scene, seed) {
    __publicField(this, "scene");
    __publicField(this, "drawPile", []);
    __publicField(this, "discardPile", []);
    __publicField(this, "hand", []);
    __publicField(this, "deck", []);
    __publicField(this, "dropPile", []);
    __publicField(this, "drawCount", 5);
    __publicField(this, "rngSeed");
    this.scene = scene;
    this.rngSeed = seed ?? Date.now() % 1e6;
    this.buildStarterDeck();
  }
  rng() {
    this.rngSeed = this.rngSeed * 1103515245 + 12345 & 2147483647;
    return this.rngSeed / 2147483647;
  }
  shuffle() {
    for (let i = this.drawPile.length - 1; i > 0; i--) {
      const j = Math.floor(this.rng() * (i + 1));
      [this.drawPile[i], this.drawPile[j]] = [this.drawPile[j], this.drawPile[i]];
    }
  }
  buildStarterDeck() {
    this.deck = [];
    const base = [
      { suit: "spades", rank: "5", n: 6 },
      { suit: "clubs", rank: "A", n: 3 },
      { suit: "clubs", rank: "5", n: 2 },
      { suit: "clubs", rank: "K", n: 1 },
      { suit: "hearts", rank: "A", n: 3 },
      { suit: "hearts", rank: "5", n: 1 },
      { suit: "diamonds", rank: "A", n: 2 },
      { suit: "diamonds", rank: "5", n: 2 }
    ];
    for (const b of base) {
      for (let i = 0; i < b.n; i++) {
        const def = CARD_DEFS.find((d) => d.suit === b.suit && d.rank === b.rank);
        if (def) this.deck.push({ def, instanceId: `${b.suit}-${b.rank}-${i}`, rankNum: rankNumber(b.rank) });
      }
    }
    this.drawPile = [...this.deck];
    this.shuffle();
    this.discardPile.length = 0;
  }
  draw(n = this.drawCount) {
    const drawn = [];
    for (let i = 0; i < n; i++) {
      if (this.drawPile.length === 0) {
        if (this.discardPile.length === 0) return drawn;
        this.drawPile.push(...this.discardPile.splice(0));
        this.shuffle();
      }
      const c = this.drawPile.shift();
      c.rankNum = c.rankNum || rankNumber(c.def.rank);
      drawn.push(c);
    }
    return drawn;
    return drawn;
  }
  discardAllFromHand() {
    this.discardPile.push(...this.hand.splice(0));
  }
  addToDeck(def) {
    this.deck.push({ def, instanceId: `${def.id}-${this.deck.length}-${Date.now}`, rankNum: rankNumber(def.rank) });
    if (this.drawPile.length > 0 || this.discardPile.length > 0) {
      this.drawPile.push({ def, instanceId: `${def.id}-${this.deck.length}-reward`, rankNum: rankNumber(def.rank) });
      this.shuffle();
    }
  }
  getHand() {
    return this.hand;
  }
  canAfford(card, energy) {
    return energy >= card.def.cost;
  }
  getCardTexture(card) {
    return card.def.texture;
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/battle_system/BattleSystem.ts
var RANK_NAME2 = { A: "Ace", 5: "Five", 10: "Ten", K: "King" };
var BattleSystem = class {
  constructor(scene) {
    __publicField(this, "scene");
    __publicField(this, "enemyTextures");
    __publicField(this, "playerMaxHp", 50);
    __publicField(this, "playerHp", 50);
    __publicField(this, "playerBlock", 0);
    __publicField(this, "maxEnergy", 3);
    __publicField(this, "energy", 3);
    __publicField(this, "fightIndex", 0);
    __publicField(this, "totalFights", 4);
    __publicField(this, "phase", "player_select");
    __publicField(this, "enemy", null);
    __publicField(this, "turnNumber", 0);
    __publicField(this, "defeatedEnemies", 0);
    __publicField(this, "playerWon", false);
    __publicField(this, "playerLost", false);
    __publicField(this, "enemyPips", 1);
    __publicField(this, "enemyBlock", 0);
    this.scene = scene;
    this.enemyTextures = ["enemy_die"];
  }
  get isBossFight() {
    return this.fightIndex >= this.totalFights - 1;
  }
  startFight() {
    this.phase = "player_select";
    this.energy = this.maxEnergy;
    this.playerBlock = 0;
    this.enemyBlock = 0;
    this.turnNumber = 0;
    this.enemyPips = this.isBossFight ? 2 : Math.min(1 + this.fightIndex, 6);
    const pips = this.enemyPips;
    const enemyHpByFight = [12, 18, 26, 22];
    let health;
    if (this.isBossFight) {
      health = enemyHpByFight[3];
    } else {
      health = enemyHpByFight[Math.min(this.fightIndex, 2)];
    }
    this.enemy = {
      id: this.isBossFight ? "boss" : `fight${this.fightIndex}`,
      health,
      maxHealth: health,
      intent: "attack",
      intentValue: pips,
      texture: this.isBossFight ? "enemy_die_boss" : "enemy_die",
      isBoss: this.isBossFight
    };
    this.rollIntent();
  }
  rollIntent() {
    if (!this.enemy) return;
    const pips = this.enemyPips;
    const intent = this.enemy.isBoss ? ["attack", "attack", "attack", "attack", "heal"][Math.floor(Math.random() * 5)] : "attack";
    const value = intent === "attack" ? pips : intent === "buff" ? 1 : intent === "heal" ? Math.min(3, Math.floor(Math.random() * 3) + 1) : 0;
    this.enemy.intent = intent;
    this.enemy.intentValue = value;
  }
  startPlayerTurn() {
    this.phase = "player_select";
    this.energy = this.maxEnergy;
    this.playerBlock = 0;
    this.turnNumber += 1;
  }
  canPlayCard(card) {
    if (this.phase !== "player_select") return false;
    return this.energy >= card.def.cost;
  }
  playCard(card) {
    if (!this.canPlayCard(card)) return { applied: false, isAttack: false };
    this.energy -= card.def.cost;
    const e = card.def;
    let damage = 0;
    let isAttack = false;
    switch (e.type) {
      case "attack":
      case "heavy_attack": {
        isAttack = true;
        damage = this.calculateAttackDamage(e);
        this.dealEnemyDamage(damage);
        break;
      }
      case "heal": {
        const heal = e.value;
        this.playerHp = Math.min(this.playerMaxHp, this.playerHp + heal);
        break;
      }
      case "block": {
        this.playerBlock += e.value;
        break;
      }
    }
    return { applied: true, damage, isAttack };
  }
  calculateAttackDamage(card) {
    return card.value;
  }
  dealEnemyDamage(dmg) {
    if (!this.enemy) return;
    const absorbed = Math.min(this.enemyBlock, dmg);
    this.enemyBlock = Math.max(0, this.enemyBlock - absorbed);
    this.enemy.health = Math.max(0, this.enemy.health - (dmg - absorbed));
  }
  endTurn() {
    if (this.phase !== "player_select") return;
    this.phase = "enemy_turn";
  }
  enemyAct() {
    if (!this.enemy || this.phase !== "enemy_turn") {
      return { damage: 0, intent: "attack", value: 0, blocked: true };
    }
    const { intent, intentValue, isBoss } = this.enemy;
    let damage = 0;
    if (intent === "attack") {
      const rawDamage = intentValue;
      damage = Math.max(0, rawDamage - this.playerBlock);
      this.playerBlock = Math.max(0, this.playerBlock - rawDamage);
      this.playerHp -= damage;
    } else if (intent === "block") {
      this.enemyBlock = Math.min(8, this.enemyBlock + 4);
    } else if (intent === "heal") {
      this.enemy.health = Math.min(this.enemy.maxHealth, this.enemy.health + Math.min(2, intentValue));
    }
    if (this.enemy.health <= 0) {
      this.onEnemyDefeated();
      this.phase = "reward";
    } else if (this.playerHp <= 0) {
      this.playerLost = true;
      this.phase = "defeat";
    } else {
      this.rollIntent();
    }
    return { damage, intent, value: intentValue, blocked: damage === 0 };
  }
  onEnemyDefeated() {
    this.defeatedEnemies += 1;
    this.fightIndex += 1;
    if (this.fightIndex >= this.totalFights) {
      this.playerWon = true;
      this.phase = "victory";
    }
  }
  generateRewards(n = 3) {
    const available = CARD_DEFS.filter((d) => !this.isInStarterDeck(d.id));
    const choices = [];
    const pool = [...available];
    for (let i = 0; i < n && pool.length > 0; i++) {
      const idx = Math.floor(Math.random() * pool.length);
      const card = pool.splice(idx, 1)[0];
      const rankName = RANK_NAME2[card.rank] || card.rank;
      choices.push({ card, label: `${rankName} of ${card.suit}` });
    }
    return choices;
  }
  isInStarterDeck(_id) {
    return false;
  }
  getFightProgress() {
    return { fight: this.fightIndex + 1, total: this.totalFights };
  }
  getPlayerStatus() {
    return { hp: this.playerHp, maxHp: this.playerMaxHp, block: this.playerBlock, energy: this.energy, maxEnergy: this.maxEnergy };
  }
  getEnemyStatus() {
    return { enemy: this.enemy };
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/hud_ui_system/HudUiSystem.ts
var TXT = {
  family: "Arial Black, Arial, sans-serif",
  hud: 18,
  small: 13,
  title: 34,
  big: 48
};
function labelForCard(card) {
  const type = card.def.type;
  const v = card.def.value;
  if (type === "attack" || type === "heavy_attack") return `ATK ${v}`;
  if (type === "heal") return `HEAL ${v}`;
  if (type === "block") return `BLK ${v}`;
  return "";
}
function costLabel(card) {
  return `EP${card.def.cost}`;
}
var HudUiSystem = class {
  constructor(scene) {
    __publicField(this, "scene");
    __publicField(this, "hpText");
    __publicField(this, "blockText");
    __publicField(this, "energyText");
    __publicField(this, "fightText");
    __publicField(this, "turnText");
    __publicField(this, "titleText");
    __publicField(this, "subtitleText");
    __publicField(this, "endTurnBtn");
    __publicField(this, "endTurnRect");
    __publicField(this, "enemySprite");
    __publicField(this, "enemyHpText");
    __publicField(this, "enemyHpBar");
    __publicField(this, "intentIcon");
    __publicField(this, "intentLabel");
    __publicField(this, "drawPileImage");
    __publicField(this, "drawPileCount");
    __publicField(this, "discardPileImage");
    __publicField(this, "discardPileCount");
    __publicField(this, "cardSlots", []);
    __publicField(this, "handCards", []);
    __publicField(this, "handLabels", []);
    __publicField(this, "handCostTexts", []);
    __publicField(this, "handEffectStrips", []);
    __publicField(this, "rewardButtons", []);
    __publicField(this, "rewardLabels", []);
    __publicField(this, "damageNumbers", []);
    __publicField(this, "phaseBanner");
    __publicField(this, "bg");
    __publicField(this, "clickCallback", null);
    __publicField(this, "endTurnCallback", null);
    __publicField(this, "rewardCallback", null);
    this.scene = scene;
  }
  build(width, height) {
    const { width: w, height: h } = this.scene.scale;
    this.bg = this.scene.add.rectangle(0, 0, w, h, 2771498).setOrigin(0, 0).setDepth(-10);
    const barStyle = { fontFamily: TXT.family, fontSize: `${TXT.hud}px`, color: "#e8d8c4", stroke: "#1a2a1a", strokeThickness: 5 };
    this.hpText = this.scene.add.text(16, 12, "", barStyle).setDepth(30);
    this.blockText = this.scene.add.text(16, 38, "", { ...barStyle, fontSize: `${TXT.small}px`, strokeThickness: 3 }).setDepth(30);
    this.energyText = this.scene.add.text(16, 60, "", { ...barStyle, fontSize: `${TXT.hud}px`, color: "#7fd8ff", strokeThickness: 5 }).setDepth(30);
    this.fightText = this.scene.add.text(w - 16, 12, "", { ...barStyle, color: "#c9d6e8" }).setOrigin(1, 0).setDepth(30);
    this.turnText = this.scene.add.text(w - 16, 38, "", { ...barStyle, fontSize: `${TXT.small}px`, color: "#a8b8c8", strokeThickness: 3 }).setOrigin(1, 0).setDepth(30);
    this.phaseBanner = this.scene.add.text(w / 2, h * 0.2, "", {
      fontFamily: TXT.family,
      fontSize: `${TXT.big}px`,
      color: "#ffe47a",
      stroke: "#1a2a1a",
      strokeThickness: 10
    }).setOrigin(0.5).setDepth(50).setAlpha(0);
    const enemyCenterX = w / 2;
    const enemyCenterY = h * 0.42;
    const intentSize = 40;
    const intentGap = 8;
    const enemyHalfH = 32 * 3.2;
    const intentTopY = enemyCenterY - enemyHalfH - intentSize - intentGap;
    const iconCenterY = intentTopY + intentSize / 2;
    const labelY = iconCenterY + intentSize / 2 + intentGap;
    this.intentIcon = this.scene.add.image(enemyCenterX, iconCenterY, "intent_attack").setDepth(15).setScale(intentSize / 64);
    this.intentLabel = this.scene.add.text(enemyCenterX, labelY, "", {
      fontFamily: "Arial, sans-serif",
      fontSize: "13px",
      color: "#ffffff",
      stroke: "#1a2a1a",
      strokeThickness: 4
    }).setOrigin(0.5, 0).setDepth(20);
    this.enemySprite = this.scene.add.image(enemyCenterX, enemyCenterY, "enemy_die").setDepth(15).setScale(3.2);
    const hpBarY = enemyCenterY + enemyHalfH + 30;
    this.enemyHpBar = this.scene.add.image(enemyCenterX, hpBarY, "player_health").setDepth(16).setScale(3, 0.5);
    this.enemyHpText = this.scene.add.text(enemyCenterX, hpBarY + 22, "", {
      fontFamily: TXT.family,
      fontSize: `${TXT.hud}px`,
      color: "#ff8a8a",
      stroke: "#1a2a1a",
      strokeThickness: 5
    }).setOrigin(0.5).setDepth(30);
    const btnW = 160;
    const btnH = 50;
    const btnX = 840;
    const btnY = h - 30;
    this.endTurnRect = this.scene.add.rectangle(btnX, btnY, btnW, btnH, 8190976).setDepth(40).setStrokeStyle(3, 16777215);
    this.endTurnBtn = this.scene.add.text(btnX, btnY, "END TURN (E)", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#0b0820",
      stroke: "#ffffff",
      strokeThickness: 2,
      wordWrap: { width: btnW - 16, useAdvancedWrap: false }
    }).setOrigin(0.5).setDepth(41);
    this.endTurnRect.setInteractive({ pixelPerfect: false, useBounds: true }).on("pointerdown", () => this.endTurnCallback && this.endTurnCallback());
    this.endTurnBtn.setInteractive({ pixelPerfect: false, useBounds: true }).on("pointerdown", () => this.endTurnCallback && this.endTurnCallback());
    const pileY = h - 30;
    const pileScale = 0.5;
    this.drawPileImage = this.scene.add.image(40, pileY, "card_back").setDepth(20).setScale(pileScale);
    this.drawPileCount = this.scene.add.text(40, pileY, "0", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#1a2a1a",
      strokeThickness: 3
    }).setOrigin(0.5).setDepth(21);
    const discardX = 940;
    this.discardPileImage = this.scene.add.image(discardX, pileY, "card_back").setDepth(20).setScale(pileScale).setFlipX(true);
    this.discardPileCount = this.scene.add.text(discardX, pileY, "0", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#1a2a1a",
      strokeThickness: 3
    }).setOrigin(0.5).setDepth(21);
    this.makeCardSlots();
    this.hideRewards();
  }
  makeCardSlots() {
    const { width: w } = this.scene.scale;
    const y = 470;
    const cardW = 64;
    const cardH = 64;
    const slotScale = 1.9;
    const gap = 14;
    const totalWidth = 5 * cardW * slotScale + 4 * gap;
    let startX = w / 2 - totalWidth / 2;
    for (let i = 0; i < 5; i++) {
      const slot = this.scene.add.rectangle(startX + i * (cardW * slotScale + gap), y, cardW * slotScale, cardH * slotScale, 3816010, 0.35).setStrokeStyle(3, 8378623).setDepth(5);
      this.cardSlots.push(slot);
    }
  }
  onCardClick(cb) {
    this.clickCallback = cb;
  }
  onEndTurn(cb) {
    this.endTurnCallback = cb;
  }
  onReward(cb) {
    this.rewardCallback = cb;
  }
  updateStats(hp, maxHp, block, energy, maxEnergy, fight, totalFights, turn) {
    this.hpText.setText(`HP ${hp}/${maxHp}`);
    this.hpText.setTint(hp > maxHp * 0.3 ? 16777215 : 16747146);
    this.blockText.setText(`BLOCK +${block}`);
    this.energyText.setText(`EP ${energy}/${maxEnergy}`);
    this.fightText.setText(`FIGHT ${fight}/${totalFights}`);
    this.turnText.setText(`TURN ${turn}`);
  }
  showHand(cards) {
    this.clearHand();
    this.drawPileImage.setVisible(true);
    this.drawPileCount.setVisible(true);
    this.discardPileImage.setVisible(true);
    this.discardPileCount.setVisible(true);
    const slotScale = 1.9;
    cards.forEach((card, i) => {
      const slot = this.cardSlots[i];
      if (!slot) return;
      const cardW = 64;
      const scaledCardW = cardW * slotScale;
      const halfW = scaledCardW / 2;
      const img = this.scene.add.image(slot.x, slot.y, card.def.texture).setDepth(10).setScale(slotScale);
      img.setInteractive({ pixelPerfect: false, useBounds: true });
      img.on("pointerdown", () => {
        this.animateCardPlay(img, slot.x, slot.y);
        this.clickCallback && this.clickCallback(i);
      });
      this.handCards.push(img);
      const effect = labelForCard(card);
      const stripHeight = 18;
      const stripY = slot.y + halfW - stripHeight / 2 - 2;
      const strip = this.scene.add.rectangle(slot.x, stripY, scaledCardW, stripHeight, 0, 0.7).setDepth(11);
      const effectText = this.scene.add.text(slot.x, stripY, effect, {
        fontFamily: "Arial, sans-serif",
        fontSize: "11px",
        color: "#ffffff",
        stroke: "#1a2a1a",
        strokeThickness: 2
      }).setOrigin(0.5).setDepth(12);
      this.handEffectStrips.push(strip);
      this.handLabels.push(effectText);
      const cost = costLabel(card);
      const costX = slot.x - halfW + 14;
      const costY = slot.y - halfW + 14;
      const costText = this.scene.add.text(costX, costY, cost, {
        fontFamily: "Arial, sans-serif",
        fontSize: "10px",
        color: "#ffe47a",
        stroke: "#1a2a1a",
        strokeThickness: 2
      }).setOrigin(0.5).setDepth(12);
      this.handCostTexts.push(costText);
    });
  }
  animateCardPlay(img, fromX, fromY) {
    this.scene.tweens.add({
      targets: img,
      x: this.scene.scale.width / 2,
      y: this.scene.scale.height * 0.38,
      scale: 2.4,
      duration: 220,
      ease: "Quad.out"
    });
  }
  clearHand() {
    this.handCards.forEach((c) => {
      try {
        c.destroy();
      } catch {
      }
    });
    this.handCards = [];
    this.handLabels.forEach((c) => {
      try {
        c.destroy();
      } catch {
      }
    });
    this.handLabels = [];
    this.handCostTexts.forEach((c) => {
      try {
        c.destroy();
      } catch {
      }
    });
    this.handCostTexts = [];
    this.handEffectStrips.forEach((c) => {
      try {
        c.destroy();
      } catch {
      }
    });
    this.handEffectStrips = [];
  }
  showEnemy(enemy) {
    this.enemySprite.setTexture(enemy.texture);
    this.enemySprite.setDepth(15);
    this.enemySprite.clearTint();
    this.enemySprite.setScale(enemy.isBoss ? 3.2 : 2.4);
  }
  hideEnemy() {
    this.enemySprite.setVisible(false);
  }
  showEnemyHp(enemy) {
    const pct = Math.max(0, enemy.health / enemy.maxHealth);
    let color = "#ff8a8a";
    if (enemy.health > enemy.maxHealth * 0.5) color = "#c9d6e8";
    else if (enemy.health > enemy.maxHealth * 0.25) color = "#ffe47a";
    this.enemyHpBar.setScale(3 * pct, 0.5);
    this.enemyHpText.setText(`${Math.ceil(enemy.health)} / ${enemy.maxHealth}`);
    this.enemyHpText.setColor(color);
  }
  showIntent(intent, value) {
    const iconMap = {
      attack: "intent_attack",
      block: "intent_block",
      buff: "intent_buff",
      heal: "intent_block"
    };
    this.intentIcon.setTexture(iconMap[intent]);
    this.intentIcon.setTintFill(intent === "attack" ? 12986408 : intent === "block" ? 3046706 : intent === "heal" ? 5025616 : 4878240);
    let label = "";
    if (intent === "attack") label = `ATK ${value}`;
    else if (intent === "block") label = `BLOCK ${value}`;
    else if (intent === "heal") label = `HEAL ${value}`;
    else if (intent === "buff") label = `BUFF +${value}`;
    this.intentLabel.setText(label);
  }
  showDamage(x, y, amount, isCritical = false) {
    const color = isCritical ? "#ff5555" : "#ffe47a";
    const text = this.scene.add.text(x, y, `-${amount}`, {
      fontFamily: TXT.family,
      fontSize: "22px",
      color,
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(35);
    this.damageNumbers.push(text);
    this.scene.tweens.add({
      targets: text,
      y: y - 48,
      alpha: 0,
      duration: 700,
      ease: "Quad.out",
      onComplete: () => {
        try {
          text.destroy();
        } catch {
        }
      }
    });
  }
  showPlayerDamage(x, y, amount) {
    const text = this.scene.add.text(x, y, `-${amount}`, {
      fontFamily: TXT.family,
      fontSize: "20px",
      color: "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5).setDepth(35);
    this.damageNumbers.push(text);
    this.scene.cameras.main.shake(120, 5e-3);
    this.scene.tweens.add({
      targets: text,
      y: y - 36,
      alpha: 0,
      duration: 600,
      ease: "Quad.out",
      onComplete: () => {
        try {
          text.destroy();
        } catch {
        }
      }
    });
  }
  showPhaseBanner(text, color = "#ffe47a") {
    this.phaseBanner.setText(text).setColor(color).setAlpha(0).setDepth(50);
    this.scene.tweens.add({
      targets: this.phaseBanner,
      alpha: [0, 1, 1, 0],
      y: this.scene.scale.height * 0.2,
      yoyo: true,
      hold: 700,
      duration: 300,
      ease: "Quad.out"
    });
  }
  hidePhaseBanner() {
    this.phaseBanner.setAlpha(0);
  }
  setEndTurnActive(active) {
    this.endTurnRect.setFillStyle(active ? 8190976 : 5592405);
    this.endTurnBtn.setColor(active ? "#0b0820" : "#888888");
  }
  showRewards(cards) {
    this.hideHand();
    this.hideEndTurn();
    const { width: w, height: h } = this.scene.scale;
    cards.forEach((choice, i) => {
      const x = w * 0.2 + i * w * 0.3;
      const btn = this.scene.add.image(x, h * 0.65, choice.card.texture).setScale(1.9).setDepth(30);
      btn.setInteractive({ pixelPerfect: false, useBounds: true });
      btn.on("pointerdown", () => this.rewardCallback && this.rewardCallback(i));
      this.rewardButtons.push(btn);
      const label = this.scene.add.text(x, h * 0.78, choice.label, {
        fontFamily: "Arial, sans-serif",
        fontSize: "15px",
        color: "#ffffff",
        stroke: "#0b0820",
        strokeThickness: 4
      }).setOrigin(0.5).setDepth(30);
      this.rewardLabels.push(label);
    });
  }
  hideRewards() {
    this.rewardButtons.forEach((b) => {
      try {
        b.destroy();
      } catch {
      }
    });
    this.rewardLabels.forEach((l) => {
      try {
        l.destroy();
      } catch {
      }
    });
    this.rewardButtons = [];
    this.rewardLabels = [];
  }
  hideHand() {
    this.clearHand();
    this.drawPileImage.setVisible(false);
    this.drawPileCount.setVisible(false);
    this.discardPileImage.setVisible(false);
    this.discardPileCount.setVisible(false);
  }
  hideEndTurn() {
    this.endTurnRect.setVisible(false);
    this.endTurnBtn.setVisible(false);
  }
  showEndTurn() {
    this.endTurnRect.setVisible(true);
    this.endTurnBtn.setVisible(true);
  }
  hideEnemyDisplay() {
    this.enemySprite.setVisible(false);
    this.enemyHpBar.setVisible(false);
    this.enemyHpText.setText("");
    this.intentIcon.setVisible(false);
    this.intentLabel.setVisible(false);
  }
  showEnemyDisplay() {
    this.enemySprite.setVisible(true);
    this.enemyHpBar.setVisible(true);
    this.enemyHpText.setVisible(true);
    this.intentIcon.setVisible(true);
    this.intentLabel.setVisible(true);
  }
  updatePiles(drawCount, discardCount) {
    this.drawPileCount.setText(String(drawCount));
    this.discardPileCount.setText(String(discardCount));
  }
  fadeOut(duration, cb) {
    this.scene.cameras.main.fadeOut(duration, 0, 0, 0);
    this.scene.cameras.main.once("camerafadeoutcomplete", cb);
  }
  destroy() {
    for (const c of [...this.handCards, ...this.rewardButtons, ...this.damageNumbers, ...this.handLabels, ...this.handCostTexts, ...this.handEffectStrips]) {
      try {
        c.destroy();
      } catch {
      }
    }
    try {
      this.bg.destroy();
    } catch {
    }
    try {
      this.enemySprite.destroy();
    } catch {
    }
    try {
      this.enemyHpBar.destroy();
    } catch {
    }
    try {
      this.enemyHpText.destroy();
    } catch {
    }
    try {
      this.intentIcon.destroy();
    } catch {
    }
    try {
      this.intentLabel.destroy();
    } catch {
    }
    try {
      this.endTurnRect.destroy();
    } catch {
    }
    try {
      this.endTurnBtn.destroy();
    } catch {
    }
    try {
      this.drawPileImage.destroy();
    } catch {
    }
    try {
      this.drawPileCount.destroy();
    } catch {
    }
    try {
      this.discardPileImage.destroy();
    } catch {
    }
    try {
      this.discardPileCount.destroy();
    } catch {
    }
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/systems.ts
function createSystems(scene) {
  const sys = {};
  try {
    sys.battleSystem = new BattleSystem(scene);
  } catch (e) {
    console.error("[systems] BattleSystem failed", e);
  }
  try {
    sys.cardSystem = new CardSystem(scene);
  } catch (e) {
    console.error("[systems] CardSystem failed", e);
  }
  try {
    sys.hudUiSystem = new HudUiSystem(scene);
  } catch (e) {
    console.error("[systems] HudUiSystem failed", e);
  }
  return sys;
}
var SIBLING_SCENES = {};

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/glue.ts
var ENEMY_TURN_DELAY = 1200;
var runs = /* @__PURE__ */ new WeakMap();
function sfx(scene, key, volume = 0.25) {
  if (scene.cache.audio.exists(key)) scene.sound.play(key, { volume });
}
function readBest() {
  try {
    return Number(localStorage.getItem("blade_deck_best")) || 0;
  } catch {
    return 0;
  }
}
function saveBest(score) {
  try {
    if (score > readBest()) localStorage.setItem("blade_deck_best", String(score));
  } catch {
  }
}
async function setup(ctx) {
  const { scene, width, height } = ctx;
  scene.physics.world.setBounds(0, 0, width, height);
  scene.cameras.main.setBackgroundColor("#0a1a0a");
  const card = ctx.sys.cardSystem ?? new CardSystem(scene);
  const battle = ctx.sys.battleSystem ?? new BattleSystem(scene);
  const hud = ctx.sys.hudUiSystem ?? new HudUiSystem(scene);
  ctx.state.score = 0;
  ctx.state.fight = 0;
  hud.build(width, height);
  hud.onCardClick((index) => tryPlayCard(ctx, index));
  hud.onEndTurn(() => tryEndTurn(ctx));
  hud.onReward((index) => selectReward(ctx, index));
  const keys = scene.input.keyboard;
  const keyE = keys?.addKey("E");
  const keyEnter = keys?.addKey("ENTER");
  keys?.on("keydown-ONE", () => tryPlayCard(ctx, 0));
  keys?.on("keydown-TWO", () => tryPlayCard(ctx, 1));
  keys?.on("keydown-THREE", () => tryPlayCard(ctx, 2));
  keys?.on("keydown-FOUR", () => tryPlayCard(ctx, 3));
  keys?.on("keydown-FIVE", () => tryPlayCard(ctx, 4));
  keyE?.on("down", () => tryEndTurn(ctx));
  keyEnter?.on("down", () => tryEndTurn(ctx));
  keys?.on("keydown-SPACE", () => tryEndTurn(ctx));
  const run = {
    card,
    battle,
    hud,
    hand: [],
    lastHandTextures: [],
    enemyTurnRemaining: 0,
    rewardChoices: [],
    awaitingReward: false,
    hasPlayedThisTurn: false,
    enemyDefeated: false
  };
  runs.set(ctx, run);
  startFight(ctx);
}
function startFight(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  const { battle, card, hud } = run;
  battle.startFight();
  card.discardPile.push(...run.hand.splice(0));
  card.discardPile.push(...card.drawPile.splice(0));
  card.shuffle();
  run.hand = card.draw(5);
  run.lastHandTextures = run.hand.map((c) => c.def.texture);
  run.hasPlayedThisTurn = false;
  run.enemyTurnRemaining = 0;
  run.awaitingReward = false;
  run.enemyDefeated = false;
  hud.showEndTurn();
  hud.setEndTurnActive(true);
  hud.showHand(run.hand);
  hud.updatePiles(card.drawPile.length, card.discardPile.length);
  hud.showEnemyDisplay();
  if (battle.enemy) {
    hud.showEnemy(battle.enemy);
    hud.showEnemyHp(battle.enemy);
    hud.showIntent(battle.enemy.intent, battle.enemy.intentValue);
  }
  hud.showPhaseBanner("YOUR TURN");
  refreshHud(ctx);
  sfx(ctx.scene, "sfx_select", 0.3);
}
function refreshHud(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  const st = run.battle.getPlayerStatus();
  const fp = run.battle.getFightProgress();
  run.hud.updateStats(
    st.hp,
    st.maxHp,
    st.block,
    st.energy,
    st.maxEnergy,
    fp.fight,
    fp.total,
    run.battle.turnNumber
  );
}
function tryPlayCard(ctx, index) {
  const run = runs.get(ctx);
  if (!run || run.awaitingReward || run.enemyTurnRemaining > 0) return;
  if (run.battle.phase !== "player_select") return;
  const card = run.hand[index];
  if (!card) return;
  if (!run.battle.canPlayCard(card)) {
    sfx(ctx.scene, "sfx_lose", 0.2);
    return;
  }
  const result = run.battle.playCard(card);
  if (!result.applied) return;
  run.hasPlayedThisTurn = true;
  sfx(ctx.scene, "sfx_card_play", 0.3);
  run.hand.splice(index, 1);
  run.hud.showHand(run.hand);
  run.hud.updatePiles(run.card.drawPile.length, run.card.discardPile.length);
  refreshHud(ctx);
  if (result.isAttack && result.damage) {
    sfx(ctx.scene, "sfx_attack", 0.25);
    const { width, height } = ctx;
    run.hud.showDamage(width / 2, height * 0.42, result.damage, false);
  }
  if (result.isAttack) {
    run.hud.showEnemyHp(run.battle.enemy);
    if (run.battle.enemy.health <= 0) {
      defeatEnemy(ctx);
    }
  } else if (card.def.type === "heal") {
    sfx(ctx.scene, "sfx_heal", 0.2);
  } else if (card.def.type === "block") {
    sfx(ctx.scene, "sfx_block", 0.2);
  }
}
function defeatEnemy(ctx) {
  const run = runs.get(ctx);
  if (!run || !run.battle.enemy) return;
  const enemy = run.battle.enemy;
  const { width, height } = ctx;
  run.hud.showPhaseBanner(enemy.isBoss ? "BOSS DEFEATED!" : "ENEMY DEFEATED!");
  sfx(ctx.scene, "sfx_win", 0.4);
  if (!run.enemyDefeated) {
    run.battle.fightIndex += 1;
    run.battle.defeatedEnemies += 1;
    run.enemyDefeated = true;
  }
  if (run.battle.fightIndex >= run.battle.totalFights || run.battle.playerWon) {
    ctx.state.score = run.battle.fightIndex;
    saveBest(ctx.state.score);
    ctx.gameOver({ score: ctx.state.score, won: true, message: "Sector Clear!" });
    return;
  }
  ctx.state.score = run.battle.fightIndex;
  run.awaitingReward = true;
  run.rewardChoices = run.battle.generateRewards(3);
  run.hud.hideHand();
  run.hud.hideEndTurn();
  run.hud.showPhaseBanner("REWARD: Choose a card", "#7fd8ff");
  run.hud.showRewards(run.rewardChoices.map((r) => ({ card: { texture: r.card.texture, suit: r.card.suit }, label: r.label })));
}
function selectReward(ctx, index) {
  const run = runs.get(ctx);
  if (!run || !run.awaitingReward) return;
  const choice = run.rewardChoices[index];
  if (!choice) return;
  sfx(ctx.scene, "sfx_select", 0.3);
  run.card.addToDeck(choice.card);
  run.hud.hideRewards();
  run.hud.hidePhaseBanner();
  ctx.state.score = run.battle.fightIndex;
  startFight(ctx);
}
function tryEndTurn(ctx) {
  const run = runs.get(ctx);
  if (!run || run.awaitingReward || run.enemyTurnRemaining > 0) return;
  if (run.battle.phase !== "player_select") return;
  run.battle.endTurn();
  run.enemyTurnRemaining = ENEMY_TURN_DELAY;
  run.hud.setEndTurnActive(false);
  run.hud.showPhaseBanner("ENEMY TURN", "#ff8a8a");
  sfx(ctx.scene, "sfx_end_turn", 0.3);
  run.hud.hideHand();
}
function tick(ctx, time, delta) {
  const run = runs.get(ctx);
  if (!run) return;
  const { battle, hud } = run;
  if (run.enemyTurnRemaining > 0) {
    run.enemyTurnRemaining -= delta;
    if (run.enemyTurnRemaining <= 0) {
      run.enemyTurnRemaining = 0;
      enemyTakeTurn(ctx);
    }
  }
}
function enemyTakeTurn(ctx) {
  const run = runs.get(ctx);
  if (!run || !run.battle.enemy) return;
  const result = run.battle.enemyAct();
  const { width, height } = ctx;
  if (result.intent === "attack" && result.damage > 0) {
    sfx(ctx.scene, "sfx_enemy_hit", 0.25);
    run.hud.showPlayerDamage(width / 2 - 40, height * 0.5, result.damage);
    run.hud.showPhaseBanner(`ENEMY ATTACKS FOR ${result.damage}!`, "#ff8a8a");
  } else if (result.intent === "attack" && result.blocked) {
    sfx(ctx.scene, "sfx_block", 0.15);
    run.hud.showPhaseBanner("BLOCKED!", "#7fd8ff");
  } else if (result.intent === "block") {
    sfx(ctx.scene, "sfx_block", 0.2);
    run.hud.showPhaseBanner("ENEMY GAINS BLOCK", "#7fd8ff");
  } else if (result.intent === "buff") {
    sfx(ctx.scene, "sfx_enemy_hit", 0.2);
    run.hud.showPhaseBanner("ENEMY GROWS STRONGER", "#ff8a8a");
  }
  refreshHud(ctx);
  if (run.battle.phase === "defeat") {
    run.hud.showPhaseBanner("DEFEAT!");
    saveBest(ctx.state.score);
    sfx(ctx.scene, "sfx_lose", 0.5);
    ctx.scene.time.delayedCall(1200, () => {
      ctx.gameOver({ score: ctx.state.score, won: false, message: "Defeated!" });
    });
  } else if (run.battle.phase === "reward" || run.battle.phase === "victory") {
    if (run.battle.playerWon) {
      ctx.state.score = run.battle.fightIndex;
      ctx.gameOver({ score: ctx.state.score, won: true, message: "Sector Clear!" });
    } else {
      run.enemyDefeated = true;
      defeatEnemy(ctx);
    }
  } else {
    battleTurnStart(ctx);
  }
}
function battleTurnStart(ctx) {
  const run = runs.get(ctx);
  if (!run) return;
  const { battle, card, hud } = run;
  battle.startPlayerTurn();
  card.discardPile.push(...run.hand.splice(0));
  run.hand = card.draw(5);
  run.lastHandTextures = run.hand.map((c) => c.def.texture);
  run.hasPlayedThisTurn = false;
  run.awaitingReward = false;
  run.enemyDefeated = false;
  hud.showEndTurn();
  hud.setEndTurnActive(true);
  hud.showHand(run.hand);
  hud.updatePiles(card.drawPile.length, card.discardPile.length);
  if (battle.enemy) {
    hud.showEnemy(battle.enemy);
    hud.showEnemyHp(battle.enemy);
    hud.showIntent(battle.enemy.intent, battle.enemy.intentValue);
  }
  hud.showPhaseBanner("YOUR TURN");
  refreshHud(ctx);
  sfx(ctx.scene, "sfx_draw", 0.2);
}
function applyKnobs(c) {
  const n = (v, lo, hi, d) => typeof v === "number" && isFinite(v) ? Math.min(hi, Math.max(lo, v)) : d;
  ENEMY_TURN_DELAY = Math.round(n(c.enemyTurnDelay, 200, 3e3, ENEMY_TURN_DELAY));
}

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/scenes/PreloaderScene.ts
var PreloaderScene = class extends Phaser.Scene {
  constructor() {
    super("preloader");
  }
  preload() {
    this.load.json("config", "asset_manifest/config.json");
    const { width, height } = this.scale;
    const bar = this.add.rectangle(width / 2 - 150, height / 2, 4, 16, 8190976).setOrigin(0, 0.5);
    this.add.rectangle(width / 2, height / 2, 304, 20).setStrokeStyle(2, 16777215);
    this.load.on("progress", (p) => {
      bar.width = 4 + 296 * p;
    });
    this.load.on("loaderror", (f) => console.warn("[preloader] missing asset", f && f.key));
    this.load.image("card_back", "asset_manifest/assets/downloaded/card_back/card_back.png");
    this.load.image("card_spade_a", "asset_manifest/assets/downloaded/card_spade_a/card_spades_A.png");
    this.load.image("card_spade_5", "asset_manifest/assets/downloaded/card_spade_5/card_spades_05.png");
    this.load.image("card_spade_10", "asset_manifest/assets/downloaded/card_spade_10/card_spades_10.png");
    this.load.image("card_spade_k", "asset_manifest/assets/downloaded/card_spade_k/card_spades_K.png");
    this.load.image("card_club_a", "asset_manifest/assets/downloaded/card_club_a/card_clubs_A.png");
    this.load.image("card_club_5", "asset_manifest/assets/downloaded/card_club_5/card_clubs_05.png");
    this.load.image("card_club_10", "asset_manifest/assets/downloaded/card_club_10/card_clubs_10.png");
    this.load.image("card_club_k", "asset_manifest/assets/downloaded/card_club_k/card_clubs_K.png");
    this.load.image("card_heart_a", "asset_manifest/assets/downloaded/card_heart_a/card_hearts_A.png");
    this.load.image("card_heart_5", "asset_manifest/assets/downloaded/card_heart_5/card_hearts_05.png");
    this.load.image("card_heart_10", "asset_manifest/assets/downloaded/card_heart_10/card_hearts_10.png");
    this.load.image("card_heart_k", "asset_manifest/assets/downloaded/card_heart_k/card_hearts_K.png");
    this.load.image("card_diamond_a", "asset_manifest/assets/downloaded/card_diamond_a/card_diamonds_A.png");
    this.load.image("card_diamond_5", "asset_manifest/assets/downloaded/card_diamond_5/card_diamonds_05.png");
    this.load.image("card_diamond_10", "asset_manifest/assets/downloaded/card_diamond_10/card_diamonds_10.png");
    this.load.image("card_diamond_k", "asset_manifest/assets/downloaded/card_diamond_k/card_diamonds_K.png");
    this.load.image("card_joker", "asset_manifest/assets/downloaded/card_joker/card_joker_black.png");
    this.load.image("card_empty", "asset_manifest/assets/downloaded/card_empty/card_empty.png");
    this.load.image("card_slot", "asset_manifest/assets/downloaded/card_slot/cardBack_blue1.png");
    this.load.image("enemy_die", "asset_manifest/assets/downloaded/enemy_die/dieRed1.png");
    this.load.image("enemy_die_boss", "asset_manifest/assets/downloaded/enemy_die_boss/dieRed_border6.png");
    this.load.image("intent_attack", "asset_manifest/assets/downloaded/intent_attack/dieWhite1.png");
    this.load.image("intent_block", "asset_manifest/assets/downloaded/intent_block/dieWhite_border1.png");
    this.load.image("intent_buff", "asset_manifest/assets/downloaded/intent_buff/dieWhite_border3.png");
    this.load.image("player_health", "asset_manifest/assets/downloaded/player_health/chipRedWhite.png");
    this.load.image("player_energy", "asset_manifest/assets/downloaded/player_energy/chipBlue.png");
    this.load.image("reward_card_1", "asset_manifest/assets/downloaded/reward_card_1/cardBack_green1.png");
    this.load.image("reward_card_2", "asset_manifest/assets/downloaded/reward_card_2/cardBack_red2.png");
    this.load.image("reward_card_3", "asset_manifest/assets/downloaded/reward_card_3/cardBack_blue2.png");
    this.load.image("background", "asset_manifest/assets/downloaded/background/cardBack_red1.png");
    this.load.image("card_empty", "asset_manifest/assets/downloaded/card_empty/card_empty.png");
    this.load.audio("sfx_attack", "asset_manifest/assets/downloaded/sfx_attack/dieThrow1.ogg");
    this.load.audio("sfx_block", "asset_manifest/assets/downloaded/sfx_block/chipsCollide1.ogg");
    this.load.audio("sfx_card_play", "asset_manifest/assets/downloaded/sfx_card_play/cardSlide1.ogg");
    this.load.audio("sfx_draw", "asset_manifest/assets/downloaded/sfx_draw/cardSlide2.ogg");
    this.load.audio("sfx_end_turn", "asset_manifest/assets/downloaded/sfx_end_turn/sfx_end_turn.ogg");
    this.load.audio("sfx_enemy_hit", "asset_manifest/assets/downloaded/sfx_enemy_hit/chipsCollide2.ogg");
    this.load.audio("sfx_heal", "asset_manifest/assets/downloaded/sfx_heal/cardPlace1.ogg");
    this.load.audio("sfx_lose", "asset_manifest/assets/downloaded/sfx_lose/error_008.ogg");
    this.load.audio("sfx_select", "asset_manifest/assets/downloaded/sfx_select/dieShuffle1.ogg");
    this.load.audio("sfx_win", "asset_manifest/assets/downloaded/sfx_win/confirmation_004.ogg");
  }
  create() {
    applyKnobs(this.cache.json.get("config") || {});
    this.scene.start("main_menu");
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/scenes/MainMenuScene.ts
import Phaser2 from "phaser";
var MainMenuScene = class extends Phaser2.Scene {
  constructor() {
    super("main_menu");
  }
  preload() {
  }
  create() {
    const { width, height } = this.scale;
    this.cameras.main.setBackgroundColor("#0a1a0a");
    this.add.rectangle(0, 0, width, height, 2771498).setOrigin(0);
    this.add.text(width / 2, height * 0.24, (this.cache.json.get("config") || {}).title || "BLADE & DECK", {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "60px",
      color: "#7fd8ff",
      stroke: "#0b0820",
      strokeThickness: 10
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.36, "A card battler where suits are your weapons", {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.42, "Spades = Attack  |  Clubs = Heavy  |  Hearts = Heal  |  Diamonds = Block", {
      fontFamily: "Arial, sans-serif",
      fontSize: "15px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.48, "PRESS SPACE OR CLICK TO START", {
      fontFamily: "Arial, sans-serif",
      fontSize: "24px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.add.text(width / 2, height * 0.56, "Click a card or press 1-5 to play. End Turn with mouse or E key.", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("blade_deck_best")) || 0;
    } catch {
    }
    this.add.text(width / 2, height - 36, "BEST " + best, {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5, 1);
    this.add.text(width / 2, height - 12, "Slay the boss die to win!", {
      fontFamily: "Arial, sans-serif",
      fontSize: "14px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5, 1);
    let started = false;
    const go = () => {
      if (started) return;
      started = true;
      if (this.cache.audio.exists("sfx_select")) this.sound.play("sfx_select", { volume: 0.5 });
      this.cameras.main.fadeOut(250);
      this.cameras.main.once("camerafadeoutcomplete", () => this.scene.start("game"));
    };
    this.input.keyboard?.once("keydown-SPACE", go);
    this.input.keyboard?.once("keydown-ENTER", go);
    this.input.once("pointerdown", go);
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/scenes/GameScene.ts
import Phaser3 from "phaser";
var OVERLAYS = [];
var GameScene = class extends Phaser3.Scene {
  constructor() {
    super("game");
    __publicField(this, "ctx");
    __publicField(this, "ready", false);
    __publicField(this, "ended", false);
  }
  preload() {
  }
  create() {
    this.ready = false;
    this.ended = false;
    const sys = createSystems(this);
    this.ctx = {
      scene: this,
      sys,
      state: { score: 0 },
      width: this.scale.width,
      height: this.scale.height,
      siblingScenes: SIBLING_SCENES,
      gameOver: (data = {}) => this.finish("game_over", data),
      toMenu: () => this.finish("main_menu", {})
    };
    for (const k of OVERLAYS) {
      try {
        this.scene.launch(k);
      } catch (e) {
        console.warn("[game] overlay", k, e);
      }
    }
    this.events.once("shutdown", () => this.teardown());
    const overlaysReady = Promise.all(OVERLAYS.map((k) => new Promise((res) => {
      const s = this.scene.get(k);
      if (!s || s.sys.settings.status >= Phaser3.Scenes.RUNNING) return res();
      s.events.once("create", () => res());
      setTimeout(res, 1e3);
    })));
    overlaysReady.then(() => setup(this.ctx)).then(() => {
      this.ready = true;
    }).catch((e) => {
      console.error("[game] glue.setup failed", e);
      this.ready = true;
    });
  }
  update(time, delta) {
    if (!this.ready || this.ended) return;
    for (const s of Object.values(this.ctx.sys)) {
      if (s && typeof s.update === "function") {
        try {
          s.update(time, delta);
        } catch (e) {
          console.error("[game] system update failed", e);
        }
      }
    }
    tick(this.ctx, time, delta);
  }
  finish(target, data) {
    if (this.ended) return;
    this.ended = true;
    this.time.delayedCall(0, () => this.scene.start(target, { score: this.ctx.state.score, ...data }));
  }
  teardown() {
    for (const k of OVERLAYS) {
      try {
        this.scene.stop(k);
      } catch (e) {
      }
    }
    for (const s of Object.values(this.ctx?.sys || {})) {
      try {
        s && typeof s.destroy === "function" && s.destroy();
      } catch (e) {
      }
    }
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/scenes/GameOverScene.ts
import Phaser4 from "phaser";
var GameOverScene = class extends Phaser4.Scene {
  constructor() {
    super("game_over");
  }
  preload() {
  }
  create(data = {}) {
    const { width, height } = this.scale;
    const won = Boolean(data.won);
    this.cameras.main.setBackgroundColor("#0a1a0a");
    this.add.rectangle(0, 0, width, height, 2771498, 0.7).setOrigin(0);
    const head = data.message || (won ? "Victory!" : "Game Over");
    this.add.text(width / 2, height * 0.28, head, {
      fontFamily: "Arial Black, Arial, sans-serif",
      fontSize: "52px",
      color: won ? "#7dffb0" : "#ff8a8a",
      stroke: "#0b0820",
      strokeThickness: 9
    }).setOrigin(0.5);
    this.add.text(width / 2, height * 0.44, "Fights Won " + (data.score ?? 0), {
      fontFamily: "Arial, sans-serif",
      fontSize: "30px",
      color: "#ffe47a",
      stroke: "#0b0820",
      strokeThickness: 5
    }).setOrigin(0.5);
    let best = 0;
    try {
      best = Number(localStorage.getItem("blade_deck_best")) || 0;
    } catch {
    }
    const newBest = Math.max(best, data.score ?? 0);
    if (newBest > best) {
      try {
        localStorage.setItem("blade_deck_best", String(newBest));
      } catch {
      }
    }
    this.add.text(width / 2, height * 0.52, "BEST " + newBest, {
      fontFamily: "Arial, sans-serif",
      fontSize: "18px",
      color: "#c9d6e8",
      stroke: "#0b0820",
      strokeThickness: 3
    }).setOrigin(0.5);
    const prompt = this.add.text(width / 2, height * 0.72, "PRESS SPACE OR CLICK TO CONTINUE", {
      fontFamily: "Arial, sans-serif",
      fontSize: "20px",
      color: "#ffffff",
      stroke: "#0b0820",
      strokeThickness: 4
    }).setOrigin(0.5);
    this.tweens.add({ targets: prompt, alpha: 0.35, duration: 600, yoyo: true, repeat: -1 });
    this.time.delayedCall(600, () => {
      const go = () => this.scene.start("main_menu");
      this.input.keyboard?.once("keydown-SPACE", go);
      this.input.keyboard?.once("keydown-ENTER", go);
      this.input.once("pointerdown", go);
    });
  }
  update() {
  }
};

// conductor/skill_seeds/phaser__card_game__small/units/integration_pass/integration_pass/main.ts
var config = {
  type: Phaser5.AUTO,
  parent: "game",
  width: 960,
  height: 540,
  backgroundColor: "#0a1a0a",
  pixelArt: true,
  physics: { default: "arcade", arcade: { gravity: { x: 0, y: 0 }, debug: false } },
  scale: { mode: Phaser5.Scale.FIT, autoCenter: Phaser5.Scale.CENTER_BOTH },
  scene: [PreloaderScene, MainMenuScene, GameScene, GameOverScene]
};
var game = new Phaser5.Game(config);
window.game = game;
var main_default = game;
export {
  main_default as default
};
