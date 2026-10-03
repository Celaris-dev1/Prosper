# Service pack smoke tests

`python -m conductor.packs smoke [PACK_ID ...]` boots the Node services of a pack and checks that each one starts, binds a port, answers HTTP and stays up. It needs `PROSPER_PACK_SOURCES` pointing at the source repo (the Celaris repo).

For each service pack it:

1. exports the pack and the packs it requires to a scratch folder (`registry.export`), so what is booted is exactly what a game would receive;
2. runs `npm install --omit=dev` in each service folder;
3. starts the service with a throwaway environment: strong dummy secrets, databases pointed at ports nothing listens on, and the service's own default port;
4. waits up to 25 s for a TCP port to open (found with `lsof` on the process), then asks `GET /health`, falling back to `GET /`. **Any HTTP answer counts**: a 404 proves the server routes requests;
5. waits 2.5 s more and checks the process is still alive.

| verdict | meaning |
|---|---|
| `boots` | listening, answered HTTP, still alive |
| `crash` | exited while starting (the output tail is in the detail), typically because it exits when its database is unreachable |
| `no-listen` | still running but never opened a port |
| `no-answer` | opened a port that does not speak HTTP |
| `died-after-boot` | answered, then exited |
| `install-failed` | `npm install` failed |

A pass writes `verified = {level: gated, gate: smoke}` on the pack; a failure writes `failing`.

## What it does not prove

The databases are not running, so anything that needs one (every real request path) is untested; a service must merely survive their absence at start-up. That is deliberate: the test is cheap and runs anywhere. Behavioural tests against real Postgres/Mongo/Redis are the next level and need those servers.
