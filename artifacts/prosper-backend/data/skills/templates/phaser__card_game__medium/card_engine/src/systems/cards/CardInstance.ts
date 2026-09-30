import { CARD_INDEX } from '../../../../core_config/src/config/CardsConfig';

export type CardType = 'attack' | 'block' | 'heal';

export interface CardDefinitionLike {
  id: string;
  name: string;
  type: CardType;
  cost: number;
  value: number;
  description: string;
}

export class CardInstance {
  private static nextInstanceId = 0;

  readonly instanceId: string;
  readonly definitionId: string;

  constructor(definitionId: string) {
    const def = CARD_INDEX[definitionId];
    if (!def) {
      throw new Error(`Unknown card definition id: ${definitionId}`);
    }
    this.definitionId = definitionId;
    this.instanceId = `card_${CardInstance.nextInstanceId++}`;
  }

  get definition(): CardDefinitionLike {
    const def = CARD_INDEX[this.definitionId];
    if (!def) {
      throw new Error(`Missing definition for ${this.definitionId}`);
    }
    return def as CardDefinitionLike;
  }

  get name(): string {
    return this.definition.name;
  }

  get type(): CardType {
    return this.definition.type;
  }

  get cost(): number {
    return this.definition.cost;
  }

  get value(): number {
    return this.definition.value;
  }

  get description(): string {
    return this.definition.description;
  }
}