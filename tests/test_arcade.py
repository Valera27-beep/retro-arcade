import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from main import App, Input, Menu, Placeholder
from tron_scene import COUNTDOWN_MS, STEP_MS, TronArena


class ArcadeTests(unittest.TestCase):
    def setUp(self):
        pygame.init()

    def tearDown(self):
        pygame.quit()

    def test_both_games_and_selections_survive_return(self):
        menu = Menu()
        app = SimpleNamespace(menu=menu, scene=menu, running=True)
        menu.handle("right", app)  # Tron Arena
        menu.handle("down", app)
        menu.handle("right", app)  # Hard
        menu.handle("down", app)
        menu.handle("down", app)
        menu.handle("select", app)
        self.assertIsInstance(app.scene, TronArena)
        self.assertEqual((app.scene.game, app.scene.difficulty, app.scene.mode),
                         ("Tron Arena", "Hard", "Single Player"))
        app.scene.handle("back", app)
        self.assertIs(app.scene, menu)
        menu.row = 0
        menu.handle("left", app)
        menu.row = 3
        menu.handle("select", app)
        self.assertIsInstance(app.scene, Placeholder)
        self.assertEqual(app.scene.game, "Retro Racers")
        self.assertEqual(app.scene.difficulty, "Hard")

    def test_keyboard_and_controller_input(self):
        inputs = Input()
        events = [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP),
                  pygame.event.Event(pygame.JOYBUTTONDOWN, button=0, instance_id=1),
                  pygame.event.Event(pygame.JOYHATMOTION, hat=0, value=(-1, 0), instance_id=1),
                  pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.9, instance_id=1),
                  pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0.95, instance_id=1),
                  pygame.event.Event(pygame.JOYBUTTONDOWN, button=1, instance_id=1)]
        self.assertEqual(inputs.actions(events), ["up", "select", "left", "down", "back"])
        self.assertEqual(inputs.actions([pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=0, instance_id=1),
                                         pygame.event.Event(pygame.JOYAXISMOTION, axis=1, value=-1, instance_id=1)]), ["up"])

    def test_loop_runs_draws_and_quits(self):
        app = App()
        pygame.event.post(pygame.event.Event(pygame.QUIT))
        app.run()
        self.assertFalse(app.running)

    def test_tron_through_shared_loop_with_keyboard_and_joystick(self):
        app = App()

        def key(code):
            return pygame.event.Event(pygame.KEYDOWN, key=code)

        def button(index):
            return pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=1, button=index)

        def frames():
            yield 0, [key(pygame.K_d), key(pygame.K_w), button(0)]
            game = app.scene
            self.assertIsInstance(game, TronArena)
            self.assertEqual(app.canvas.get_size(), (960, 540))
            yield COUNTDOWN_MS, []
            yield STEP_MS, [pygame.event.Event(pygame.JOYHATMOTION, instance_id=1, hat=0, value=(0, 1))]
            self.assertEqual(game.round.player.direction, "up")
            yield STEP_MS, [pygame.event.Event(pygame.JOYAXISMOTION, instance_id=1, axis=0, value=-1)]
            self.assertEqual(game.round.player.direction, "left")
            yield 0, [button(0)]
            self.assertTrue(game.paused)
            yield 0, [key(pygame.K_s), key(pygame.K_SPACE)]
            self.assertEqual(game.phase, "countdown")
            self.assertFalse(game.paused)
            yield 0, [button(1)]
            self.assertIs(app.scene, app.menu)
            self.assertEqual(app.menu.values, [1, 1, 0])
            yield 0, [key(pygame.K_ESCAPE)]

        # Drive real SDL events and rendering without waiting for wall-clock time.
        script = frames()

        def tick(fps):
            self.assertEqual(fps, 60)
            elapsed, events = next(script)
            for event in events:
                pygame.event.post(event)
            return elapsed

        app.clock = SimpleNamespace(tick=tick)
        app.run()
        self.assertFalse(app.running)


if __name__ == "__main__":
    unittest.main()
