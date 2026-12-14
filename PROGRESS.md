# Progress

## Phase 1 complete (`3b71d26`)
- Created a Pygame shell with a shared loop, menu and placeholders for Retro Racers and Tron Arena.
- Added Easy, Medium and Hard selections and single-player mode. Returning to the menu keeps the current selections.
- Added keyboard, joystick axis/hat/button input, controller hotplug handling, fullscreen toggle, and a launch script.
- Added requirements and a project specification.

## Phase 2 complete — Tron Arena
- Replaced the Tron Arena placeholder with a first-to-three match against one AI. Added countdowns, simultaneous movement and collisions, round and match results, pause, restart and menu return.
- Implemented the grid and AI in `tron.py`. Easy avoids immediate obstacles, Medium evaluates nearby options and Hard adds a flood fill bounded to 128 cells per candidate.
- Added the match timer, controls and Pygame graphics in `tron_scene.py`. Cyan and orange trails remain visible until the next round. No external assets are needed.
- Connected the scene to the existing menu and loop. Each movement tick takes 100 ms of game time, independent of rendering. The AI runs only on movement ticks.

## Verification
- Run `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m unittest discover -s tests -v` from the repository root.
- All 18 tests passed, including movement, reversals, walls, trails, simultaneous collisions, AI choices, scoring, timing, pause, reset and shared-loop input.
- A separate headless run used the real Pygame clock, keyboard and simulated joystick events. It completed a Hard match, exercised pause, resume, rematch and fullscreen scaling, returned to the menu with selections intact and opened the Retro Racers placeholder.

## Decisions
- pygame-ce provides the `pygame` API as the only third-party dependency.
- The menu, Tron Arena and Retro Racers placeholder share the same loop and input mappings.
- A fixed 960×540 canvas scales to the display with black bars when needed. The loop is capped at 60 FPS.
- Only single-player is offered because two-player is optional and is not implemented.

## Known issues and limits
- Retro Racers remains a placeholder.
- Physical USB controllers, Raspberry Pi OS ARM64, fullscreen display behavior and actual frame rate have not been verified on cabinet hardware. Controller mappings vary by device; only the mappings in SPEC.md are supported.
- Fullscreen is keyboard-toggleable; no controller-only fullscreen shortcut is provided.

## Next steps
- Design and implement Retro Racers and its AI/difficulty levels.
- Test real controller mappings, fullscreen and performance on the target Raspberry Pi cabinet.
- Consider local two-player support if needed.
