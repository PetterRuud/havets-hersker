# The story films: what they show

Measured on the original's own pictures (`oldgame-no/MERGED/ANIM`), 2026-12-30, for the films of `Grafikk: ny` (issue 17, `tools/comfyui/films_ny/`). How the game calls them, their rates and which go round are in [screens.md](screens.md) ("News boards", "The scene films"). None of this is read from code: it is the pictures, with the camera solved from things whose places are known in several frames. Lengths are in metres, taken from a person's height, and the look is 35 mm on 36 across (a focus of 622 pixels at 640 wide), which fits every shot that could be solved.

## RANK1 to 7

One man before a place of its own, 640 × 480. Only he moves, and only to breathe: up and down in 20 frames. The places: a town house of ashlar; a quay with a gun and a brig coming in; a grey castle; a garden with a fountain and a couple; a harbor with a galleon; a palace's court with a coach; the painted hall. Where each man has his eyes and his belt is in `rank_films.py` (`MEN`), and where each thing stands in `rank_sets.py`.

The hall of RANK7 is the hall of EXTRO2's doors and audience: gold on blue vaults, columns red and blue in turn, courses of red brick, a dado of blue tapestry, marble lions. The two paintings on its walls are real ones, found by comparing them with scans: Pietro Perugino, *Christ Giving the Keys to St Peter*, and Paolo Veronese, *The Wedding at Cana*, each cut to an upright piece of its middle and darkened.

## EXTRO1

27 frames and the ring frame, 640 × 480, round. A prisoner on the floor in the corner of a cell by night, a torch burning on the wall at the left. The eye is 0.97 over the floor, the corner 5.4 off, the torch's wall running 34 degrees to the right of the way we look. The flame and its light move, and he breathes.

## EXTRO2

825 frames, 640 × 184 shown 368 high, nine shots. The first frame of each:

| Frame | Shot |
| --- | --- |
| 0 | down an alley to the shore, sixteen guards running out, ten ships on the sea |
| 71 | the ship comes in before the town, the guard drawn up along the quay |
| 132 | she is hauled in and the gangway let down; the prince at its head |
| 223 | he walks over the square to his coach |
| 314 | in the coach, both hands on his cane |
| 365 | from the coach over the gravel to the palace's steps |
| 472 | the doors open and he comes in, two guards behind him |
| 563 | up the red carpet; the king rises, comes down to him and kneels |
| 694 | the prince on the throne, the sword beside him |

The win's words come at frame 722 (`0xc7a1f`), over the throne.

**The town** (71 and 223) is one place in both shots. The square's camera is solved for every fifth frame (`SQUARE` in `end_shore.py`): it comes from (−4.24, −26.58, 5.06) at 223 to (0, 0, 3.55) at 303 while he walks, and stands. In the same measures the landing's stands still at (1.25, −38.1, −0.4), down by the water.

**The ride** (314): the eye 1.9 up, looking up 2.1 degrees, the prince 2.2 off. What passes goes back 0.19 a frame.

**The steps** (365): the eye 2.57 up, looking down 20 degrees. The steps lie at 19.5 degrees across the picture, each 1.7 deep and 0.17 high. The sun is at 243 degrees, 30 high.

**The doors** (472): columns at x ±3.11, the wall 0.35 to 0.40 behind them, the opening 3.10 wide, its arch springing at 3.2 with the top at 3.77, the frame out to ±2.03 and up to 4.33. The dado's top is at 1.39 and the red courses at 2.52 and 3.70. The knockers are at x ±0.44, 1.37 up. The far wall of the room behind is at y 4.75. The leaves, in degrees from shut: frame 503 0, 504 9, 505 25, 506 44, 507 68, 508 88, 509 104, 510 111, 514 106.5, 519 103.5, then 104. The camera comes from (−1.52, −5.46, 1.82) at 472 to (−0.05, −7.2, 1.32) at 541 and stands (`DOOR_EYE`, `DOOR_YAW`, `DOOR_PITCH` in `end_palace.py`).

