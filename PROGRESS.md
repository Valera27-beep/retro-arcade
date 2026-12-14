# Progress

## Completed: Phase 1
- Created a Pygame shell with a shared loop, menu and placeholders for Retro Racers and Tron Arena.
- Added Easy, Medium and Hard selections and single-player mode; selections appear in placeholders and are retained on return.
- Added keyboard, joystick axis/hat/button input, controller hotplug handling, fullscreen toggle, and a launch script.
- Added requirements and a project specification.

## Decisions
- pygame-ce provides the `pygame` API as the only third-party dependency.
- A small menu and placeholder class share one loop; game scenes can replace placeholders later.
- A fixed 960×540 canvas scales to the display with black bars when needed. The loop is capped at 60 FPS.
- Only single-player is offered because two-player is optional and is not implemented.

## Known issues and limits
- No game mechanics or AI are implemented yet.
- Physical USB controllers, Raspberry Pi OS ARM64, fullscreen display behavior and actual frame rate have not been verified on cabinet hardware. Controller mappings vary by device; only the mappings in SPEC.md are supported.
- Fullscreen is keyboard-toggleable; no controller-only fullscreen shortcut is provided.

## Next steps
- Design and implement Retro Racers and its AI/difficulty levels.
- Design and implement Tron Arena and its AI/difficulty levels.
- Test real controller mappings, fullscreen and performance on the target Raspberry Pi cabinet.
- Consider local two-player support if needed.
