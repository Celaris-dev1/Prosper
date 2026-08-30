import { Redis } from 'ioredis';
import { WebSocketServer, WebSocket } from 'ws';
import { config } from '../config.js';
import { logger } from '../logger.js';
const CHANNEL = (id) => `research:${id}:content`;
let publisher = null;
const subscriberClients = new Map();
function getPublisher() {
    if (!publisher) {
        publisher = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
    }
    return publisher;
}
/** Publish a message to the research's Redis pub/sub channel (fans out to all WS subscribers). */
export async function publishStreamMessage(researchId, message) {
    const payload = JSON.stringify(message);
    try {
        await getPublisher().publish(CHANNEL(researchId), payload);
    }
    catch (err) {
        logger.warn({ researchId, err: String(err) }, 'failed to publish stream message');
    }
}
/**
 * Attach a WebSocket server at `/?researchId=ID` for live content streaming,
 * backed by Redis pub/sub so it works across processes.
 */
export function attachStreamWs(server) {
    const wss = new WebSocketServer({ noServer: true });
    server.on('upgrade', (req, socket, head) => {
        const url = new URL(req.url ?? '/', 'http://localhost');
        const researchId = url.searchParams.get('researchId');
        wss.handleUpgrade(req, socket, head, (ws) => {
            wss.emit('connection', ws, req, researchId);
        });
    });
    wss.on('connection', async (ws, _req, researchId) => {
        if (!researchId) {
            ws.send(JSON.stringify({ type: 'error', data: 'missing researchId query param' }));
            ws.close(4000, 'missing researchId');
            return;
        }
        // dedicated redis connection per remote subscription
        const sub = new Redis(config.redisUrl, { maxRetriesPerRequest: null });
        await sub.subscribe(CHANNEL(researchId));
        subscriberClients.set(ws, sub);
        ws.send(JSON.stringify({ type: 'subscribed', data: { researchId } }));
        sub.on('message', (_channel, message) => {
            if (ws.readyState === WebSocket.OPEN)
                ws.send(message);
        });
        ws.on('close', () => {
            subscriberClients.delete(ws);
            void sub.quit().catch(() => sub.disconnect());
        });
        ws.on('error', () => {
            /* handled by close */
        });
    });
    logger.info('websocket stream attached');
    return wss;
}
