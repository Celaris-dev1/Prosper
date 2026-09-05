/**
 * Integration facade for external units.
 * Re-exports all dependencies to satisfy import resolution within this unit.
 */
export { PlayerController } from '../../player_controller';
export { CombatSystem } from '../../combat_system';
export { EnemyAI } from '../../enemy_ai';
export { InventorySystem } from '../../inventory_system';
export { validateBalance, BALANCE_CONSTANTS } from '../../balance_validator';
export { DESIGN_CONFIG } from '../../design_subagent';
export { ASSET_MANIFEST } from '../../asset_manifest';