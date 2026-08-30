import { BalanceConfig, DEFAULT_BALANCE } from './validator';

export class Balancer {
  private currentConfig: BalanceConfig;
  private history: BalanceConfig[] = [];

  constructor(initialConfig: BalanceConfig = { ...DEFAULT_BALANCE }) {
    this.currentConfig = { ...initialConfig };
    this.history.push({ ...this.currentConfig });
  }

  getConfig(): BalanceConfig {
    return { ...this.currentConfig };
  }

  adjustBalance(updates: Partial<BalanceConfig>): BalanceConfig {
    const newConfig = { ...this.currentConfig, ...updates };
    this.history.push({ ...this.currentConfig });
    this.currentConfig = newConfig;
    return { ...this.currentConfig };
  }

  rollback(): BalanceConfig | null {
    if (this.history.length <= 1) return null;
    this.history.pop(); // Remove current
    const previous = this.history.pop()!;
    this.currentConfig = { ...previous };
    this.history.push({ ...previous }); // Keep in history
    return { ...this.currentConfig };
  }

  resetToDefault(): BalanceConfig {
    this.history.push({ ...this.currentConfig });
    this.currentConfig = { ...DEFAULT_BALANCE };
    return { ...this.currentConfig };
  }

  getHistory(): BalanceConfig[] {
    return [...this.history];
  }
}