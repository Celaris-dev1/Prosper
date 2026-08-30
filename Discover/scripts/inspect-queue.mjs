import { Queue } from 'bullmq';
import Redis from 'ioredis';

const q = new Queue('discovery-crawl', { connection: new Redis('redis://localhost:6379') });
for (const state of ['waiting', 'active', 'delayed', 'failed', 'completed']) {
  const jobs = await q.getJobs([state], 0, 30);
  console.log(state.toUpperCase(), jobs.length);
  for (const j of jobs.slice(0, 8)) {
    console.log('  ', String(j.data?.url ?? '').slice(0, 70), '| attempts:', j.attemptsMade, '|', j.failedReason ?? '', '|', j.processedOn ? 'processed' : 'unprocessed');
  }
}
process.exit(0);
