import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
from main import App, Input, Menu, Placeholder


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
        self.assertIsInstance(app.scene, Placeholder)
        self.assertEqual((app.scene.game, app.scene.difficulty, app.scene.mode),
                         ("Tron Arena", "Hard", "Single Player"))
        app.scene.handle("back", app)
        self.assertIs(app.scene, menu)
        menu.row = 0
        menu.handle("left", app)
        menu.row = 3
        menu.handle("select", app)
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


if __name__ == "__main__":
    unittest.main()
