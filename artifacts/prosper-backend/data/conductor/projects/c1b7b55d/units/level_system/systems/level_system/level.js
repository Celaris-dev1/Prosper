/**
 * Level System - Level class
 * Handles loading, validation, and access to level data.
 * Ensures data integrity and provides a safe interface for the game.
 */
export class Level {
  /**
   * Create a Level from a raw data object.
   * @param {Object} data - Raw level data.
   * @throws {Error} If data is invalid.
   */
  constructor(data) {
    this.raw = data;
    this.validate();
    this.name = data.name || 'Untitled';
    this.width = data.width;
    this.height = data.height;
    this.spawn = data.spawn;
    this.platforms = data.platforms;
    this.coins = data.coins;
    this.goal = data.goal;
  }

  /**
   * Validate level data structure and values.
   * @throws {Error} On any validation failure.
   */
  validate() {
    const d = this.raw;
    if (!d || typeof d !== 'object') {
      throw new Error('Level data must be an object');
    }
    if (typeof d.width !== 'number' || d.width <= 0) {
      throw new Error('Level width must be a positive number');
    }
    if (typeof d.height !== 'number' || d.height <= 0) {
      throw new Error('Level height must be a positive number');
    }
    if (!Array.isArray(d.platforms) || d.platforms.length === 0) {
      throw new Error('Level must have at least one platform');
    }
    if (!Array.isArray(d.coins)) {
      throw new Error('Level coins must be an array');
    }
    if (!d.goal || typeof d.goal !== 'object') {
      throw new Error('Level must have a goal');
    }
    if (!d.spawn || typeof d.spawn !== 'object') {
      throw new Error('Level must have a spawn point');
    }

    // Validate spawn
    this._validatePoint(d.spawn, 'spawn');
    // Validate goal
    this._validatePoint(d.goal, 'goal');
    // Validate platforms
    d.platforms.forEach((p, i) => {
      if (!p || typeof p !== 'object') {
        throw new Error(`Platform ${i} must be an object`);
      }
      for (const key of ['x', 'y', 'width', 'height']) {
        if (typeof p[key] !== 'number' || p[key] <= 0) {
          throw new Error(`Platform ${i} ${key} must be a positive number`);
        }
      }
      // Ensure platform is within bounds
      if (p.x < 0 || p.y < 0 || p.x + p.width > d.width || p.y + p.height > d.height) {
        throw new Error(`Platform ${i} is out of bounds`);
      }
    });
    // Validate coins
    d.coins.forEach((c, i) => this._validatePoint(c, `coin ${i}`));

    // Ensure at least one path from spawn to goal exists
    if (!this._hasPath()) {
      throw new Error('No path from spawn to goal exists');
    }
  }

  /**
   * Validate a point (x,y) within bounds.
   * @param {Object} point - {x, y}
   * @param {string} label - For error messages.
   * @private
   */
  _validatePoint(point, label) {
    if (typeof point.x !== 'number' || typeof point.y !== 'number') {
      throw new Error(`${label} must have numeric x and y`);
    }
    if (point.x < 0 || point.y < 0 || point.x > this.raw.width || point.y > this.raw.height) {
      throw new Error(`${label} is out of bounds`);
    }
  }

  /**
   * Check if there is a reachable path from spawn to goal.
   * Uses a simple graph of platforms: two platforms are connected if
   * the player can jump from one to the other (max jump height/distance).
   * @returns {boolean}
   * @private
   */
  _hasPath() {
    const d = this.raw;
    const platforms = d.platforms;
    const spawn = d.spawn;
    const goal = d.goal;

    // Find platform containing spawn and goal
    const spawnPlatform = this._findPlatformAt(spawn.x, spawn.y);
    const goalPlatform = this._findPlatformAt(goal.x, goal.y);
    if (!spawnPlatform || !goalPlatform) {
      return false;
    }

    // Build adjacency list
    const adj = platforms.map(() => []);
    for (let i = 0; i < platforms.length; i++) {
      for (let j = i + 1; j < platforms.length; j++) {
        if (this._canJump(platforms[i], platforms[j])) {
          adj[i].push(j);
          adj[j].push(i);
        }
      }
    }

    // BFS from spawn platform to goal platform
    const startIdx = platforms.indexOf(spawnPlatform);
    const goalIdx = platforms.indexOf(goalPlatform);
    const visited = new Array(platforms.length).fill(false);
    const queue = [startIdx];
    visited[startIdx] = true;
    while (queue.length > 0) {
      const cur = queue.shift();
      if (cur === goalIdx) return true;
      for (const next of adj[cur]) {
        if (!visited[next]) {
          visited[next] = true;
          queue.push(next);
        }
      }
    }
    return false;
  }

  /**
   * Find the platform that contains a given point.
   * @param {number} x
   * @param {number} y
   * @returns {Object|null}
   * @private
   */
  _findPlatformAt(x, y) {
    return this.raw.platforms.find(p =>
      x >= p.x && x <= p.x + p.width &&
      y >= p.y && y <= p.y + p.height
    ) || null;
  }

  /**
   * Determine if a player can jump from platform A to platform B.
   * Assumes max jump height = 150px, max horizontal distance = 200px.
   * @param {Object} a - Platform A
   * @param {Object} b - Platform B
   * @returns {boolean}
   * @private
   */
  _canJump(a, b) {
    const MAX_JUMP_HEIGHT = 150;
    const MAX_JUMP_DISTANCE = 200;
    // Horizontal distance between platform edges
    const aLeft = a.x, aRight = a.x + a.width;
    const bLeft = b.x, bRight = b.x + b.width;
    const horizDist = Math.max(0, Math.max(aLeft - bRight, bLeft - aRight));
    // Vertical distance between platform tops (assume player stands on top)
    const aTop = a.y, bTop = b.y;
    const vertDist = Math.abs(aTop - bTop);
    return horizDist <= MAX_JUMP_DISTANCE && vertDist <= MAX_JUMP_HEIGHT;
  }
}

/**
 * Load a level from a JSON string.
 * @param {string} json - JSON string.
 * @returns {Level}
 */
export function loadLevelFromJSON(json) {
  let data;
  try {
    data = JSON.parse(json);
  } catch (e) {
    throw new Error(`Invalid JSON: ${e.message}`);
  }
  return new Level(data);
}

/**
 * Load a level from a URL (fetch).
 * @param {string} url - URL to JSON file.
 * @returns {Promise<Level>}
 */
export async function loadLevelFromURL(url) {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`Failed to load level: ${response.status} ${response.statusText}`);
  }
  const data = await response.json();
  return new Level(data);
}