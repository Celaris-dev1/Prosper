"""
core/js_service_generator.py
==============================
CC2-2: Multi-File System Generation for JavaScript/Node.js services.

Generates 5 files per system minimum:
- index.js — main logic
- constants.js — all numerical values from manifest
- handlers.js — event and message handlers
- schema.js — data structures
- tests/[service].test.js — basic test coverage

This replaces the single-file generation approach and scales output from
11 files to 55+ files minimum, reaching 165+ for epic scope (Celaris).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

from core.gdd_parser import GDDBuildSpec, ServerService
from core.build_manifest_generator import BuildManifest


# ── Output types ─────────────────────────────────────────────────────────────

@dataclass
class JSServiceFiles:
    """Container for all files generated for a single JavaScript service."""
    service_name: str
    files: Dict[str, str] = field(default_factory=dict)

    def add(self, path: str, content: str):
        self.files[path] = content

    def file_count(self) -> int:
        return len(self.files)


@dataclass
class JSServiceOutput:
    """Container for all generated JavaScript services."""
    services: List[JSServiceFiles] = field(default_factory=list)
    docker_compose: str = ""
    env_example: str = ""
    readme: str = ""
    package_json: str = ""

    def all_files(self) -> Dict[str, str]:
        out: Dict[str, str] = {}
        for svc in self.services:
            for path, content in svc.files.items():
                out[f"services/{svc.service_name}/{path}"] = content
        out["docker-compose.yml"] = self.docker_compose
        out[".env.example"] = self.env_example
        out["README.md"] = self.readme
        out["package.json"] = self.package_json
        return out

    def total_file_count(self) -> int:
        return sum(svc.file_count() for svc in self.services) + 4  # +4 for root files


# ── Template Generators ──────────────────────────────────────────────────────

def _generate_index_js(svc: ServerService, spec: GDDBuildSpec, manifest: Optional[BuildManifest] = None, gdd_context: Optional[str] = None) -> str:
    """Generate index.js — main logic file for the service."""
    responsibilities = ", ".join(svc.responsibilities) or "core game service"
    service_desc = f"{svc.name} service — {responsibilities}"

    # Import constants and handlers
    imports = []
    if manifest and manifest.constants:
        imports.append("const constants = require('./constants');")
    else:
        imports.append("// const constants = require('./constants');")

    imports.append("const { handlers } = require('./handlers');")
    imports.append("const schemas = require('./schema');")
    imports.append("")

    # Generate Express app setup
    code = """'use strict';

""" + service_desc + """

""" + "\n".join(imports) + """
const express = require('express');
const cors = require('cors');
const http = require('http');
const WebSocket = require('ws');

const app = express();
const server = http.createServer(app);

// Middleware
app.use(cors());
app.use(express.json());

// Authentication middleware
const authenticate = (req, res, next) => {
  const secret = req.headers['x-prosper-secret'];
  const expected = process.env.PROSPER_SECRET_KEY;
  if (!expected || secret === expected) {
    return next();
  }
  return res.status(401).json({ error: 'Unauthorized' });
};

// Health endpoint
app.get('/health', (req, res) => {
  res.json({ status: 'ok', service: '""" + svc.name + """' });
});

"""

    # Generate domain-specific endpoints based on responsibilities
    endpoint_count = 0
    for resp in svc.responsibilities[:3]:  # At least 3 endpoints
        endpoint_count += 1
        endpoint_name = resp.lower().replace(" ", "_")
        resp_compact = resp.replace(" ", "").replace("-", "")
        code += """
// {resp} endpoint
app.post('/{endpoint_name}', authenticate, async (req, res) => {{
  try {{
    const payload = schemas.validate{resp_compact}(req.body);
    const result = await handlers.handle{resp_compact}(payload);
    res.json(result);
  }} catch (error) {{
    res.status(400).json({{ error: error.message }});
  }}
}});

