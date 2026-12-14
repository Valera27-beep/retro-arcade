# Retro Arcade

Retro Arcade is an offline Python and Pygame collection for a school arcade cabinet. Solo play offers Easy, Medium, and Hard difficulty. Tron Arena also supports two local players.

- **Retro Racers** puts you on a three-lap circuit against three computer-controlled cars. Follow the cyan checkpoint arrows and cross each checkpoint in order to complete a lap.
- **Tron Arena** is a light-cycle match against the computer or a second player. Avoid the walls and both trails. The first rider to win three rounds wins the match.

## Install and run

Use Python 3.10 or later with `venv`. On Raspberry Pi OS or another Debian-based system, install `git`, `python3`, and `python3-venv` if they are missing. Run the game from a desktop session so Pygame can open a window.

```sh
git clone https://github.com/Valera27-beep/retro-arcade.git
cd retro-arcade
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./run.sh
```

Use `./run.sh --fullscreen` to start in fullscreen. The games run offline after installation.

## Controls

In the main menu, move up or down to highlight a row, then move left or right to change its value. To play together, select **Tron Arena** and set **MODE** to **Two Players**. Highlight **START** and press the select button to play.

| Action | Keyboard | USB joystick |
| --- | --- | --- |
| Navigate or turn in Tron Arena solo | Arrow keys or WASD | Stick or directional pad |
| Steer player 1 in Tron Arena | Arrow keys | First controller |
| Steer player 2 in Tron Arena | WASD | Second controller |
| Accelerate, brake, or steer in Retro Racers | Up/W, Down/S, Left/A or Right/D | Stick or directional pad |
| Select, pause, or confirm | Enter or Space | Button 1 (index 0) |
| Return to the menu or quit from the menu | Esc | Button 2 (index 1) |
| Toggle fullscreen | F11 | |

In Retro Racers, hold acceleration and steering together. In either game, you can resume or restart from the pause menu. USB arcade encoders that send keystrokes use the keyboard bindings. Joystick devices use axes 0 and 1 or a directional pad reported as a hat. Physical controller mappings, fullscreen behavior, and frame rate on the target Raspberry Pi cabinet still need hardware verification.

## Run the tests

```sh
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m unittest discover -s tests -v
```

The tests cover the menu, keyboard and simulated controller input, and gameplay rules for both games. For detailed game rules and implementation decisions, see the [specification](SPEC.md) and [development notes](PROGRESS.md).
