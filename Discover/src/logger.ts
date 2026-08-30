import pino from 'pino';
import { config } from './config.js';

// stderr so stdio-based transports (MCP) can own stdout
export const logger = pino(
  {
    level: config.logLevel,
    base: undefined,
  },
  pino.destination({ dest: 2, sync: false })
);
