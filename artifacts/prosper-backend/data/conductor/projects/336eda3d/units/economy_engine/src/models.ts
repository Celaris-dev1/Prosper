export interface Resource {
  id: string;
  name: string;
  quantity: number;
  price: number;
}

export interface MarketOrder {
  id: string;
  resourceId: string;
  quantity: number;
  price: number;
  type: 'buy' | 'sell';
}

export interface PlayerState {
  credits: number;
  inventory: Resource[];
}