""".format(resp=resp, endpoint_name=endpoint_name, resp_compact=resp_compact)

    # Add WebSocket if this is a game/realtime service
    svc_lower = svc.name.lower()
    if any(kw in svc_lower for kw in ("game", "combat", "world", "realtime", "websocket")):
        code += """
// WebSocket setup
const wss = new WebSocket.Server({ server });

wss.on('connection', (ws, req) => {
  const playerId = req.headers['x-player-id'] || 'unknown';
  handlers.registerClient(ws, playerId);

  ws.on('message', (message) => {
    try {
      const data = JSON.parse(message);
      handlers.handleWebSocketMessage(ws, data);
    } catch (error) {
      ws.send(JSON.stringify({ error: 'Invalid message format' }));
    }
  });

  ws.on('close', () => {
    handlers.unregisterClient(ws, playerId);
  });
});

"""

    # Server startup
    port = svc.port or 3000
    code += """
// Start server
const PORT = process.env.PORT || {port};
server.listen(PORT, () => {{
  console.log('{svc_name} service running on port', PORT);
}});

module.exports = {{ app, server, wss }};
""".format(port=port, svc_name=svc.name)

    return code


def _generate_constants_js(svc: ServerService, spec: GDDBuildSpec, manifest: Optional[BuildManifest] = None, gdd_context: Optional[str] = None) -> str:
    """Generate constants.js — all numerical values from manifest."""
    lines = [
        "'use strict';",
        "",
        "// Constants for " + svc.name + " service",
        "// Generated from GDD: " + spec.title,
        "// All values traceable to the GDD",
        "",
    ]

    # Inject GDD context comment if provided
    if gdd_context:
        lines.append("// GDD Context: " + gdd_context[:200] + "...")
        lines.append("")

    if manifest:
        # Extract relevant constants for this service
        lines.append("module.exports = {")

        # Add ship classes if available
        if manifest.ship_classes:
            lines.append("  // Ship classes")
            for name, ship in manifest.ship_classes.items():
                lines.append("  " + name + ": {")
                lines.append(f"    hull: {ship.hull},")
                lines.append(f"    shields: {ship.shields},")
                lines.append(f"    armor: {ship.armor},")
                lines.append(f"    warpSpeed: {ship.warp_speed},")
                lines.append(f"    evasion: {ship.evasion},")
                lines.append(f"    weaponSlots: {ship.weapon_slots},")
                lines.append(f"    moduleSlots: {ship.module_slots},")
                lines.append(f"    cargoCapacity: {ship.cargo_capacity},")
                lines.append(f"    crew: {ship.crew},")
                lines.append(f"    cost: {ship.cost},")
                lines.append(f"    buildTime: {ship.build_time},")
                lines.append(f"    role: '{ship.role}',")
                lines.append(f"    specialTraits: {json.dumps(ship.special_traits)},")
                lines.append(f"  }},")

        # Add damage modifiers
        if manifest.damage_modifiers:
            lines.append("  // Damage modifiers")
            for damage_type, mods in manifest.damage_modifiers.items():
                lines.append("  " + damage_type + "Modifiers: {")
                lines.append(f"    Shield: {mods.Shield},")
                lines.append(f"    Armor: {mods.Armor},")
                lines.append(f"    Hull: {mods.Hull},")
                lines.append(f"  }},")

        # Add timers
        if manifest.timers:
            lines.append("  // Timers (milliseconds)")
            for name, value in manifest.timers.items():
                lines.append(f"  {name}: {value},")

        # Add costs
        if manifest.costs:
            lines.append("  // Costs")
            for name, value in manifest.costs.items():
                lines.append(f"  {name}: {value},")

        # Add population caps
        if manifest.population_caps:
            lines.append("  // Population caps")
            for name, value in manifest.population_caps.items():
                lines.append(f"  {name}: {value},")

        # Add all other constants
        if manifest.constants:
            lines.append("  // Additional constants")
            for name, value in manifest.constants.items():
                if isinstance(value, str):
                    lines.append(f"  {name}: '{value}',")
                else:
                    lines.append(f"  {name}: {value},")

        lines.append("};")
    else:
        # Fallback: generate from spec
        lines.append("module.exports = {")
        lines.append(f"  // Game: {spec.title}")
        lines.append(f"  // Genre: {spec.genre}")
        lines.append(f"  maxPlayers: {spec.max_players},")
        lines.append(f"  tickRateMs: {spec.tick_rate_ms},")
        lines.append("};")

    return "\n".join(lines)


def _generate_handlers_js(svc: ServerService, spec: GDDBuildSpec) -> str:
    """Generate handlers.js — event and message handlers."""
    code = """'use strict';

