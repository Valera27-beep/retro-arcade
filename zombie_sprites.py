"""Right-facing, two-frame pixel art for Zombie Hex."""
import pygame


# Shared heads keep faces steady while limbs and the scarf move.
HAT = (
    "    hCCCc       ",
    "   cc bCChc     ",
    "  y  bbcChhc    ",
    "     bbcCChh    ",
    "    bbcCCCWhc   ",
    "    drrooyyod   ",
    "  cccbbbdyybcch ",
    " bccCChhhhhhhhCc",
    "  dbbb########d ",
    "    d###y##y##  ",
    "    b###W##W##  ",
    "    db##o##o#   ",
)
HERO = (
    HAT + (
        " ro  roooooor   ",
        " orroorryyyr#   ",
        "r  rdCcbrrbCcW  ",
        "   bChCbccbcCo  ",
        "  dbcbbCyCbc    ",
        "  bcChhCCChhc   ",
        "  ddb     ddb   ",
    ),
    HAT + (
        "     roooooor   ",
        "    rroryyyr#   ",
        " orrrCcbrrbCco  ",
        "ro bccCcccbyW   ",
        "  dbyWbCyCbc    ",
        "   bcChCCChc    ",
        "    ddb  ddb    ",
    ),
)

WALKER_HEAD = (
    "    sSSS sf   ",
    "   SffffFFFf  ",
    "  sffFffffffF ",
    "  Sfffsffffsf ",
    " sSfS###Sf### ",
    " SSSS#y#Sf#y# ",
    "  sSfSffssffS ",
    "   sSfS#####S ",
    "    sSSW##W#  ",
    "    dssSSSs   ",
)
WALKER = (
    WALKER_HEAD + (
        "  vVVvvsdbbSff",
        " vVbbSffF#sS s",
        " dvvvsSSs     ",
        "  vdvvdv      ",
        "  sd  ds      ",
        " ddd  ddd     ",
    ),
    WALKER_HEAD + (
        " vVVvsdvbbSFff",
        " vVbbSfff#sS S",
        "  vvvssS s    ",
        "  dvdvdv      ",
        "   dsds       ",
        "   ddddd      ",
    ),
)

RUNNER_HEAD = (
    "  r ooo  o  ",
    "   ooyyoy   ",
    " rroofffff  ",
    "   ffffFFFf ",
    "  Sf#ffSff#f",
    "  sfS##Sf##f",
    "  sSf#WSf#WS",
    "   sSfS#### ",
    "  dVssSW#W# ",
)
RUNNER = (
    RUNNER_HEAD + (
        " vVvvVs#### ",
        "dvvVvdvvSfff",
        " sddd  vsS s",
        "sd   Ss     ",
        "d     dd    ",
    ),
    RUNNER_HEAD + (
        " vVVvvs#### ",
        "SfsvVvdvSff ",
        "  dddss s s ",
        "   sds      ",
        "   dd       ",
    ),
)

BRUTE_HEAD = (
    "        sSSS  sSf     ",
    "      sSffffSffffS    ",
    "     sSffFfffffFFFf   ",
    "     SffFffffffffFf   ",
    "     SfFSffSSffffSf   ",
    "    sSffS###SfSf##f   ",
    "    SSSff#or##S#ro#   ",
    " W  sSSSf#yy#SS#yy#  W",
    " BW W sSffSSfsSffSs WB",
    "  BbB  sSSfWW###WWsBb ",
    " WBbBbbbSSf#WWWW#SbBB ",
    " bBbBBBbdsSSffffSbBBb ",
)
BRUTE = (
    BRUTE_HEAD + (
        " bBbbBbddvsssssdbbbdd ",
        " dbbbbddvvvVvVvvdsSfFf",
        "  ddddvvvVvVvvvvSsSfSf",
        "  SfFfffSvVvvVvvdssSs ",
        " sSfFffFSvvvvvvd      ",
        " sSfSfSSSddbybd       ",
        "  sSsSssbvvvdvvv      ",
        "    dvvvvd  dvvv      ",
        "   sSSfs    sSSs      ",
        "   dbbbd    dbbbbd    ",
        "  ddddddd   dddddd    ",
    ),
    BRUTE_HEAD + (
        " bBbbBbddvsssssdbbbdd ",
        " dbbbbddvvvVvVvvdsSff ",
        "  ddddvvvVvVvvvvsSffFf",
        "  SffFffSvVvvVvvSsSfSf",
        " sSfFFfFSvvvvvvd sSsS ",
        " sSfSfSSSddbybd       ",
        "  sSsSssbvvvdvvv      ",
        "     dvvvd  dvvv      ",
        "     sSSfs  sSSs      ",
        "     dbbbdd dbbbd     ",
        "     dddddd ddddd     ",
    ),
)


def _frames(poses, **colors):
    palette = dict(d="#30254e", W="#fffce1", y="#ffdf4f", o="#ff853c", r="#d8384a")
    palette.update(colors)
    palette["#"] = "#090d24"
    frames = []
    for grid in poses:
        image = pygame.Surface((len(grid[0]) + 2, len(grid) + 2), pygame.SRCALPHA)
        # A one-pixel outline separates the sprite from the arena and other actors.
        for y, row in enumerate(grid, 1):
            for x, pixel in enumerate(row, 1):
                if pixel == " ":
                    continue
                image.set_at((x, y), palette[pixel])
                for point in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if not image.get_at(point).a:
                        image.set_at(point, palette["#"])
        frames.append(pygame.transform.scale_by(image, 2))
    return tuple(frames)


def make_sprites():
    return {
        "hero": _frames(HERO, b="#3552ac", c="#238bfa", C="#40d5ff", h="#a4fcfa"),
        "walker": _frames(WALKER, s="#297567", S="#5eb56b", f="#a7e664", F="#daf996",
                          v="#6a3e98", V="#ba72e7", b="#9150c1"),
        "runner": _frames(RUNNER, s="#a12c50", S="#df3b48", f="#ff7747", F="#ffc16b",
                          v="#5d3255", V="#ca3658"),
        "brute": _frames(BRUTE, s="#65357b", S="#9256c7", f="#c083f0", F="#eeacf9",
                         v="#533c72", V="#785496", b="#556699", B="#a1b7df"),
    }
