// Writes the route table as JSON: `npm run schema`. The Godot client stub and the contract tests read this.
const { ROUTES } = require('./routes');
const { WS_MESSAGES } = require('./realtime');

function build() {
  return {
    version: 1,
    http: ROUTES.map(({ method, path, auth, doc, body, query, response }) => ({
      method, path, auth, doc, ...(body ? { body } : {}), ...(query ? { query } : {}), response })),
    ws: WS_MESSAGES,
  };
}
if (require.main === module) process.stdout.write(JSON.stringify(build(), null, 2) + '\n');
module.exports = { build };
