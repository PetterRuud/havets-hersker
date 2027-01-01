<p align="center">
  <img src="docs/logo.jpg" alt="Havets Hersker" width="720">
</p>

<p align="center">
  <a href="https://recomplauncher.com/game/havets-hersker"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>
</p>

# Havets Hersker

[The game's web page](https://2ndvoyage.com/havets-hersker/)

A remake, in Godot 4, of the 1997 strategy game *Herrscher der Meere*, as it played in its Nordic editions of 1998 (version 1.3): *Havets Hersker*, *Havets Vargar*, *Havets Herre* and *Merien Valtias*.

## About the game

Havets Hersker is a strategy game of trade and war at sea that begins around the year 1500. You lead a seafaring nation and build up a fleet. You carry goods between the ports and build trading offices and workshops. With your rivals you can make treaties, or you can fight them in sea battles and capture their ports. The goal is to become ruler of the seas.

The remake follows the original screen by screen and rule by rule: its rules and its computer opponents are recovered from the original program, not guessed. It has:

- All eleven charts: Østersjøen, the historical world map, and nine more.
- Two looks, switched while you play: **classic**, the original's pictures made four times as sharp on your own machine, and **new**, every screen drawn again, after the original's.
- English, and the Norwegian, Swedish, Danish and Finnish your copy has, with their own speech. In English the speech is Norwegian.
- Play against the computer, or against friends on the same machine in a hot seat. Online play, for up to four, is new: it has been tried between Windows, macOS and Linux by an automatic test, but not yet by people.
- The original's films, music and speech, from your own copy. The new look has films of its own.
- A few comforts of its own: an autosave every month, quick save and quick load, wide windows, and a window that comes back as you left it.

## Screenshots

| | Classic | New |
| --- | --- | --- |
| The chart | ![The chart with a fleet's card, classic look](docs/screenshots/chart-classic.jpg) | ![The chart with a fleet's card, new look](docs/screenshots/chart-ny.jpg) |
| A harbor | ![London's harbor, classic look](docs/screenshots/harbor-classic.jpg) | ![London's harbor, new look](docs/screenshots/harbor-ny.jpg) |
| The town | ![London's town and its lots, classic look](docs/screenshots/town-classic.jpg) | ![London's town and its lots, new look](docs/screenshots/town-ny.jpg) |
| The kontor | ![The kontor, where goods are traded, classic look](docs/screenshots/kontor-classic.jpg) | ![The kontor, where goods are traded, new look](docs/screenshots/kontor-ny.jpg) |
| A sea battle | ![A sea battle, classic look](docs/screenshots/battle-classic.jpg) | ![A sea battle, new look](docs/screenshots/battle-ny.jpg) |

## Getting started

You need your own copy of the original, version 1.3, in any of its Nordic editions: the Norwegian *Havets Hersker*, the Swedish *Havets Vargar*, the Danish *Havets Herre* or the Finnish *Merien Valtias*. The disc itself will do, or an image of it (`.iso`, or `.cue` with `.bin`), or a folder it is copied to or installed in. The German *Herrscher der Meere* will not do. The game reads your copy once, on its first start, and changes nothing in it.

**Which copy to look for:** the Swedish box, *Havets Vargar*. Its disc holds Norwegian, Swedish, Danish and Finnish, each with its own speech, and it is the one the four languages are tried with. The game is long gone from the shops, but copies turn up second-hand, on Tradera in Sweden and FINN in Norway for example. The disc is version 1.3.980317, as [Redump describes it](http://redump.org/disc/124979/).

1. Download the file for your system from the [latest release](https://github.com/second-voyage/havets-hersker/releases/latest) and unpack it: Windows, macOS (Apple Silicon and Intel) or Linux. Or install it through [RecompLauncher](https://recomplauncher.com/game/havets-hersker), which keeps it up to date.
2. Start it and point at your copy, or drop it on the window. Reading it takes some seconds.
3. Your graphics card then sharpens the pictures of the classic look, which takes a minute or two and can go on another day.

### Playing

- The game starts in English. For another language, press it on the first screen, or open **Settings** on the start menu and turn **Language**. The game has the languages that are in your copy.
- **Another copy ...** on the same board leads back to the first screen, to point at another copy, such as one with more languages.
- **Graphics** on the same board switches between the looks classic and new.
- The start menu shows the version at its foot, and says when a newer one is out: click that line, and the game downloads it, puts it in the old one's place and starts again. For this the game asks GitHub once each time it starts, and sends nothing about you. To turn it off, put `look_for_new=false` under `[REMAKE]` in `setup.ini`, which is in `~/Library/Application Support/Godot/app_userdata/Havets Hersker` on macOS, `%APPDATA%\Godot\app_userdata\Havets Hersker` on Windows and `~/.local/share/godot/app_userdata/Havets Hersker` on Linux. RecompLauncher brings new versions itself, so there the game does not ask.
- F1 opens the help at the page about where you are, and F3 searches it. New to the game? Its page Kom i gang (Getting Started) takes you from the start menu to your first profit.
- F5 saves quickly and F9 loads that save. F11 switches fullscreen. F2 switches a status line at the foot of the screen.

A game controller plays it too:

| | |
| --- | --- |
| Left stick | The pointer. Hold the right trigger to move it slowly |
| A | Click, and hold for what the mouse button is held for |
| X | Right click: the information book |
| B | Back (Escape) |
| Y | The wheel: starts and stops the time |
| Left and right shoulder | Slower and faster, on the chart and in a battle |
| D-pad | On the chart, from fleet to fleet and harbor to harbor |
| Right stick | Scrolls a list, and the sea in a battle |
| Left trigger | Shift, for choosing more than one ship |
| Start | Pause |
| Back | The help (F1) |

Letters come up on the screen where a name is typed. In a battle between two players at one machine, a second controller plays the right half.

### From source

1. Install [Godot 4.8](https://godotengine.org/download) (the standard build).
2. Clone the repository. It is a large clone, as the art of the new look is in it.

   ```bash
   git clone https://github.com/second-voyage/havets-hersker.git
   ```

3. Open `project.godot` in Godot. The first time, Godot imports the art, which takes a while.
4. Press the Play button at the top right (Run Project).
5. The first time, the game asks for your copy, as above.

Or from a terminal, where `godot` is the Godot program (on macOS `/Applications/Godot.app/Contents/MacOS/Godot`):

```bash
godot --headless --path . --import   # once, and again after pulling new art
godot --path .
```

### Building the game

Project → Export in Godot has presets for macOS, Windows and Linux, which write to `builds/`; they need Godot's export templates for 4.8. Run `tools/fetch-webrtc.sh` first, or the exported game cannot play online by code. An exported game asks for a copy as above.

## The original

*Herrscher der Meere* was designed by Jens Peter Evers and Matthias Koranda and produced by Attic Entertainment Software in 1997. Target Games produced the Scandinavian edition. This remake is a fan project and is not connected to them.

## Development

How the project is laid out, how to run the tests, and how the original's files become the game's is in [DEVELOPMENT.md](DEVELOPMENT.md).

## License

The remake is free software under the GNU General Public License, version 3 ([LICENSE](LICENSE)). The parts by others keep their own licenses; they are named in [CREDITS.md](CREDITS.md), with everybody who made something for it. The original game and its files belong to their owners and are not covered by this.
