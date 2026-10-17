# Prosper user guide

> **v0.1.0: functional, not polished.** Prosper works, but do not expect highly polished visuals from the games it builds. Updates will come regularly.

Prosper is a self-hosted AI game builder. You describe a game; Prosper plans it, writes it in parts, joins the parts, plays the result in a headless browser, and repairs it until it runs. Everything runs on your own computer with your own AI key.

Contents: 1 Start · 2 Activate · 3 Add an AI key · 4 Build a game · 5 What happens during a build · 6 How long a build takes · 7 How reliable it is · 8 Where your files are · 9 Troubleshooting · 10 Support

## 1. Start

Download the zip for your system from the Prosper site, then follow [INSTALL.md](INSTALL.md):

| System | Do this |
|---|---|
| Windows | Unzip, double-click **Install Prosper**, then use the Desktop icon |
| macOS | Unzip, double-click **Install Prosper.command** (right-click, Open, if macOS asks) |
| Linux | `sh scripts/linux/install.sh`, then `prosper` |

The first start creates a private Python environment next to the code and installs packages (a few minutes, once). After that Prosper opens in a second at `http://localhost:8000` (the next free port if 8000 is taken). Nothing is installed system-wide.

Linux note: release builds are compiled for **Python 3.12** and only run on that version. The installer checks and tells you how to get it (`sudo apt install python3.12 python3.12-venv`, or `uv python install 3.12`).

Commands (Linux, or Windows through the shortcut): `prosper` starts and opens the browser, `prosper stop`, `prosper status`, `prosper logs`, `prosper open`.

## 2. Activate

A freshly installed Prosper does nothing until you activate it. The browser opens on the setup page. Enter the PIN from your purchase email.

