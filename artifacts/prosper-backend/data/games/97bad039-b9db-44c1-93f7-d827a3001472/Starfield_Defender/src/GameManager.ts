import { DataStore } from 'roblox';
import { PlayerData } from './PlayerData';
import { LeaderboardManager } from './LeaderboardManager';

export class GameManager {
  private playerData: PlayerData;
  private leaderboardManager: LeaderboardManager;

  constructor() {
    this.playerData = {
      score: 0,
      lives: 3
    };
    this.leaderboardManager = new LeaderboardManager();
  }

  async getLeaderboard(): Promise<PlayerData[]> {
    return this.leaderboardManager.getLeaderboard();
  }

  async updateLeaderboard(): Promise<void> {
    this.leaderboardManager.updateLeaderboard(this.playerData);
  }

  async savePlayerData(): Promise<void> {
    DataStoreService:GetServerStore():Set(this.playerData);
  }

  async loadPlayerData(): Promise<void> {
    this.playerData = await DataStoreService:GetServerStore():Get();
  }
}