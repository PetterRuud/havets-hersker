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

1537 frames, 640 × 184 shown 368 high, 12 a second, about 128 seconds, with sound. Looked through 2026-12-31 for a rendered one (issue #22). Only the last shot's camera is solved so far. It is a night battle, a robbery and a hidden chest, and the same ship by day with its dead. The shots by their first frame:

| Frame | Shot |
| --- | --- |
| 0 | a linstock's flame comes to a cannon's touch-hole |
| 25 | the flash through the gun port |
| 38 | the battle by night over the water: two big ships, small ones, smoke and wreckage |
| 135 | along the other ship's side from the balustrade aft, men on ropes swinging across |
| 175 | men on ropes come at us through the smoke and over us, a balustrade with lanterns behind |
| 204 | blocks and ropes close by, two men swinging past |
| 238 | among the rigging, men on ropes far off, a deck's rail coming in below |
| 267 | the deck by night with barrels, crates and lanterns; men come running |
| 304 | a barrel rolls over us |
| 323 | swords in the hold, till the barrel knocks the man in green down |
| 359 | the deck by night, men on ropes; a skeleton on a spar goes by, about 425 to 440 |
| 486 | the captain's cabin with globe, paintings and candles; a man in the door at 531 |
| 532 | past a candlestick to a painting on the wall, a chest under it from about 560 |
| 560 | two hands shut the chest of coins |
| 584 | an arm in red opens the portrait of a man like a door; behind it is a hole in the wall |
| 605 | the night battle again, turning to a grey morning from about 720 to 760 |
| 886 | the wheel by day, dead men hanging in the rigging |
| 947 | a compass card and its needle |
| 1009 | the skeleton on its spar, the empty deck by day |
| 1136 | the cabin by day and on a slant, light through the windows |
| 1182 | the ships in grey mist; the eye rises, hills come up behind, black by 1536 |

Without a person in them are 0 to 134, 605 to 885, 947 to 1008 and 1136 to 1536, a little more than half of the frames.

**The morning** (1182), solved from the tops of the masts, the sails and the hills followed from frame 1182 to 1380, the horizon of frame 1182 held at line 131 of 184. In units of which the left ship is nine high: the eye goes from (−0.95, 14.9, 0.35), looking 7.1 degrees up, by (−0.40, 8.75, 8.5) and 4.6 down at 1250, to (0, 0, 17.94) and 16.3 down at about 1372, and stands (`MORNING` in `intro_sea.py`). The left ship is at (−4.15, 34.6), her bow towards us and 23 degrees to our right, the right one at (5.0, 31.85), her bow 38 degrees towards us from straight to the right, her sails braced nearly flat to the picture, her staysails ochre. The masts of a sunken ship stand between them at y 44, and what is left of two more at (−13.6, 36) and (16, 29). The hills are in two ranks, their shore about 234 off. The mist thickens from 1182 to about 1222, till the hulls are gone in it. It darkens evenly from about frame 1385 and is not yet quite black at 1536.
