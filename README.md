# Retro Arcade

Four Pygame games for a school arcade cabinet. The games run offline and support a keyboard or USB joystick.

- **Retro Racers.** Race three other cars over three laps. Follow the cyan arrows through each checkpoint in order.
- **Tron Arena.** Keep clear of the walls and both riders' trails. First to three round wins takes the match.
- **Chess.** Play White against the computer or share the board. Select a piece to see its legal moves.
- **Zombie Hex.** Pick a spell and survive five waves in the graveyard. Grab pickups as you go.

Retro Racers, solo Tron Arena and Zombie Hex offer Easy, Medium and Hard difficulty. Tron Arena and Chess support two local players.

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

In the menu, use up and down to pick a row and left and right to change it. Select **Play** to start. You can also click a game, its settings and the Play button. For a local match, choose Chess or Tron Arena and set **Mode** to **Two Players**. Chess defaults to **Vs CPU**.

The on-screen keyboard below the menu and games lights up as you press keys. Press **F10** to hide or show it, or click **Hide** to close it.

Press **F4** to switch themes. In the menu and Chess, you can also click the theme button or use controller **Button 4**. Press **M** or click the menu's sound button to mute all four games. The arcade remembers your sound, theme and chess piece settings.

| Action | Keyboard | USB joystick |
| --- | --- | --- |
| Navigate or turn in Tron Arena solo | Arrow keys or WASD | Stick or directional pad |
| Steer player 1 in Tron Arena | Arrow keys | First controller |
| Steer player 2 in Tron Arena | WASD | Second controller |
| Accelerate, brake, or steer in Retro Racers | Up/W, Down/S, Left/A or Right/D | Stick or directional pad |
| Move the Chess cursor | Arrow keys or WASD | Stick or directional pad |
| Cycle Chess piece styles | F2 | Button 3 (index 2) |
| Select, pause, or confirm | Enter or Space | Button 1 (index 0) |
| Return to the menu or quit from the menu | Esc | Button 2 (index 1) |
| Mute or unmute | M | |
| Toggle fullscreen | F11 | |

In Retro Racers, hold acceleration and steering together. Retro Racers and Tron Arena let you resume or restart from the pause menu. In Chess, select a piece, then its destination. You can also click squares and promotion options. Pick **Classic**, **Modern**, or **Letters** in the Chess panel to change the pieces at any time. At the final result, confirm to play again.

USB arcade encoders that send keystrokes use the keyboard bindings. Joystick devices use axes 0 and 1 or a directional pad reported as a hat. Physical controller mappings, fullscreen behavior, and frame rate on the target Raspberry Pi cabinet still need hardware verification.

### Play Zombie Hex

Select **Zombie Hex** and a difficulty, then select **Play**. Pick a weapon with left/right and Enter or click its card. You can switch weapons during play.

| Action | Keyboard or mouse | USB joystick |
| --- | --- | --- |
| Move | WASD or arrows | Stick or directional pad |
| Fire at the nearest zombie | Hold Space | Hold button 1 |
| Aim and fire manually | Aim with the mouse and hold left click | |
| Switch weapon | 1–3 or Tab | Button 3 |
| Pause or resume | Enter | Button 4, or button 1 to select Resume |
| Return to the main menu | Esc | Button 2 |

**Ember Wand** fires rapidly. **Frost Fan** spreads five bolts that slow zombies. **Void Bow** fires a powerful arrow that pierces zombies in a line. Walk over a pickup to use it immediately. Lightning doubles your firing rate, a snowflake freezes the horde, a shield blocks contact damage, and a heart restores one health point. Press Enter or button 1 at the result screen to choose a weapon for a new run.

## Run the tests

```sh
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy .venv/bin/python -m unittest discover -s tests -v
```

The tests cover the menu, keyboard and simulated controller input, and gameplay rules. For detailed game rules and implementation decisions, see the [specification](SPEC.md) and [development notes](PROGRESS.md).
