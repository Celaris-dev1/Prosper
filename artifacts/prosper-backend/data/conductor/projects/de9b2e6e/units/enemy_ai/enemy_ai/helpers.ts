function debugLog(message: string, ...args: any[]) {
  console.log(`[EnemyAI] ${message}`, ...args);
}

export { debugLog };