// Event and message handlers for """ + svc.name + """ service

const clients = new Map(); // WebSocket clients: ws -> playerId

// Register a WebSocket client
function registerClient(ws, playerId) {
  clients.set(ws, playerId);
  console.log('Client connected:', playerId);
  return playerId;
}

// Unregister a WebSocket client
function unregisterClient(ws, playerId) {
  clients.delete(ws);
  console.log('Client disconnected:', playerId);
}

// Broadcast to all clients
function broadcast(event, data) {
  const message = JSON.stringify({ event, data });
  clients.forEach((playerId, ws) => {
    if (ws.readyState === WebSocket.OPEN) {
      ws.send(message);
    }
  });
}

// Send to specific client
function sendTo(playerId, event, data) {
  for (const [ws, pid] of clients.entries()) {
    if (pid === playerId && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ event, data }));
      return true;
    }
  }
  return false;
}
"""

    # Generate handler functions based on responsibilities
    for resp in svc.responsibilities[:5]:
        handler_name = resp.replace(" ", "").replace("-", "")
        code += """
// Handler for {resp}
async function handle{handler_name}(payload) {{
  // TODO: Implement {resp} logic
  // Access constants via: const constants = require('./constants');
  console.log('Handling {resp}:', payload);

  // Example: validate input
  if (!payload) {{
    throw new Error('Invalid payload for {resp}');
  }}

  // TODO: Add actual business logic
  return {{ success: true, message: '{resp} handled', payload }};
}}
""".format(resp=resp, handler_name=handler_name)

    # Add WebSocket message handler
    code += """
// WebSocket message handler
function handleWebSocketMessage(ws, message) {
  const playerId = clients.get(ws);
  switch (message.event) {
    case 'ping':
      sendTo(playerId, 'pong', { timestamp: Date.now() });
      break;
    default:
      console.log('Unknown event:', message.event);
  }
}

module.exports = {
  registerClient,
  unregisterClient,
  broadcast,
  sendTo,
  handleWebSocketMessage,
"""

    # Export all handler functions
    for resp in svc.responsibilities[:5]:
        handler_name = resp.replace(" ", "").replace("-", "")
        code += f"  handle{handler_name},\n"
    code += "};"

    return code


def _generate_schema_js(svc: ServerService, spec: GDDBuildSpec) -> str:
    """Generate schema.js — data structures using Joi validation."""
    code = """'use strict';

const Joi = require('joi');

// Schema definitions for """ + svc.name + """ service

module.exports = {
"""

    # Generate schemas based on responsibilities
    for i, resp in enumerate(svc.responsibilities[:5]):
        schema_name = resp.replace(" ", "").replace("-", "")
        code += """
  // Schema for {resp}
  {schema_name}Schema: Joi.object({{
    id: Joi.string().uuid().required(),
    name: Joi.string().required(),
    timestamp: Joi.number().integer().min(0).required(),
    // Add {resp}-specific fields here
    data: Joi.object().required(),
  }}),

  validate{schema_name}: (payload) => {{
    const {{ value, error }} = {schema_name}Schema.validate(payload, {{ abortEarly: false }});
    if (error) {{
      throw new Error(error.details.map(d => d.message).join(', '));
    }}
    return value;
  }},

""".format(resp=resp, schema_name=schema_name)

    code += """
  // Base response schema
  responseSchema: Joi.object({
    success: Joi.boolean().required(),
    data: Joi.any(),
    error: Joi.string().allow(null),
    timestamp: Joi.number().integer().min(0).required(),
  }),

  // Error schema
  errorSchema: Joi.object({
    error: Joi.string().required(),
    code: Joi.string().required(),
    details: Joi.any(),
  }),
};
"""

    return code


def _generate_test_js(svc: ServerService, spec: GDDBuildSpec) -> str:
    """Generate tests/[service].test.js — basic test coverage."""
    code = """'use strict';

const assert = require('assert');
const { describe, it, before, after } = require('mocha');

""" + f"// Tests for {svc.name} service" + """

const { app, server }} = require('../index.js');
const http = require('http');

