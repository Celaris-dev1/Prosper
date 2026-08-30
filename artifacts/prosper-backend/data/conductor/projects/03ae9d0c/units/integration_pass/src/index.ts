/**
 * Central barrel for the integration unit.
 * Re-exports all public APIs from dependency units so that
 * all imports within this unit resolve to this file.
 */
export * from './core_config';
export * from './core_gameplay';
export * from './ui_system';
export * from './input_handler';
export * from './snake_logic';
export * from './collision_system';
export * from './food_system';
export * from './score_difficulty';
export * from './timer_levels';
export * from './ui_manager';
export * from './asset_manifest';
export * from './design_subagent';