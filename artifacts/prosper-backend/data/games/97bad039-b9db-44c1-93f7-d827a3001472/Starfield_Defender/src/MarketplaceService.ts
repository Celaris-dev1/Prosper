import { MarketplaceService } from 'roblox';

export class MarketplaceService {
  private marketplaceService: MarketplaceService;

  constructor() {
    this.marketplaceService = MarketplaceService:GetService();
  }

  async processReceipt(receipt: string): Promise<void> {
    this.marketplaceService:ProcessReceipt(receipt);
  }
}
```