- One PIN works on as many machines as its plan includes. To move it, deactivate on the old machine first.
- A paid term is 30 days (monthly) or 365 days (yearly, ten months' price). After the term ends there is a 3-day grace period, then Prosper stops building until you renew.
- To renew, open the buy page, enter your PIN under "Renewing?", and pay. The same PIN is extended; you do not get a new one.
- You get a reminder email 5 days before the end.
- Command line: `prosper activate --pin XXXX-XXXX-XXXX`.

Lost your PIN? Search your mailbox for "Prosper License PIN", or email prosper@omucloud.co from the address you bought with.

## 3. Add an AI key

Prosper needs at least one AI provider key. Paste it on the setup page, or add it later under Settings. You can add several; Prosper falls back to the next one when a provider is slow, out of balance or rate limited.

- Any provider that speaks the OpenAI or Anthropic protocol works through **Custom provider**: base URL, key, model name, protocol.
- A paid key is the biggest speed and reliability lever (see section 6). Free keys work, but slowly and with rate limits.
- Your key is stored on your machine only.

## 4. Build a game

1. Open Prosper and describe the game: a title and a description of at least 50 characters. Say the genre, what the player does, how they win or lose, and the engine if you care (2D uses Phaser; 3D uses three.js).
2. Start the build. You can watch each stage live.
3. When it finishes, play the game in the browser or download the project folder.

The same thing through the Conductor API, for scripts:

```bash
curl -s -X POST http://localhost:8000/api/conductor/start \
  -H "Content-Type: application/json" \
  -d '{"title":"Coin Hopper","description":"A compact platformer where a frog jumps between platforms, collects coins and avoids hazards, with a score, three lives, a main menu and a game-over screen.","platform":"phaser+js","genre":"platformer"}'
```

The reply contains a `job_id` (the same as `project_id`) and the per-system plan. Poll the job until it is done, then download it. See [run-documentation.md](run-documentation.md) for the full API, monitoring and where the output lands.

Tips for better results:
- One clear core loop beats a long feature list.
- Name the controls (arrow keys, mouse, touch) so the play check can drive the game.
- Start with a small spec. Add features in a second build once the first one plays.

## 5. What happens during a build

The Conductor runs these stages in order. You can watch them in the build view.

1. **Brief check.** The description is checked for gaps and contradictions, and (when enabled) an image brief is read, so the build starts from a clear spec.
2. **Spec and plan.** The brief becomes a structured game spec. It is split into units (movement, enemies, HUD, levels, and so on) with the order they depend on.
3. **Build the units.** Each unit is written by the AI model. Units that do not depend on each other are built in parallel.
4. **Review.** Every unit is verified before it is accepted. A unit that fails is rewritten, up to 12 rounds.
5. **Integration.** The accepted units are joined into one game that has to start from its entry file. This is the stage most failed builds die in.
6. **Play gate.** A headless browser opens the game and checks that it boots, renders, reacts to input and has no console errors.
7. **Repair.** If the gate fails, the repair agent reads the error, patches the game and the gate runs again.
8. **Look check (optional, on by default where enabled).** A vision model looks at screenshots for blank screens, overlapping text and similar problems.
9. **Package.** The finished game is saved in your project folder, ready to play or download.

"Plays" means the play gate passed. It does not mean the game is good or finished to your taste; expect to iterate.

## 6. How long a build takes

One build is about 80 AI calls and roughly 400,000 tokens. Time is set mostly by how fast your key answers, so it depends on the key:

| Your key | Typical build time |
|---|---|
| Fast paid key (DeepSeek-V4.1-Flash class) | about 30 to 70 minutes for a small 2D game; median about 100 minutes for 2D and about 135 minutes for 3D across the launch benchmark, including repairs |
| Slow paid or shared key | 2 to 4 hours |
| Free keys (rate limited) | 2 to 4 hours for 2D, 3 to 11 hours for 3D in testing |

Builds started together share your key's rate limit, so running 5 at once is slower per game than running 1. Repairs add time: only a minority of builds pass with no repair at all.

You pay your provider for tokens: about 0.4 million per game, so multiply by your provider's price per million tokens. Judge, vision and repair calls use extra tokens that are not counted in that figure.

## 7. How reliable it is

From the launch benchmark ([BENCHMARK-launch.md](BENCHMARK-launch.md)), counting builds that finished:

| | Passed the play gate |
|---|---|
| Phaser 2D | about 70% (50 of 70 across the swarm; 13 of 19 in the final 50-spec run) |
| three.js 3D | about 65% (13 of 19), still being improved |

What this means in practice:
- A pass is a game that starts and responds. About half of the passing games in the visual check also looked clean.
- Failures are usually integration (the parts do not join). Run it again with a simpler or clearer spec.
- Quality depends on the model behind your key. Stronger models pass more often and need fewer repairs.

(Per-model figures belong here once the run behind them is documented; see the notes in the project log.)

## 8. Where your files are

- Games and projects: your Prosper data folder, under the workspace for each project (the build view shows the exact path).
- Settings and keys: stored locally, never uploaded.
- Logs: `prosper logs`, or `setup.log` for the first run.
- Sharing your builds to help train Prosper's models is optional and off until you agree. Your keys, PIN and emails are never included.

## 9. Troubleshooting

| Problem | What to do |
|---|---|
| "Built for Python 3.12" (Linux) | Install Python 3.12 and run the installer again |
| Browser did not open | Run `prosper open`, or visit `http://localhost:8000` |
| Port 8000 busy | Prosper picks the next free port; `prosper status` shows it |
| "PIN not found" | Check the PIN for typos (letters and numbers, no O or 0 confusion), use the one from the email |
| "All seats in use" | Deactivate another machine, or contact support |
| Builds are very slow | Add a faster paid key, or add a second provider as a fallback |
| A build fails at integration | Re-run with a smaller, clearer spec |
| Blank page after upgrading | Close Prosper fully and start it again |

## 10. Support

Email prosper@omucloud.co from the address you bought with. Include `prosper logs` output and your system.
