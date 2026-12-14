# Progress

## Phase 1 complete (`3b71d26`)
- Created a Pygame shell with a shared loop, menu and placeholders for Retro Racers and Tron Arena.
- Added Easy, Medium and Hard selections and single-player mode. Returning to the menu keeps the current selections.
- Added keyboard, joystick axis/hat/button input, controller hotplug handling, fullscreen toggle, and a launch script.
- Added requirements and a project specification.

## Phase 2 complete — Tron Arena (`2749e7b`)
- Replaced the Tron Arena placeholder with a first-to-three match against one AI. Added countdowns, simultaneous movement and collisions, round and match results, pause, restart and menu return.
- Implemented the grid and AI in `tron.py`. Easy avoids immediate obstacles, Medium evaluates nearby options and Hard adds a flood fill bounded to 128 cells per candidate.
- Added the match timer, controls and Pygame graphics in `tron_scene.py`. Cyan and orange trails remain visible until the next round. No external assets are needed.
- Connected the scene to the existing menu and loop. Each movement tick takes 100 ms of game time, independent of rendering. The AI runs only on movement ticks.

## Phase 3 complete — Retro Racers
- Replaced the racing placeholder with one closed circuit, four cars, a three-second countdown, three laps and timed final standings.
- Added `racers.py` for vehicle motion, grass slowdown, collisions, ordered checkpoints, lap counting and waypoint AI. All cars follow the same rules in 10 ms steps. An AI car that stalls returns to its last valid checkpoint.
- Added `racers_scene.py` for the circuit, car sprites, gate markers, HUD, pause, restart and results. The remaining cars finish at accelerated simulation speed after the player crosses the line.
- Extended shared input with held keys, diagonal hat input and proportional steering and throttle. The menu and Tron Arena still use one-shot actions.

## Local Two Players mode — Tron Arena
- Added a first-to-three match between two riders on the same cabinet. Player 1 uses the arrow keys or controller 1. Player 2 uses WASD or controller 2.
- Tron Arena offers Single Player and Two Players. The menu shows difficulty for matches against AI and for Retro Racers.

## Verification
- Run `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m unittest discover -s tests -v` from the repository root.
- All 35 tests pass with Two Players enabled. The suite covers opening the mode from the menu, independent keyboard and simulated controller turns, and a complete match and restart.
- The Phase 3 baseline passed all 31 tests, including the Tron Arena suite, racing physics, checkpoints, standings, AI recovery, controls, pause, restart and frame-rate independence.
- In 36 simulated full races (12 per difficulty), all 108 AI entries completed three laps without needing recovery. The AI also finished in 54 scenarios with the player parked on different racing lines.
- A headless run with the real Pygame clock and synthetic keyboard and joystick events completed a Medium race, displayed final standings, restarted, returned to the menu, played a Tron Arena round and verified the score. It also exercised pause, resume and fullscreen switching on SDL's dummy display.

## Decisions
- pygame-ce provides the `pygame` API as the only third-party dependency.
- The menu, Tron Arena and Retro Racers share the same loop and input mappings.
- A fixed 960×540 canvas scales to the display with black bars when needed. The loop is capped at 60 FPS.

## Known issues and limits
- Physical USB controllers, Raspberry Pi OS ARM64, fullscreen display behavior and actual frame rate have not been verified on cabinet hardware. Controller mappings vary by device; only the mappings in SPEC.md are supported.
- Fullscreen is keyboard-toggleable; no controller-only fullscreen shortcut is provided.

## Next steps
- Test real controller mappings, fullscreen and performance on the target Raspberry Pi cabinet.
