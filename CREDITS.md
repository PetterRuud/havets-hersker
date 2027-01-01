# Credits

## The original game

*Herrscher der Meere* was designed by Jens Peter Evers and Matthias Koranda and produced by Attic Entertainment Software in 1997. Target Games produced the Nordic editions, *Havets Hersker*, *Havets Vargar*, *Havets Herre* and *Merien Valtias*. Everything that makes it the game it is comes from them: the rules, the world, the pictures, the music and the voices. None of their files are in this repository or in the downloads; the game reads them from the player's own copy. The names of everybody who made the original are in its credits, which the start menu shows from that copy.

## The remake

[PetterRuud](https://github.com/PetterRuud) started the remake and leads it: what it should do, what stays as in the original, how the new look is to be, and playing it to find what is wrong. The new look began with two pictures, of the harbor and of the town, which they made with an AI image tool.

[Claude](https://claude.com/claude-code), an AI by Anthropic, did most of the work at the keyboard under that lead:

- the code of the game, and the import from the player's copy
- finding out how the original works, which is written down in `notes/ghidra/`
- the new look's scenes, boards, maps, icons and films, made with scripts in [Blender](https://www.blender.org) and Python (`tools/blender/`, `tools/comfyui/`)
- the English of the help, and what the translation below did not have
- the remake's own words in Norwegian, Swedish, Danish and Finnish
- the tests, the builds and the documents

[Tripo](https://www.tripo3d.ai), also an AI, made these for the new look, from pictures of our own or after the original's subjects:

- the models of the ships, buildings, goods, animals and people that the scenes are rendered from
- paintings: the drawings behind the menus, and two of the information book's pictures

## The English translation

The English texts are [HenrytheSlav's translation](https://github.com/HenrytheSlav/English-translation-for-Herrscher-der-Meere-1998-) of the original, with corrections and additions of the remake's own. The translation is HenrytheSlav's work, and the license of the remake does not cover it.

## Software

| | | License |
| --- | --- | --- |
| [Godot Engine](https://godotengine.org) | runs everything | MIT |
| [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) by Xintao Wang | the network that sharpens the original's pictures | BSD 3-Clause |
| [godot-rendezvous](https://github.com/second-voyage/godot-rendezvous) by PetterRuud | play by code | MIT |
| [webrtc-native](https://github.com/godotengine/webrtc-native) by the Godot Engine contributors | the connection between two players | MIT |

webrtc-native ships as a library beside the program and contains [libdatachannel](https://github.com/paullouisageneau/libdatachannel) and [libjuice](https://github.com/paullouisageneau/libjuice) (Mozilla Public License 2.0), [usrsctp](https://github.com/sctplab/usrsctp) and [libsrtp](https://github.com/cisco/libsrtp) (BSD 3-Clause), [Mbed TLS](https://github.com/Mbed-TLS/mbedtls) (Apache 2.0) and [plog](https://github.com/SergiusTheBest/plog) (MIT). Their source, unchanged, is at these links.

All these licenses are in the folder `licenses/` of every download.

## Old pictures

In the new look, thirteen of the Chronik's pictures are old engravings and paintings that museums and libraries have scanned and put in the public domain, taken from [Wikimedia Commons](https://commons.wikimedia.org). Among them are the Rijksmuseum, the Yale Center for British Art, the British Museum, Houghton Library and the National Library of Poland. Every work, its maker and its source are named in `tools/comfyui/chronicle_ny/README.md`, and the files in `pictures.json` there. The two paintings in the hall of the last promotion and of the end film are the ones the original has there, Perugino's *Christ Giving the Keys to St Peter* and Veronese's *The Wedding at Cana*, from the same place (`tools/comfyui/films_ny/paintings/`). So are those in the captain's cabin of the new intro: Pieter de Hooch's *Mother Nursing Her Child* (Detroit Institute of Arts), the musicians of *The Wedding at Cana*, and a *Portrait of a Gentleman* after Thomas Gainsborough (Salford Museum and Art Gallery).

## Fonts

Both are under the SIL Open Font License 1.1, which lies beside them in `assets/fonts/`.

| | |
| --- | --- |
| EB Garamond, by the EB Garamond Project Authors | texts |
| IM FELL English, by Igino Marini | headings |

Everything else is the remake's own, under the GNU General Public License, version 3 ([LICENSE](LICENSE)).
