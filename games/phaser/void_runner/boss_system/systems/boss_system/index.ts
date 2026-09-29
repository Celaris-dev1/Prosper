export * from './constants';
export * from './attack_patterns';
export * from './mothership';

import { Mothership } from './mothership';
import { BOSS_STATS, BOSS_PHASES, BOSS_LIMITS, clampFinite, phaseIndexForHealth } from './constants';
import { ATTACK_PATTERNS, getPattern, cullOutOfBounds } from './attack_patterns';

export { Mothership, BOSS_STATS, BOSS_PHASES, BOSS_LIMITS, clampFinite, phaseIndexForHealth, ATTACK_PATTERNS, getPattern, cullOutOfBounds };
export default { Mothership, BOSS_STATS, BOSS_PHASES };