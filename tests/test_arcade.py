import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from main import App, Input, Menu
from racers import COUNTDOWN_MS as RACE_COUNTDOWN_MS
from racers_scene import RetroRacers
from tron_scene import COUNTDOWN_MS, STEP_MS, TronArena


class ArcadeTests(unittest.TestCase):
    def setUp(self):
        pygame.init()

    def tearDown(self):
        pygame.quit()

    def test_both_games_and_selections_survive_return(self):
        menu = Menu()
        app = SimpleNamespace(menu=menu, scene=menu, running=True, input=Input())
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
        self.assertIsInstance(app.scene, RetroRacers)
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

    def test_driving_keeps_independent_keys_and_handles_release(self):
        controls = Input()
        controls.actions([pygame.event.Event(pygame.KEYDOWN, key=k)
                          for k in (pygame.K_UP, pygame.K_w, pygame.K_a)])
        self.assertEqual(controls.drive(), (1, -1))
        controls.actions([pygame.event.Event(pygame.KEYUP, key=pygame.K_UP)])
        self.assertEqual(controls.drive(), (1, -1))
        controls.actions([pygame.event.Event(pygame.KEYUP, key=pygame.K_w),
                          pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s)])
        self.assertEqual(controls.drive(), (-1, -1))
        controls.actions([pygame.event.Event(pygame.WINDOWFOCUSLOST)])
        self.assertEqual(controls.drive(), (0, 0))

    def test_analog_driving_hat_neutral_and_unplug(self):
        controls = Input()
        events = [pygame.event.Event(pygame.JOYAXISMOTION, instance_id=1, axis=i, value=v)
                  for i, v in enumerate((0.35, -0.8))]
        self.assertEqual(controls.actions(events), ["up"])
        self.assertEqual(controls.drive(), (0.8, 0.35))
        controls.actions([pygame.event.Event(pygame.JOYAXISMOTION, instance_id=1, axis=0, value=0.05)])
        self.assertEqual(controls.drive(), (0.8, 0))
        controls.actions([pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=1)])
        self.assertEqual(controls.drive(), (0, 0))
        for value in ((-1, 1), (1, -1), (0, 0)):
            controls.actions([pygame.event.Event(pygame.JOYHATMOTION, instance_id=2, hat=0, value=value)])
            self.assertEqual(controls.drive(), (value[1], value[0]))

    def test_race_pause_resume_restart_and_return(self):
        app = App()
        app.menu.row = 3
        app.menu.handle("select", app)
        game = app.scene
        game.update(800)
        game.handle("select", app)
        game.update(5000)
        self.assertEqual(game.race.countdown_ms, RACE_COUNTDOWN_MS - 800)
        game.handle("select", app)
        app.input.actions([pygame.event.Event(pygame.KEYDOWN, key=pygame.K_w)])
        game.update(RACE_COUNTDOWN_MS - 800 + 1500)
        self.assertGreater(game.race.player.passed, 0)
        game.handle("select", app)
        positions = [c.pos.copy() for c in game.race.cars]
        game.update(5000)
        self.assertEqual(game.race.elapsed_ms, 1500)
        self.assertEqual([c.pos for c in game.race.cars], positions)
        game.handle("down", app)
        game.handle("select", app)
        self.assertFalse(game.paused)
        self.assertEqual(game.race.elapsed_ms, 0)
        self.assertEqual(game.race.countdown_ms, RACE_COUNTDOWN_MS)
        self.assertTrue(all(c.passed == 0 and c.speed == 0 for c in game.race.cars))
        game.handle("back", app)
        self.assertIs(app.scene, app.menu)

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
