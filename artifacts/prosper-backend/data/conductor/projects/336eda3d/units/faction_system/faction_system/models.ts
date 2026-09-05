export interface Faction {
  id: string;
  name: string;
  description: string;
  members: FactionMember[];
}

export interface FactionMember {
  id: string;
  name: string;
  role: string;
}