# Achievements

For issue #6: [Recomp Achievements](https://github.com/elripalda/RecompAchievements), which RecompLauncher shows over the game and on the player's profile. The original had none. These 22 are the remake's own, so the game never shows one and plays the same with or without them. The owner chose all of the list on 2026-12-31, and they were built the same day; the first version with them is 0.11.0.

- **The list** is `achievements` in `recomplauncher.json`: a number, a title, a description, points (440 in all) and an icon for each event. It lies beside the program in every release, and is live with the release it ships in (the launcher's `docs/DEVELOPERS.md`, "Achievements"); until 2027-01-01 it was a file of its own, to be pasted on the launcher's website. Nobody looks at it there first, and with one wrong entry the launcher uses none of them.
- **A number never changes** and is never used again, also when its achievement is gone: the players' unlocks are stored by it. Titles, descriptions, points and icons may change.
- **An event's name never changes** and is never used for something else: the players' profiles go by it. A new one goes last, in `Achievements.DEEDS` and in the list. `tests/achievements.gd` holds the two against each other, and the list against the launcher's rules.
- **Only from the launcher.** It starts the game with the name of a line in `RL_SESSION`, a socket on macOS and Linux and a pipe on Windows. Without it `Achievements` does not exist, nothing is sent and nothing is written.
- **Whose deeds count** (`Achievements.ours`): a human's who plays at this machine, in the chair or not. A computer's do not, nor another machine's player's in an online game, who has the deed told at their own machine.
- What has been earned, and the charts won on, are kept in `achievements.json` in the data folder. A deed is told again at the next start, as `earlier`, so one the launcher missed gets there.

| Event | Title | For | Where it is told |
| --- | --- | --- | --- |
| `rank_1` to `rank_7` | Trader, Fleet Captain, Baron, Duke, Admiral, Viceroy, Ruler of the Seas | Each promotion | `World._human_rank_step`, and the last also in `World._human_wins` |
| `win_world` | The World Is Yours | A win with the whole world as the goal | `World._human_wins`, `Achievements.won` |
| `win_ports` | Harbor Master | A win by the number of ports | the same |
| `win_wealth` | A Full Chest | A win by wealth | the same |
| `win_hardest` | Old Salt | A win at the hardest of the five levels | the same |
| `win_all_charts` | Around the World | A win on each of the eleven charts, over as many games as it takes | the same |
| `mission` | At Your Service | A mission carried out | `Missions.complete` |
| `missions_10` | As Good as Your Word | Ten in one game (`Missions.succeeded`) | the same |
| `sink_ship` | First Blood | An enemy ship sunk in a battle of one's own | `Achievements.fought` |
| `take_ship` | A Fine Prize | A ship taken over from a beaten fleet, when the box after the battle closes | `BattleOutcome.close_prize` |
| `beat_pirates` | Pirate Hunter | A battle won against pirates | `Achievements.fought` |
| `take_fort` | Storming the Walls | A battle won as the attacker of a port with a fort | the same |
| `nation_out` | Last Flag Flying | A computer's nation falls, after the human has sunk or taken a ship of it in this game (`war_record`) | `World._round_end` |
| `truce` | White Flag | A battle that ends in a truce | `Achievements.fought` |
| `treasure` | X Marks the Spot | A treasure found | `World.find_treasure` |
| `company` | Company | A game over, won or lost, for a human who had others at the table or online | `World._company_kept`, `Game._tell_end`, `_on_game_ended`, `_on_knocked_out` |

`truce` and `company` are a bonus, which the launcher does not count for "all of them": the first rewards giving up, and the second needs somebody else. The three wins by goal have the type `win`.

## The line

`LauncherLine` (`src/launcher_line.gd`) is written from the format's own description (docs/SPEC.md there): one JSON object a line, `hello` first, then `event` with the deed's name and the frame, and `save_loaded` when a game is read from a file. What is said before the launcher answers waits, and a line that breaks is tried again every two seconds, with the message it broke in sent again whole.

On Windows Godot has no named pipes of its own, but `FileAccess` opens one by its path. Before that it looks whether the file is there, and that look uses up one place at the pipe. So the launcher must keep a place to spare, which the format asks of it, and the game tries five times.

`tools/fake_launcher.py` stands in for the launcher, on all three systems, and shows what the game says. The release's `test` job runs `tests/achievements.gd` against it on Windows and Linux.

Not tried: the real launcher, which has to know the game first (issue #1).
