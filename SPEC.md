# Retro Arcade specification

## Purpose and constraints
A lightweight offline arcade collection for a school cabinet running Raspberry Pi OS on Linux ARM64. Use Python and Pygame, minimal dependencies, simple maintainable architecture, fullscreen support, USB arcade controllers and keyboard input. Target 60 FPS with lightweight rendering; performance and hardware support must be measured on the cabinet.

## Games
- **Retro Racers** is a solo three-lap top-down race against three AI cars.
- **Tron Arena** is a light-cycle game with **Single Player** against AI and **Two Players** on the same cabinet.
- The menu shows Easy, Medium and Hard difficulty for races and solo Tron matches.

## Phase 1
The arcade shell supplies a shared loop capped at 60 FPS, scene management, keyboard and controller input, and a menu for game, difficulty and mode selection. Scenes draw on a 960×540 canvas scaled to fit the display. Returning to the menu preserves the selections.

## Phase 2 — Tron Arena
The cyan and orange riders start on opposite sides of a 65×29 grid. The orange rider is controlled by the AI in Single Player and by the second player in Two Players. After a three-second countdown, both move one cell every 100 ms. Each rider's latest legal direction applies on the next tick. A rider cannot reverse its last move, even with multiple inputs in one tick. Both leave permanent trails until the round ends.

Moves resolve simultaneously. Touching a wall or either trail, including a rider's previous head position, loses the round. If both crash on the same tick, enter the same cell or swap cells, the round is a draw. The sole survivor earns one point. A draw earns neither side a point. The result appears for 1.5 seconds before the next countdown. The match ends when either rider wins three rounds.

The AI uses the same movement rules and chooses once per simulation tick.

- **Easy** avoids immediate obstacles and occasionally takes a random safe turn without checking for traps.
- **Medium** checks nearby exits, obstacles up to five cells beyond each candidate move and the risk of a head-on collision.
- **Hard** also uses a flood fill capped at 128 reachable cells per candidate to favor open space over enclosed pockets.

Pygame draws the dark grid, trails, riders, score and results without external graphics. The simulation runs independently of the rendering frame rate.

## Phase 3 — Retro Racers
The cyan car races red, gold and violet opponents around one closed circuit. The full track fits on the 960×540 canvas. Pygame draws the road, surroundings and car sprites at scene creation. The HUD shows position, lap, speed and elapsed time.

The three-second countdown holds all cars on the grid. The race clock starts when the lights go out. Cars accelerate, coast under friction, brake and steer in fixed 10 ms simulation steps. Grass slows a car to a lower top speed. Contact separates the cars and reduces speed on impact.

The first crossing of the checkered line starts lap one. Each lap requires all 19 intermediate gates in order and a forward crossing of the finish line. The cyan arrows mark the next gate and the required direction. A missed gate must be crossed correctly before progress resumes. Crossing backwards, passing outside the road or cutting straight to the finish earns no credit.

All cars use the same driving and gate rules. The AI follows waypoints and looks ahead into turns. Easy cars run slower and steer less precisely. Medium balances speed and accuracy. Hard cars run faster and follow their lines more closely. An AI car that goes 3.5 seconds without progress returns to its last validated gate or its grid slot before the first crossing.

Finishers rank by time. Remaining cars rank by gates passed and then distance to the next gate. Finished cars leave the track. After the player completes three laps, the remaining cars run at eight times normal simulation speed until all four have recorded a finish time. The final standings show those race times.

## Controls and operation
Use up/down to select a menu row and left/right to change its value. Enter or Space selects. Escape returns or exits from the main menu. WASD also navigates. Joystick axes 0/1 and hats navigate, button 1 (index 0) selects and button 2 (index 1) returns. USB encoders that present keyboard keys use the keyboard mapping. F11 toggles fullscreen. Use `./run.sh --fullscreen` to start fullscreen.

| Tron Arena action | Keyboard | Joystick |
| --- | --- | --- |
| Steer in Single Player | Arrows or WASD | Axes 0/1 or hat |
| Steer player 1 in Two Players | Arrows | Controller 1 axes 0/1 or hat |
| Steer player 2 in Two Players | WASD | Controller 2 axes 0/1 or hat |
| Pause or confirm a choice | Enter or Space | Button 1 |
| Choose Resume or Restart Match while paused | Up/down or W/S | Vertical axis or hat |
| Start a new match after the result | Enter or Space | Button 1 |
| Return to the main menu at any time | Escape | Button 2 |

Pausing freezes movement and timers. Restarting clears both scores and trails and begins a fresh countdown with the same match settings.

| Retro Racers action | Keyboard | Joystick |
| --- | --- | --- |
| Accelerate | Up or W | Stick or hat up |
| Brake | Down or S | Stick or hat down |
| Steer | Left/right or A/D | Stick or hat left/right |
| Pause or confirm a choice | Enter or Space | Button 1 |
| Choose Resume or Restart Race while paused | Up/down or W/S | Vertical axis or hat |
| Start again from the final standings | Enter or Space | Button 1 |
| Return to the main menu | Escape | Button 2 |

Hold steering and acceleration together. The stick supports partial steering and throttle. Pausing freezes the countdown and race clock. Restarting puts all four cars back on the grid at the selected difficulty.

## Installation
On Raspberry Pi OS, install Python 3, venv and the SDL dependencies required by pygame-ce as appropriate for the system. Create a virtual environment with `python3 -m venv .venv`, then run `.venv/bin/pip install -r requirements.txt` and `./run.sh`. No network is needed after dependencies are installed.
