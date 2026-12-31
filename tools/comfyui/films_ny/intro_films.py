"""The intro for Grafikk: ny, rendered in Blender after the original (issue 22), a shot at a time.

    Blender -b -P tools/comfyui/films_ny/intro_films.py -- OUTDIR [shots=morning] [frames=1182,1380 | every=10] [samples=N] [scale=2] [missing=1]

INTRO, 640 x 184 with tall pixels, so 640 x 368; 1537 frames at 12 a second. Its shots:
 linstock  0..24      the burning linstock comes down to a gun's touch-hole
 muzzle    25..37     the gun goes off towards us
 battle    38..134    the two ships by night, lit by what burns
 boarding  135..174   along the other ship's side among men on ropes, from her stern to her waist
 comers    175..203   three men swing at us and over us
 blocks    204..237   past two great blocks; two men swing across to her
 aloft     238..266   high in the rigging, her rail and lanterns far below
 push      267..303   a barrel is sent rolling down on those who fight below
 over_us   304..322   it comes over us
 fight     323..358   down on the deck: two at swords, and a barrel rolls out of the dark and takes one off his feet
 night_deck 359..485  men come over on ropes; the eye goes past a skeleton that is tied to a boom
 cabin     486..531   the captain's cabin by night; the door flies open and a man with a sabre comes in
 candles   532..559   he cuts the candles down
 chest     560..583   two hands shut a little chest of coins and take it away
 portrait  584..604   a hand takes a portrait from the wall
 dusk      605..885   the same as the night goes over into a grey morning and the eye goes round them
 wheel     886..946   the ship's wheel in the morning mist, the dead in the rigging
 compass   947..1008  the eye draws back from a compass, card and needle spinning
 day_deck  1009..1135 the same deck in the morning, the eye sinking along the skeleton
 cabin_day 1136..1181 the cabin the day after, all thrown about
 morning   1182..1536 the ships in grey mist; the eye rises, hills come up behind, and it goes to black

writes OUTDIR/intro/NNNN.png, NNNN the film's own frame. What
the original shows and where its camera stands is in notes/ghidra/films.md ("INTRO"). The work is end_films.py's.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import end_films as E  # noqa: E402

E.SHOTS = {
    "linstock": ("intro", "intro_guns", 0, 24, E.WIDE),
    "muzzle": ("intro", "intro_guns", 25, 37, E.WIDE),
    "battle": ("intro", "intro_sea", 38, 134, E.WIDE),
    "boarding": ("intro", "intro_boarding", 135, 174, E.WIDE),
    "comers": ("intro", "intro_boarding", 175, 203, E.WIDE),
    "blocks": ("intro", "intro_boarding", 204, 237, E.WIDE),
    "aloft": ("intro", "intro_boarding", 238, 266, E.WIDE),
    "push": ("intro", "intro_barrel", 267, 303, E.WIDE),
    "over_us": ("intro", "intro_barrel", 304, 322, E.WIDE),
    "fight": ("intro", "intro_deck", 323, 358, E.WIDE),
    "night_deck": ("intro", "intro_ship", 359, 485, E.WIDE),
    "cabin": ("intro", "intro_cabin", 486, 531, E.WIDE),
    "candles": ("intro", "intro_cabin", 532, 559, E.WIDE),
    "chest": ("intro", "intro_cabin", 560, 583, E.WIDE),
    "portrait": ("intro", "intro_cabin", 584, 604, E.WIDE),
    "dusk": ("intro", "intro_sea", 605, 885, E.WIDE),
    "wheel": ("intro", "intro_wheel", 886, 946, E.WIDE),
    "compass": ("intro", "intro_compass", 947, 1008, E.WIDE),
    "day_deck": ("intro", "intro_ship", 1009, 1135, E.WIDE),
    "cabin_day": ("intro", "intro_cabin", 1136, 1181, E.WIDE),
    "morning": ("intro", "intro_sea", 1182, 1536, E.WIDE),
}

if __name__ == "__main__":
    E.main()