describe('""" + svc.name + """ Service', () => {
  let testServer;

  before((done) => {
    testServer = server.listen(0, 'localhost', () => {
      done();
    });
  });

  after((done) => {
    testServer.close(done);
  });

  describe('Health endpoint', () => {
    it('should return 200 and ok status', async () => {
      const port = testServer.address().port;
      const response = await new Promise((resolve) => {
        http.get(`http://localhost:${port}/health`, (res) => {
          let data = '';
          res.on('data', (chunk) => data += chunk);
          res.on('end', () => resolve({ status: res.statusCode, data: JSON.parse(data) }));
        });
      });

      assert.strictEqual(response.status, 200);
      assert.strictEqual(response.data.status, 'ok');
      assert.strictEqual(response.data.service, '""" + svc.name + """');
    });
  });
"""

    # Generate test cases for each responsibility
    for resp in svc.responsibilities[:3]:
        endpoint_name = resp.lower().replace(" ", "_")
        resp_under = resp.replace(" ", "_")
        code += """

  describe('{resp} endpoint', () => {{
    it('should handle POST /{endpoint_name}', async () => {{
      const port = testServer.address().port;
      const payload = {{ test: true, name: '{resp_under}' }};

      const response = await new Promise((resolve) => {{
        const req = http.request({{
          hostname: 'localhost',
          port: port,
          path: '/{endpoint_name}',
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
        }}, (res) => {{
          let data = '';
          res.on('data', (chunk) => data += chunk);
          res.on('end', () => resolve({{ status: res.statusCode, data: JSON.parse(data) }}));
        }});
        req.write(JSON.stringify(payload));
        req.end();
      }});

      assert.strictEqual(response.status, 200);
      assert(response.data.success !== undefined);
    }});
  }});

""".format(resp=resp, endpoint_name=endpoint_name, resp_under=resp_under)

    code += """\n});
