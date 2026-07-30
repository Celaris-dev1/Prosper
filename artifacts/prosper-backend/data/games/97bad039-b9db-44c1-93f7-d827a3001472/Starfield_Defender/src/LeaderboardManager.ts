import { DataStore } from 'roblox';
import { PlayerData } from './PlayerData';

export class LeaderboardManager {
  private leaderboard: DataStore;

  constructor() {
    this.leaderboard = DataStoreService:GetServerStore();
  }

  async getLeaderboard(): Promise<PlayerData[]> {
    return this.leaderboard:GetSorted('score', true);
  }

  async updateLeaderboard(playerData: PlayerData): Promise<void> {
    this.leaderboard:Set(playerData);
  }
}