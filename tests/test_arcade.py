import os
import unittest
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from appearance import Appearance
from chess_rules import Move
from chess_scene import CPU_DELAY_MS, STYLE_BUTTONS, ChessScene, square_rect
from chess_scene import THEME_BUTTON as CHESS_THEME_BUTTON
from main import App, Input, Menu
from racers import COUNTDOWN_MS as RACE_COUNTDOWN_MS
from racers_scene import RetroRacers
from tron_scene import COUNTDOWN_MS, STEP_MS, TWO_PLAYERS, TronArena
from zombie_scene import ZombieHex
from zombies import Zombie


class ArcadeTests(unittest.TestCase):
    def setUp(self):
        config = TemporaryDirectory()
        self.addCleanup(config.cleanup)
        settings = patch.dict(os.environ, {"XDG_CONFIG_HOME": config.name})
        settings.start()
        self.addCleanup(settings.stop)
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

    def test_keyboard_overlay_shows_arrows_and_zombie_fire_together(self):
        app = App()
        game = ZombieHex("Easy", app.input)
        app.scene = game
        game.start()
        pygame.event.clear()

        up = pygame.KSCAN_UP
        right = pygame.KSCAN_RIGHT
        space = pygame.KSCAN_SPACE
        x = pygame.KSCAN_X

        def keycap(scancode):
            rect, _ = app.keyboard.keycaps[scancode]
            return pygame.image.tobytes(app.frame.subsurface(rect.move(0, app.canvas.get_height())), "RGB")

        def frames():
            yield 0, []
            idle = {scancode: keycap(scancode) for scancode in (up, right, space, x)}

            yield 16, [pygame.event.Event(kind, key=ord("ч"), scancode=x)
                       for kind in (pygame.KEYDOWN, pygame.KEYUP)]
            self.assertNotEqual(keycap(x), idle[x])
            yield 120, []
            self.assertEqual(keycap(x), idle[x])

            yield 16, [pygame.event.Event(pygame.KEYDOWN, key=key, scancode=scancode)
                       for key, scancode in ((pygame.K_UP, up), (pygame.K_RIGHT, right),
                                             (pygame.K_SPACE, space))]
            self.assertIn("space", game.firing)
            for scancode in (up, right, space):
                self.assertNotEqual(keycap(scancode), idle[scancode])

            yield 16, [pygame.event.Event(pygame.KEYUP, key=key, scancode=scancode)
                       for key, scancode in ((pygame.K_UP, up), (pygame.K_SPACE, space))]
            yield 500, []
            self.assertEqual(keycap(up), idle[up])
            self.assertEqual(keycap(space), idle[space])
            self.assertNotEqual(keycap(right), idle[right])

            yield 16, [pygame.event.Event(pygame.WINDOWFOCUSLOST)]
            self.assertEqual(keycap(right), idle[right])
            yield 0, [pygame.event.Event(pygame.QUIT)]

        script = frames()
        now = 0

        def tick(_fps):
            nonlocal now
            elapsed, events = next(script)
            now += elapsed
            for event in events:
                pygame.event.post(event)
            return elapsed

        app.clock = SimpleNamespace(tick=tick)
        with patch.object(pygame.time, "get_ticks", lambda: now):
            app.run()

    def test_zombie_mouse_coordinates_exclude_the_keyboard_strip(self):
        app = App(fullscreen=True)
        game = ZombieHex("Easy", app.input)
        app.scene = game
        area = app.display_area

        def screen_point(x, y):
            return (area.x + round(x * area.w / app.frame.get_width()),
                    area.y + round(y * area.h / app.frame.get_height()))

        def click(point):
            return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point)

        def frames():
            yield [click(screen_point(480, 176))]
            self.assertIsNotNone(game.arena)
            self.assertEqual(game.selection, 1)

            yield [click(screen_point(480, 400))]
            self.assertIn("mouse", game.firing)
            self.assertAlmostEqual(game.pointer.y, 400, delta=2)

            yield [click(screen_point(480, 600))]
            self.assertNotIn("mouse", game.firing)
            self.assertIsNone(game.pointer)
            yield [pygame.event.Event(pygame.QUIT)]

        script = frames()

        def tick(_fps):
            for event in next(script):
                pygame.event.post(event)
            return 0

        app.clock = SimpleNamespace(tick=tick)
        app.run()

    def test_f10_hides_and_restores_keyboard_during_play(self):
        app = App()
        game = ZombieHex("Easy", app.input)
        game.start()
        app.scene = game
        pygame.event.clear()

        self.assertTrue(app.keyboard_visible)
        panel_height = app.frame.get_height() - app.canvas.get_height()
        self.assertGreater(panel_height, 0)
        self.assertLess(panel_height, 150)
        shown_viewport = app.viewport.copy()
        full_viewport = app.canvas.get_rect().fit(app.screen.get_rect())

        def f10(kind=pygame.KEYDOWN, **attributes):
            return pygame.event.Event(kind, key=pygame.K_F10, **attributes)

        def aim(viewport):
            pos = (viewport.centerx, viewport.y + round(400 * viewport.h / app.canvas.get_height()))
            return pygame.event.Event(pygame.MOUSEMOTION, pos=pos)

        def frames():
            yield [f10(), aim(full_viewport)]
            self.assertFalse(app.keyboard_visible)
            self.assertIs(app.scene, game)
            self.assertEqual(app.display_area, full_viewport)
            self.assertEqual(app.viewport, full_viewport)
            self.assertAlmostEqual(game.pointer.y, 400, delta=2)

            yield [f10(repeat=True)]
            self.assertFalse(app.keyboard_visible)

            yield [f10(pygame.KEYUP), f10(), aim(shown_viewport)]
            self.assertTrue(app.keyboard_visible)
            self.assertIs(app.scene, game)
            self.assertEqual(app.viewport, shown_viewport)
            self.assertAlmostEqual(game.pointer.y, 400, delta=2)

            yield [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=app.hide_keyboard_button.center)]
            self.assertFalse(app.keyboard_visible)
            self.assertEqual(app.viewport, full_viewport)
            self.assertNotIn("mouse", game.firing)
            yield [pygame.event.Event(pygame.QUIT)]

        script = frames()

        def tick(_fps):
            for event in next(script):
                pygame.event.post(event)
            return 0

        app.clock = SimpleNamespace(tick=tick)
        app.run()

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

    def test_mute_stops_the_race_engine_and_persists(self):
        app = App()
        app.menu.row = 3
        app.menu.handle("select", app)
        idle, revs = app.audio.engine_channels

        def key(code, **attributes):
            return pygame.event.Event(pygame.KEYDOWN, key=code, **attributes)

        def frames():
            yield RACE_COUNTDOWN_MS, []
            self.assertTrue(idle.get_busy() and revs.get_busy())
            yield 16, [key(ord("ь"), scancode=pygame.KSCAN_M)]
            self.assertTrue(app.audio.muted)
            self.assertFalse(idle.get_busy() or revs.get_busy())
            yield 16, [key(pygame.K_m)]
            self.assertFalse(app.audio.muted)
            self.assertTrue(idle.get_busy() and revs.get_busy())
            yield 0, [key(pygame.K_ESCAPE)]
            self.assertIs(app.scene, app.menu)
            self.assertFalse(idle.get_busy() or revs.get_busy())
            yield 0, [key(pygame.K_m), pygame.event.Event(pygame.QUIT)]

        script = frames()

        def tick(_fps):
            elapsed, events = next(script)
            for event in events:
                pygame.event.post(event)
            return elapsed

        app.clock = SimpleNamespace(tick=tick)
        app.run()
        self.assertTrue(Appearance.load().sound_muted)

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

    def test_chess_opens_from_menu_and_accepts_keyboard_and_controller_moves(self):
        app = App()

        def key(code):
            return pygame.event.Event(pygame.KEYDOWN, key=code)

        def frames():
            yield [key(code) for code in (pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_DOWN,
                                         pygame.K_RIGHT, pygame.K_DOWN, pygame.K_RETURN)]
            game = app.scene
            self.assertIsInstance(game, ChessScene)
            self.assertEqual(game.mode, TWO_PLAYERS)
            self.assertEqual(app.menu.choices()[1:], ((), ("Vs CPU", TWO_PLAYERS)))
            yield [key(pygame.K_SPACE), key(pygame.K_UP)]
            self.assertEqual(game.selected, (4, 6))
            yield [pygame.event.Event(pygame.JOYHATMOTION, instance_id=1, hat=0, value=(0, 1)),
                   pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=1, button=0)]
            self.assertEqual(game.match.board.get((4, 4)), "P")
            self.assertNotIn((4, 6), game.match.board)
            self.assertEqual(game.match.turn, "black")
            yield [key(pygame.K_ESCAPE)]
            self.assertIs(app.scene, app.menu)
            yield [key(pygame.K_ESCAPE)]

        script = frames()

        def tick(_fps):
            for event in next(script):
                pygame.event.post(event)
            return 0

        app.clock = SimpleNamespace(tick=tick)
        app.run()
        self.assertFalse(app.running)

    def test_chess_cpu_mouse_controls_and_saved_appearance_through_shared_loop(self):
        app = App()

        def key(code):
            return pygame.event.Event(pygame.KEYDOWN, key=code)

        def button(index):
            return pygame.event.Event(pygame.JOYBUTTONDOWN, instance_id=1, button=index)

        def click(point):
            x, y = point
            area = app.viewport
            pos = (area.x + round(x * area.w / app.canvas.get_width()),
                   area.y + round(y * area.h / app.canvas.get_height()))
            return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=pos)

        def frames():
            yield 0, [key(code) for code in (pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_DOWN,
                                            pygame.K_DOWN, pygame.K_RETURN)]
            game = app.scene
            self.assertEqual(game.mode, "Vs CPU")
            self.assertEqual(game.appearance.chess_pieces, "Classic")
            dark_background = app.canvas.get_at((0, 0))

            yield 0, [key(pygame.K_F2), click(square_rect((4, 6)).center),
                      click(square_rect((4, 4)).center)]
            self.assertEqual(game.appearance.chess_pieces, "Modern")
            white_move = Move((4, 6), (4, 4))
            self.assertEqual(game.match.last_move, white_move)
            self.assertEqual(game.match.turn, "black")
            possible_replies = game.match.legal_moves()

            yield CPU_DELAY_MS - 1, [key(pygame.K_F4), click(square_rect((4, 1)).center),
                                    click(square_rect((4, 3)).center)]
            self.assertTrue(game.appearance.light)
            self.assertNotEqual(app.canvas.get_at((0, 0)), dark_background)
            self.assertEqual(game.match.last_move, white_move)

            yield 1, [button(2)]
            self.assertEqual(game.appearance.chess_pieces, "Letters")
            self.assertEqual(game.match.turn, "white")
            self.assertIn(game.match.last_move, possible_replies)

            yield 0, [click(CHESS_THEME_BUTTON.center)]
            self.assertFalse(game.appearance.light)

            yield 0, [button(3), click(STYLE_BUTTONS[1].center)]
            self.assertTrue(game.appearance.light)
            self.assertEqual(game.appearance.chess_pieces, "Modern")

            yield 0, [key(pygame.K_ESCAPE), click(Menu.THEME_BUTTON.center)]
            self.assertIs(app.scene, app.menu)
            self.assertFalse(app.appearance.light)

            yield 0, [button(3), key(pygame.K_RETURN)]
            self.assertIsInstance(app.scene, ChessScene)
            self.assertTrue(app.scene.appearance.light)
            self.assertEqual(app.scene.appearance.chess_pieces, "Modern")
            yield 0, [pygame.event.Event(pygame.QUIT)]

        script = frames()

        def tick(_fps):
            elapsed, events = next(script)
            for event in events:
                pygame.event.post(event)
            return elapsed

        app.clock = SimpleNamespace(tick=tick)
        app.run()
        restarted = App()
        self.assertTrue(restarted.appearance.light)
        self.assertEqual(restarted.appearance.chess_pieces, "Modern")

    def test_chess_promotion_can_be_cancelled_chosen_and_restarted(self):
        game = ChessScene()
        app = SimpleNamespace(scene=game, menu=Menu())
        game.match.board = {(4, 7): "K", (0, 1): "P", (7, 0): "k"}
        game.match.castling.clear()
        game.cursor = (0, 1)

        for action in ("select", "up", "select", "back"):
            game.handle(action, app)
        self.assertIs(app.scene, game)
        self.assertEqual(game.match.board[(0, 1)], "P")

        for action in ("select", "left", "select"):
            game.handle(action, app)
        self.assertEqual(game.match.board[(0, 0)], "N")
        self.assertEqual(game.match.result, "insufficient_material")

        game.handle("select", app)
        self.assertIsNone(game.match.result)
        self.assertEqual(len(game.match.board), 32)

    def test_zombie_hex_through_menu_play_pause_and_restart(self):
        app = App()

        def key(code, kind=pygame.KEYDOWN):
            return pygame.event.Event(kind, key=code)

        def button(index, kind=pygame.JOYBUTTONDOWN):
            return pygame.event.Event(kind, instance_id=1, button=index)

        def frames():
            yield 0, [key(code, kind)
                      for code in (pygame.K_LEFT, pygame.K_DOWN, pygame.K_RIGHT, pygame.K_DOWN, pygame.K_RETURN)
                      for kind in (pygame.KEYDOWN, pygame.KEYUP)]
            game = app.scene
            self.assertIsInstance(game, ZombieHex)
            self.assertEqual(game.difficulty, "Hard")
            yield 10, [key(pygame.K_3), button(0)]
            arena = game.arena
            self.assertEqual(arena.weapon, "void")
            self.assertFalse(arena.bolts)  # The menu confirmation does not also fire.
            origin = arena.player.copy()
            yield 100, [button(0, pygame.JOYBUTTONUP), key(pygame.K_d), button(0)]
            self.assertGreater(arena.player.x, origin.x)
            self.assertTrue(arena.bolts)
            yield 800, [button(0, pygame.JOYBUTTONUP), key(pygame.K_d, pygame.KEYUP), button(3)]
            self.assertTrue(game.paused)
            self.assertEqual(arena.elapsed_ms, 110)
            yield 10, [button(0)]
            self.assertFalse(game.paused)
            self.assertFalse(game.firing)
            yield 10, [button(2)]
            self.assertEqual(arena.weapon, "ember")
            arena.health = 1
            arena.zombies[:] = [Zombie("walker", arena.player.copy())]
            yield 10, []
            self.assertEqual(arena.result, "lose")
            yield 0, [key(pygame.K_RETURN)]
            self.assertIsNone(game.arena)
            yield 0, [key(pygame.K_RETURN)]
            self.assertEqual((game.arena.wave, game.arena.kills), (1, 0))
            yield 0, [button(1)]
            self.assertIs(app.scene, app.menu)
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

    def test_zombie_click_on_scaled_screen_can_select_and_fire(self):
        controls = Input()
        game = ZombieHex("Easy", controls)
        viewport = pygame.Rect(160, 90, 800, 450)
        # The click lands on the Frost Fan card in game coordinates.
        game.handle_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=(560, 295)), viewport)
        self.assertEqual(game.arena.weapon, "frost")
        # A quick tap to the left of the player should fire left, even with no key held.
        for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            game.handle_event(pygame.event.Event(kind, button=1, pos=(240, 322)), viewport)
        game.update(5)
        self.assertFalse(game.arena.bolts)
        game.update(5)
        self.assertTrue(game.arena.bolts)
        self.assertTrue(all(bolt.velocity.x < 0 for bolt in game.arena.bolts))
        game.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST), viewport)
        self.assertTrue(game.paused)
        self.assertFalse(game.firing)


if __name__ == "__main__":
    unittest.main()