"""

    return code


def _generate_package_json(services: List[ServerService]) -> str:
    """Generate package.json for the entire project."""
    service_deps = {}
    for svc in services:
        svc_lower = svc.name.lower()
        if any(kw in svc_lower for kw in ("game", "combat", "world", "realtime")):
            service_deps["ws"] = "^8.15.0"
            break

    deps = {
        "express": "^4.18.2",
        "cors": "^2.8.5",
        "joi": "^17.11.0",
        "uuid": "^9.0.1",
        "mocha": "^10.2.0",
        "chai": "^4.3.8",
        **service_deps
    }

    dev_deps = {
        "nodemon": "^3.0.2"
    }

    scripts = {
        "start": "node services/index.js",
        "start:all": "concurrently \"node services/*/index.js\"",
        "test": "mocha services/*/tests/*.test.js",
        "test:watch": "nodemon --exec \"npm test\""
    }

    pkg = {
        "name": "prosper-generated-game",
        "version": "1.0.0",
        "description": "Game backend generated by Prosper",
        "main": "services/index.js",
        "scripts": scripts,
        "dependencies": deps,
        "devDependencies": dev_deps,
        "engines": {
            "node": ">=18.0.0"
        }
    }

    return json.dumps(pkg, indent=2)


def _generate_docker_compose(services: List[ServerService], spec: GDDBuildSpec) -> str:
    """Generate docker-compose.yml for multi-server deployment."""
    lines = ["version: '3.9'", "services:"]

    for i, svc in enumerate(services):
        port = svc.port or (8001 + i)
        lines += [
            f"  {svc.name}:",
            f"    build: ./services/{svc.name}",
            f"    ports:",
            f"      - '{port}:{port}'",
            f"    environment:",
            f"      - PROSPER_SECRET_KEY=${{PROSPER_SECRET_KEY}}",
            f"      - NODE_ENV=production",
        ]

        # Add service-specific environment variables
        for j, other in enumerate(services):
            if other.name != svc.name:
                var = other.name.upper().replace("-", "_")
                lines.append(f"      - {var}_URL=http://{other.name}:{other.port or (8001 + j)}")

        lines.append(f"    restart: unless-stopped")
        lines.append("")

    # Add Redis for shared state
    lines += [
        "  redis:",
        "    image: redis:7-alpine",
        "    ports:",
        "      - '6379:6379'",
        "    volumes:",
        "      - redis_data:/data",
        "",
    ]

    lines += ["volumes:", "  redis_data:"]

    return "\n".join(lines) + "\n"


def _generate_env_example(services: List[ServerService]) -> str:
    """Generate .env.example file."""
    lines = [
        "# Prosper Generated Game Environment",
        "PROSPER_SECRET_KEY=change-me",
        "NODE_ENV=development",
        "",
    ]

    for svc in services:
        var = svc.name.upper().replace("-", "_")
        lines.append(f"{var}_URL=http://localhost:{svc.port or 8001}")

    lines.append("")

    return "\n".join(lines) + "\n"


def _generate_readme(spec: GDDBuildSpec, file_count: int) -> str:
    """Generate README.md for the project."""
    service_list = "\n".join(
        f"- **{s.name}** (port {s.port}) — {', '.join(s.responsibilities[:3]) or 'core service'}"
        for s in spec.server_services
    )

    return f"""# {spec.title} — Generated by Prosper v5.51

## Overview

This project was generated by Prosper's MMO Backend Generator from the Game Design Document: **{spec.title}**
Genre: **{spec.genre}** | Scope: **{spec.scope if hasattr(spec, 'scope') else 'epic'}**

## Services

{service_list}

## Quick Start

### Prerequisites
- Node.js >= 18.0.0
- Docker and Docker Compose (optional, for containerized deployment)

### Installation

```bash
# Install dependencies for all services
find services -name "package.json" -execdir npm install \;

# Or use pnpm for faster installs
find services -name "package.json" -execdir pnpm install \;
```

### Running Development Servers

```bash
# Start all services (requires concurrently)
npm run start:all

# Or start services individually
cd services/{spec.server_services[0].name if spec.server_services else 'game'}
node index.js
```

### Running Tests

```bash
npm test
# or
npm run test:watch
```

### Docker Deployment

```bash
docker-compose up -d
```

## Architecture

- **Genre:** {spec.genre}
- **Max Players:** {spec.max_players}
- **Tick Rate:** {spec.tick_rate_ms}ms
- **WebSocket:** {'yes' if spec.uses_websocket else 'no'}
- **Total Files Generated:** {file_count}

## File Structure

```
.
├── services/
│   └── <service-name>/
│       ├── index.js          # Main service logic
│       ├── constants.js      # All numerical values from GDD
│       ├── handlers.js       # Event and message handlers
│       ├── schema.js         # Data structures with Joi validation
│       └── tests/
│           └── <service>.test.js  # Test coverage
├── docker-compose.yml        # Multi-server config
├── package.json             # Project dependencies
├── .env.example             # Environment template
└── README.md                # This file
```

## No Magic Numbers

Every numerical value in this project is traceable to the Game Design Document (GDD).
The `constants.js` file in each service contains all relevant values extracted from the GDD.

## Generated Files: {file_count}

---

