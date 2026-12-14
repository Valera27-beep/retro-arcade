import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from main import App, Input, Menu
from racers import COUNTDOWN_MS as RACE_COUNTDOWN_MS
from racers_scene import RetroRacers
from tron_scene import COUNTDOWN_MS, STEP_MS, TWO_PLAYERS, TronArena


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
        menu.handle("down", app)
        menu.handle("down", app)
        self.assertEqual(menu.row, 3)  # Retro Racers has no mode row.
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

    def test_localized_wasd_sends_player_two_turns(self):
        controls = Input()
        keys = (
            (ord("ц"), pygame.KSCAN_W, "p2_up"),
            (pygame.K_UNKNOWN, pygame.KSCAN_A, "p2_left"),
            (ord("ы"), pygame.KSCAN_S, "p2_down"),
            (pygame.K_UNKNOWN, pygame.KSCAN_D, "p2_right"),
        )
        for keycode, scancode, direction in keys:
            with self.subTest(scancode=scancode):
                event = pygame.event.Event(pygame.KEYDOWN, key=keycode, scancode=scancode)
                self.assertEqual(controls.actions([event], two_player=True), [direction])

    def test_driving_releases_a_localized_key(self):
        controls = Input()
        press = pygame.event.Event(pygame.KEYDOWN, key=ord("ц"), scancode=pygame.KSCAN_W)
        release = pygame.event.Event(pygame.KEYUP, key=pygame.K_UNKNOWN, scancode=pygame.KSCAN_W)
        controls.actions([press])
        self.assertEqual(controls.drive(), (1, 0))
        controls.actions([release])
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

    def test_second_controller_keeps_its_player_when_first_unplugs(self):
        controls = Input()
        controls.joysticks.update({5: object(), 12: object(), 20: object()})
        controls.fill_joystick_slots()

        def left(device):
            return pygame.event.Event(pygame.JOYHATMOTION, instance_id=device, hat=0, value=(-1, 0))

        self.assertEqual(controls.actions([left(20)], two_player=True), [])
        unplug = pygame.event.Event(pygame.JOYDEVICEREMOVED, instance_id=5)
        self.assertEqual(controls.actions([unplug, left(12)], two_player=True), ["p2_left"])
        self.assertEqual(controls.joystick_slots, [20, 12])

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

    def test_two_player_tron_through_menu_with_keyboard_and_two_controllers(self):
        app = App()
        app.input.joysticks.update({5: object(), 12: object()})
        app.input.fill_joystick_slots()

        def key(code, **attributes):
            return pygame.event.Event(pygame.KEYDOWN, key=code, **attributes)

        def frames():
            # Start and queue keyboard turns for both players in the same frame.
            events = [key(code) for code in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_DOWN, pygame.K_RIGHT,
                                              pygame.K_DOWN, pygame.K_RETURN, pygame.K_UP)]
            events.append(key(pygame.K_UNKNOWN, scancode=pygame.KSCAN_S))
            yield 0, events
            game = app.scene
            self.assertIsInstance(game, TronArena)
            self.assertEqual(game.mode, TWO_PLAYERS)
            self.assertEqual(app.menu.choices()[1], ())
            yield COUNTDOWN_MS + STEP_MS, []
            self.assertEqual((game.round.player.direction, game.round.ai.direction), ("up", "down"))

            yield STEP_MS, [key(pygame.K_d)]
            self.assertEqual(game.round.ai.direction, "right")

            first = pygame.event.Event(pygame.JOYHATMOTION, instance_id=5, hat=0, value=(-1, 0))
            second = pygame.event.Event(pygame.JOYAXISMOTION, instance_id=12, axis=1, value=1)
            yield STEP_MS, [first, second]
            self.assertEqual((game.round.player.direction, game.round.ai.direction), ("left", "down"))
            yield 0, [key(pygame.K_ESCAPE)]
            self.assertIs(app.scene, app.menu)
            self.assertEqual(app.menu.values, [1, 1, 1])
            yield 0, [key(pygame.K_ESCAPE)]

        script = frames()

        def tick(_fps):
            elapsed, events = next(script)
            for event in events:
                pygame.event.post(event)
            return elapsed

        app.clock = SimpleNamespace(tick=tick)
        app.run()
        self.assertFalse(app.running)


if __name__ == "__main__":
    unittest.main()
