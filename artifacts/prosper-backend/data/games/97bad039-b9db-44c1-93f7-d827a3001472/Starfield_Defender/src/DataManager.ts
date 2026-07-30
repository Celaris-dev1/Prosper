import { DataStore } from 'roblox';

export class DataManager {
  private dataStore: DataStore;

  constructor() {
    this.dataStore = DataStoreService:GetServerStore();
  }

  async saveData(): Promise<void> {
    this.dataStore:Set({
      score: 0,
      lives: 3
    });
  }

  async loadData(): Promise<void> {
    const data = await this.dataStore:Get();
    this.data = data;
  }
}