**Generated by Prosper v5.51** | **Build Date:** $(date)
"""


# ── Main Generator Function ───────────────────────────────────────────────────

def generate_js_services(
    spec: GDDBuildSpec,
    manifest: Optional[BuildManifest] = None,
    gdd_chunks: Optional[Dict[str, str]] = None
) -> JSServiceOutput:
    """
    CC2-2 & CC2-3: Generate JavaScript services with 5 files per system minimum
    and GDD context injection.

    This generates:
    - index.js — main logic
    - constants.js — all numerical values from manifest
    - handlers.js — event and message handlers
    - schema.js — data structures
    - tests/[service].test.js — basic test coverage

    Args:
        spec: GDDBuildSpec from parsed GDD
        manifest: Optional BuildManifest with extracted constants
        gdd_chunks: Optional dict mapping service names to relevant GDD chunks

    Returns:
        JSServiceOutput containing all generated files
    """
    output = JSServiceOutput()

    # Map service names to relevant GDD sections based on responsibilities
    if gdd_chunks is None:
        gdd_chunks = {}

    services = spec.server_services
    if not services:
        # Fallback: create default services based on genre profile
        profile = spec.genre_profile
        if profile:
            port = 8001
            for name in profile.backend_services:
                services.append(ServerService(name=name, port=port))
                port += 1
        else:
            # Default to common service names
            services = [
                ServerService(name="game", port=8001),
                ServerService(name="combat", port=8002),
                ServerService(name="economy", port=8003),
                ServerService(name="auth", port=8004),
            ]

    for svc in services:
        sf = JSServiceFiles(service_name=svc.name)

        # Get GDD context for this service
        service_context = gdd_chunks.get(svc.name, "")

        # Generate all 5 required files with GDD context injection
        sf.add("index.js", _generate_index_js(svc, spec, manifest, service_context))
        sf.add("constants.js", _generate_constants_js(svc, spec, manifest, service_context))
        sf.add("handlers.js", _generate_handlers_js(svc, spec))
        sf.add("schema.js", _generate_schema_js(svc, spec))

        # Create tests directory
        test_content = _generate_test_js(svc, spec)
        sf.add("tests/" + svc.name + ".test.js", test_content)

        output.services.append(sf)

    # Generate root-level files
    output.docker_compose = _generate_docker_compose(services, spec)
    output.env_example = _generate_env_example(services)
    output.package_json = _generate_package_json(services)
    output.readme = _generate_readme(spec, output.total_file_count())

    return output


def generate_js_service(
    service_name: str,
    spec: GDDBuildSpec,
    manifest: Optional[BuildManifest] = None
) -> JSServiceFiles:
    """
    Generate a single JavaScript service with 5 files.

    Args:
        service_name: Name of the service to generate
        spec: GDDBuildSpec from parsed GDD
        manifest: Optional BuildManifest with extracted constants

    Returns:
        JSServiceFiles containing all generated files for this service
    """
    svc = ServerService(name=service_name, port=8001)
    sf = JSServiceFiles(service_name=service_name)

    sf.add("index.js", _generate_index_js(svc, spec, manifest))
    sf.add("constants.js", _generate_constants_js(svc, spec, manifest))
    sf.add("handlers.js", _generate_handlers_js(svc, spec))
    sf.add("schema.js", _generate_schema_js(svc, spec))
    sf.add("tests/" + service_name + ".test.js", _generate_test_js(svc, spec))

    return sf


if __name__ == "__main__":
    # Example usage
    from core.gdd_parser import GDDBuildSpec, ServerService

    spec = GDDBuildSpec(
        title="Celaris",
        genre="MMO",
        max_players=10000,
        tick_rate_ms=50,
        uses_websocket=True,
        server_services=[
            ServerService(
                name="game",
                port=8001,
                responsibilities=["Player management", "World state", "Movement"]
            ),
            ServerService(
                name="combat",
                port=8002,
                responsibilities=["Damage calculation", "Hit detection", "Combat events"]
            ),
        ]
    )

    output = generate_js_services(spec)
    print(f"Generated {output.total_file_count()} files across {len(output.services)} services")
    print("Files:", list(output.all_files().keys())[:10])
