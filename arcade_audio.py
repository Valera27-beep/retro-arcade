"""Original cabinet sounds, made from short tones and filtered noise."""
from array import array
from math import sin, tau
from random import Random

import pygame

from zombie_audio import EFFECTS as ZOMBIE_EFFECTS


# Each note gives the opening and closing pitches, milliseconds, voice and level.
EFFECTS = {
    "menu_step": ((410, 340, 50, "wood", .40),),
    "menu_select": ((420, 470, 55, "wood", .45), (590, 610, 72, "keys", .40)),
    "menu_back": ((470, 450, 52, "wood", .42), (330, 300, 68, "wood", .40)),
    "race_count": ((590, 590, 105, "pulse", .42),),
    "race_start": ((880, 930, 230, "pulse", .53),),
    "race_skid": ((2600, 1300, 155, "hiss", .52),),
    "race_gravel": ((700, 230, 160, "hiss", .52), (110, 63, 70, "wood", .45)),
    "race_bump": ((135, 58, 135, "wood", .82), (830, 420, 90, "hiss", .45)),
    "race_lap": ((390, 390, 66, "keys", .48), (520, 530, 130, "keys", .48)),
    "race_finish": ((523, 523, 95, "pulse", .44), (659, 659, 90, "pulse", .44),
                    (784, 784, 200, "keys", .63)),
    "race_missed": ((270, 245, 110, "buzz", .38), (218, 204, 125, "buzz", .34)),
    "tron_count": ((260, 260, 83, "sine", .48),),
    "tron_start": ((130, 280, 100, "buzz", .49), (390, 490, 170, "pulse", .44)),
    "tron_turn": (((570, 760, 53, "pulse", .32),), ((460, 315, 57, "pulse", .32),)),
    "tron_crash": ((180, 51, 125, "buzz", .80), (3600, 320, 175, "hiss", .55)),
    "tron_match": (
        ((330, 330, 70, "buzz", .48), (495, 495, 85, "keys", .54),
         (660, 660, 235, "pulse", .49)),
        ((370, 340, 85, "buzz", .47), (260, 230, 115, "buzz", .43),
         (165, 142, 225, "pulse", .46)),
    ),
    "chess_lift": ((670, 520, 46, "wood", .36),),
    "chess_move": (
        ((445, 300, 92, "wood", .62),),
        ((480, 320, 81, "wood", .57),),
        ((400, 280, 98, "wood", .64),),
    ),
    "chess_capture": ((610, 420, 46, "wood", .62), (375, 245, 118, "wood", .75)),
    "chess_castle": ((485, 342, 85, "wood", .53), (390, 262, 112, "wood", .66)),
    "chess_check": ((440, 433, 190, "bell", .34),),
    "chess_promote": ((440, 440, 65, "wood", .49), (540, 540, 65, "wood", .53),
                      (660, 660, 128, "bell", .45)),
    "chess_end": ((349, 349, 125, "keys", .46), (262, 262, 240, "keys", .50)),
    "chess_reset": ((312, 280, 46, "wood", .38), (395, 325, 50, "wood", .41),
                    (455, 364, 80, "wood", .43)),
    **ZOMBIE_EFFECTS,
}


def note_samples(start, end, ms, voice, level, rate, noise):
    count = rate * ms // 1000
    phase = rough = 0.0
    for i in range(count):
        position = i / count
        pitch = start + (end - start) * position
        phase += tau * pitch / rate
        sample = sin(phase)
        decay = 1 - position
        if voice == "wood":
            tick = noise.uniform(-.24, .24) * decay ** 14
            sample = .55 * sample + .28 * sin(phase * 2.71) * decay ** 6 + tick
            decay **= 4
        elif voice == "keys":
            sample = .71 * sample + .22 * sin(phase * 2) * decay + .07 * sin(phase * 3)
            decay **= 1.7
        elif voice == "pulse":
            sample = .67 * sample + .21 * sin(phase * 3) + .12 * sin(phase * 5)
            decay **= .7
        elif voice == "buzz":
            sample = .56 * sample + .26 * sin(phase * 2) + .18 * sin(phase * 3.03)
            decay **= 1.4
        elif voice == "hiss":
            grit = noise.uniform(-1, 1)
            rough += (grit - rough) * min(.90, tau * pitch / rate)
            sample = .78 * rough + .22 * grit
        elif voice == "bell":
            sample = .66 * sample + .26 * sin(phase * 2.43) * decay ** 3 + .08 * sin(phase * 4.2)
            decay **= 1.3
        envelope = min(1.0, i / (rate * .003), (count - i - 1) / (rate * .009)) * decay
        yield int(17500 * level * envelope * sample)


def engine_samples(rate, revving):
    # Each harmonic completes a whole number of cycles at the end of the loop.
    frequency = 57 if revving else 32
    for i in range(rate):
        phase = tau * frequency * i / rate
        tremor = .78 + .22 * sin(tau * (19 if revving else 11) * i / rate)
        growl = .48 * sin(phase) + .24 * sin(phase * 2) + .18 * sin(phase * 3)
        rasp = .1 * sin(phase * 7) + .05 * sin(phase * 9) if revving else .06 * sin(phase * 5)
        yield int(5300 * tremor * (growl + rasp))


class ArcadeAudio:
    def __init__(self, *, muted=False):
        self.muted = muted
        self.clips = {}
        self.variants = {}
        self.engine_channels = ()
        mixer = pygame.mixer.get_init()
        if mixer and mixer[1] == -16:
            self.rate, _, self.channels = mixer
            pygame.mixer.set_num_channels(16)
            pygame.mixer.set_reserved(2)
            self.engine_channels = (pygame.mixer.Channel(0), pygame.mixer.Channel(1))

    @property
    def available(self):
        return bool(self.engine_channels and pygame.mixer.get_init())

    def sound(self, samples):
        pcm = array("h", (value for sample in samples for value in (sample,) * self.channels))
        return pygame.mixer.Sound(buffer=pcm)

    def play(self, cue, volume=1.0, variant=None):
        if self.muted or not self.available:
            return
        variants = EFFECTS[cue]
        if isinstance(variants[0][0], tuple):
            if variant is None:
                variant = self.variants.get(cue, 0)
                self.variants[cue] = (variant + 1) % len(variants)
            notes = variants[variant]
        else:
            notes = variants
        key = (cue, variant)
        if key not in self.clips:
            noise = Random(cue + str(variant))
            self.clips[key] = self.sound(
                sample for note in notes for sample in note_samples(*note, self.rate, noise)
            )
        channel = self.clips[key].play()
        if channel is not None:
            channel.set_volume(volume * .72)

    def set_engine(self, volume=0.0, intensity=0.0):
        if not self.available:
            return
        if not volume or self.muted:
            for channel in self.engine_channels:
                channel.stop()
            return
        # Crossfade the two engine pitches without restarting either one every frame.
        for revving, channel in enumerate(self.engine_channels):
            if not channel.get_busy():
                key = ("race_engine", revving)
                if key not in self.clips:
                    self.clips[key] = self.sound(engine_samples(self.rate, revving))
                channel.play(self.clips[key], loops=-1)
            blend = intensity if revving else 1 - intensity * .83
            channel.set_volume(volume * blend)

    def set_muted(self, muted):
        self.muted = muted
        if muted:
            self.stop()

    def stop(self):
        if self.available:
            pygame.mixer.stop()
