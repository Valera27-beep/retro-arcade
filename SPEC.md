# Retro Arcade specification

## Purpose and constraints
A lightweight offline arcade collection for a school cabinet running Raspberry Pi OS on Linux ARM64. Use Python and Pygame, minimal dependencies, simple maintainable architecture, fullscreen support, USB arcade controllers and keyboard input. Target 60 FPS with lightweight rendering; performance and hardware support must be measured on the cabinet.

## Games
- **Retro Racers:** top-down arcade racing against AI in single-player.
- **Tron Arena:** grid-based light-cycle survival against AI in single-player.
- Both games have Easy, Medium and Hard difficulty. Local two-player is optional.
- Game rules, assets, AI and detailed controls will be designed and implemented in later phases.

## Phase 1
Initialize Git; provide a shared 60 FPS loop, scene management, shared keyboard/controller input, and a main menu for game, difficulty and mode selection. Provide a placeholder for each game and navigation back to the menu. Add this specification, progress notes, dependencies and a launch script; test the shell and commit it. Do not implement game mechanics.

## Controls and operation
Up/down selects a menu row; left/right changes its value; Enter or Space selects; Escape returns or exits from the main menu. WASD also navigates. Joystick axes 0/1 and hats navigate, button 1 (index 0) selects and button 2 (index 1) returns. USB encoders that present keyboard keys use the keyboard mapping. F11 toggles fullscreen; `./run.sh --fullscreen` starts fullscreen. The mode menu exposes single-player only until another mode exists.

## Installation
On Raspberry Pi OS, install Python 3, venv and the SDL dependencies required by pygame-ce as appropriate for the system. Create a virtual environment with `python3 -m venv .venv`, then run `.venv/bin/pip install -r requirements.txt` and `./run.sh`. No network is needed after dependencies are installed.
