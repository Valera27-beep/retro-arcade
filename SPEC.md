# Retro Arcade specification

## Purpose and constraints
A lightweight offline arcade collection for a school cabinet running Raspberry Pi OS on Linux ARM64. Use Python and Pygame, minimal dependencies, simple maintainable architecture, fullscreen support, USB arcade controllers and keyboard input. Target 60 FPS with lightweight rendering; performance and hardware support must be measured on the cabinet.

## Games
- **Retro Racers** is a placeholder for a top-down race against AI.
- **Tron Arena** is a playable single-player light-cycle game against AI.
- The menu offers Easy, Medium and Hard difficulty. Only single-player mode is available.

## Phase 1
The arcade shell supplies a shared loop capped at 60 FPS, scene management, keyboard and controller input, and a menu for game, difficulty and mode selection. Scenes draw on a 960×540 canvas scaled to fit the display. Returning to the menu preserves the selections.

## Phase 2 — Tron Arena
The cyan player and orange AI start on opposite sides of a 65×29 grid. After a three-second countdown, both move one cell every 100 ms. The latest legal direction applies on the next tick. A rider cannot reverse its last move, even with multiple inputs in one tick. Both leave permanent trails until the round ends.

Moves resolve simultaneously. Touching a wall or either trail, including a rider's previous head position, loses the round. If both crash on the same tick, enter the same cell or swap cells, the round is a draw. The sole survivor earns one point. A draw earns neither side a point. The result appears for 1.5 seconds before the next countdown. The match ends when either rider wins three rounds.

The AI uses the same movement rules and chooses once per simulation tick.

- **Easy** avoids immediate obstacles and occasionally takes a random safe turn without checking for traps.
- **Medium** checks nearby exits, obstacles up to five cells beyond each candidate move and the risk of a head-on collision.
- **Hard** also uses a flood fill capped at 128 reachable cells per candidate to favor open space over enclosed pockets.

Pygame draws the dark grid, trails, riders, score, difficulty and results without external graphics. The simulation runs independently of the rendering frame rate.

## Controls and operation
Use up/down to select a menu row and left/right to change its value. Enter or Space selects. Escape returns or exits from the main menu. WASD also navigates. Joystick axes 0/1 and hats navigate, button 1 (index 0) selects and button 2 (index 1) returns. USB encoders that present keyboard keys use the keyboard mapping. F11 toggles fullscreen. Use `./run.sh --fullscreen` to start fullscreen.

| Tron Arena action | Keyboard | Joystick |
| --- | --- | --- |
| Steer during the countdown or play | Arrows or WASD | Axes 0/1 or hat |
| Pause or confirm a choice | Enter or Space | Button 1 |
| Choose Resume or Restart Match while paused | Up/down or W/S | Vertical axis or hat |
| Start a new match after the result | Enter or Space | Button 1 |
| Return to the main menu at any time | Escape | Button 2 |

Pausing freezes movement and timers. Restarting clears both scores and trails and begins a fresh countdown at the selected difficulty.

## Installation
On Raspberry Pi OS, install Python 3, venv and the SDL dependencies required by pygame-ce as appropriate for the system. Create a virtual environment with `python3 -m venv .venv`, then run `.venv/bin/pip install -r requirements.txt` and `./run.sh`. No network is needed after dependencies are installed.