**The audience** (563): the arcades at x 0 and 6.13 with a column every 2.8, the end wall at y 16.2, the aisle's wall at x −7.66, the dais from y 11.8, the lions at y 5.98 and 11.45. The Perugino is on the aisle's wall about y 11.4 and the Veronese on the aisle's end wall about x −4.06. The camera is still from frame 630, at (5.01, −5.05, 1.66), looking 15.5 degrees to the left and 3.8 up (`HALL_EYE`). The king comes down from 604 to 650 and kneels from 652 to 667 at (3.2, 10.6); the prince stops at (3.08, 3.97).

**The throne** (694): the front posts 1.16 apart with their knobs 0.86 up, the back posts 1.0 apart, 1.5 high and 0.84 behind, the wall 2.0 behind. The camera goes from 3.08 before the front posts at frame 694 to 1.58 at frame 728, and from 0.74 up to 1.25, and is still from there. From frame 727 to the end (824) the film is one picture, not a pixel of it changed: he does not breathe there. His head is bent towards us, the eyes 34 of the picture's 184 lines down, so the win's words (four lines in Norwegian) end above them. On each side of the chair's back a gilt arch goes from the post to behind his head, with a scroll rising beside it.

## INTRO

1537 frames, 640 × 184 shown 368 high, 12 a second, about 128 seconds, with sound. Looked through 2026-12-31 for a rendered one (issue #22), which has every shot of it built again (`intro_films.py` and the `intro_*.py` beside it). It is a night battle, a robbery and a hidden chest, and the same ship by day with its dead. The shots by their first frame:

| Frame | Shot |
| --- | --- |
| 0 | a linstock's flame comes to a cannon's touch-hole |
| 25 | the flash through the gun port |
| 38 | the battle by night over the water: two big ships, small ones, smoke and wreckage |
| 135 | along the other ship's side from the balustrade aft, men on ropes swinging across |
| 175 | three men on ropes come at us through the smoke and over us, a balustrade with lanterns behind |
| 204 | blocks and ropes close by, two men swinging past |
| 238 | among the rigging, men on ropes far off, a deck's rail coming in below |
| 267 | from the upper deck: a barrel is heaved up, pushed by two hands and sent down on those who fight below |
| 304 | it comes at us and over us |
| 323 | down on two at swords, till the barrel takes the one in green off his feet |
| 359 | the deck by night, men on ropes; a skeleton on a spar goes by, about 425 to 440 |
| 486 | the captain's cabin with globe, paintings and candles; the door flies open and a man with a sabre comes in |
| 532 | a candlestick before a painting; a blade goes through the candles from 538 to 544 |
| 560 | two hands shut the chest of coins |
| 584 | a hand in a red sleeve lifts the portrait of a man off the wall |
| 605 | the night battle again, turning to a grey morning from about 720 to 760 |
| 886 | the wheel by day, dead men hanging in the rigging |
| 947 | a compass card and its needle |
| 1009 | the skeleton on its spar, the empty deck by day |
| 1136 | the cabin by day and on a slant, light through the windows |
| 1182 | the ships in grey mist; the eye rises, hills come up behind, black by 1536 |

Without a person in them are 0 to 134, 605 to 885, 947 to 1008 and 1136 to 1536, a little more than half of the frames.

The other shots, measured the same day. A place in the picture is of 640 × 368, the focus 622.2 of its pixels, a unit a metre. Where a camera only turns, how far off things are is judged by their size.

**The battle and the dusk** (38, 605) are one place, the last shot's ships in it. The eye is 0.6 over the water and goes from (8.92, 18.22), looking 40.1 degrees to the left, to (8.56, 18.13) and 38.6 at 134; from 605 it goes on round them, by (5.92, 16.91) and 28.2 at 650 and (3.29, 15.70) and 17.9 at 700, to straight ahead, as the night goes over into the morning between about 720 and 760 (`NIGHT`, `DUSK` in `intro_sea.py`).

**The other ship's side** (135, 204), a wall 9 off, solved from two depths at once (her rail and the tackle before her): the eye goes along it without turning, 0 at 135, 2.1 at 142, 4.9 at 149, 8.3 at 156, 11.6 at 163, 14.9 at 170 and 16.7 at 174, sinks 1.6 to frame 156 and is as high again as at the start at about 169. Her stern rail falls towards her waist from x −3.2 to 2.5, two round-headed windows under it; the waist is from 11.8 to 18.3, with the moulding of `SHEER`, two framed louvres, posts at 14.45 and 16.85 and a gun port with a round shield at 17.6; then the dark bulge of the bow. The two blocks (204) hang 3.0 and 3.45 off at the start, before the same waist: the eye sinks 1.35 and tips up 9 degrees, so the ship stands still in the picture while the blocks rise 180 of its lines.

**The men who come at us** (175): the eye draws back about 0.27 a frame, from 8 before the rail to 15.5, looking 3.6 degrees down, 1.8 over the other's deck; a lantern every 2.5 along the rail.

**Aloft** (238): the eye turns in its place and leans: what is level rises to the right by 1.5 degrees at 238, 8.6 at 244, 15.5 at 250, 20.5 at 256, 27 at 262 and 31 at 266, while it looks ever further down and to the left (the second lantern goes from (34, 330) at 244 to (220, 170) at 266).

**The barrel** (267, 304): the upper deck is about 1.2 over the lower. The eye goes 3.6 forward from 267 to 303 and tips from level to 16 degrees down; the barrel is heaved up from 267 to 273, the hands are on it from 270 to 276, and it stays 1.6 to 1.9 before us. In the next shot the eye lies 0.35 over the planks and the barrel comes from 6.1 off to 1.1, hopping once (highest at 313).

**The fight** (323): the eye is 3.36 up and looks 21.5 degrees down, by the point the masts lean to and the men's height, and rises 0.2.

**The great deck** (359, 1009) is one place by night and by day: the great mast 9.7 off, the second at (2.7, 19.5), the upper deck's front at about 26.8 with its rail's top 4.9 up. By night the eye goes from x 1.90 to −1.62 at 5.35 up, looking 8.8 degrees down and keeping the mast between the columns 313 and 286 (`ACROSS`, `HOLDS` in `intro_ship.py`). By day it stands at x 0.35 and sinks from 5.5 to 4.6 while it turns from 10.1 degrees left to straight ahead and from 10.6 down to 2.9 (`DAY`). The skeleton hangs where two of the day's views cross, its hips at (−0.11, 1.03, 5.06).

**The cabin** (486, 1136): the two wide views are pans from one place, 1.0 over the floor; the corner of the room is at (0.2, 8.3), the room 2.8 high, one wall going from the corner to the left and the stern's with its three windows to the right (`CORNER`, `WINDOWS` in `intro_cabin.py`). The paintings on its walls are a nursing woman in a yellow kerchief at a red table, figures in red under a grey sky, and a man in a black coat with a white ruffle, which is the one that is taken down. Whose they are was not found; the remake hangs others of the same kind there (`paintings/make.py`).

**The wheel** (886): the eye only turns, 6.1 degrees to the right.

**The compass** (947): the eye draws back from the card, from 61.6 degrees over it to 64.5. The needle and the card do not turn together: the needle swings from 36.5 degrees to −72.5 at 977 and back past where it began to 162.5, and the card turns back nearly twice round, is still at 970 and goes twice round again (`NEEDLE`, `TURN` in `intro_compass.py`).

**The morning** (1182), solved from the tops of the masts, the sails and the hills followed from frame 1182 to 1380, the horizon of frame 1182 held at line 131 of 184. In units of which the left ship is nine high: the eye goes from (−0.95, 14.9, 0.35), looking 7.1 degrees up, by (−0.40, 8.75, 8.5) and 4.6 down at 1250, to (0, 0, 17.94) and 16.3 down at about 1372, and stands (`MORNING` in `intro_sea.py`). The left ship is at (−4.15, 34.6), her bow towards us and 23 degrees to our right, the right one at (5.0, 31.85), her bow 38 degrees towards us from straight to the right, her sails braced nearly flat to the picture, her staysails ochre. The masts of a sunken ship stand between them at y 44, and what is left of two more at (−13.6, 36) and (16, 29). The hills are in two ranks, their shore about 234 off. The mist thickens from 1182 to about 1222, till the hulls are gone in it. It darkens evenly from about frame 1385 and is not yet quite black at 1536.
