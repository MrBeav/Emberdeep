# Emberdeep (Dungeon Dominion 3D)

A 3D dungeon management game for the browser, in the spirit of classic dungeon keeper games. Everything in it is original: creatures, heroes, names and art. It plays with mouse and keyboard or touch, and runs on Android phones in Chrome.

**Play:** https://castone1990-hue.github.io/Emberdeep/ (once GitHub Pages is turned on).

## The twist: ember and lanterns
Every tile your Scuttlers claim catches ember. Ember pays for your spells. On ember your creatures hit 25% harder, move faster and heal, and heroes slowly burn. Lanternbearer heroes douse ember as they walk, and doused rooms stop working until you reclaim them.

## Modes
- **Campaign:** roguelite runs of 10 depths. Depths 1 to 4 are open caverns, 5 and 6 have water, 7 is a keep surrounded by water, and 8 to 10 are lava fields. Clear a depth by burning its Sun Altar or surviving 4 raids. Between depths you pick a bargain and choose your next depth, and your best creatures come with you. Embershards buy permanent upgrades.
- **Skirmish:** a single dungeon with your choice of difficulty, starting gold, gold seams, victory condition and map seed.
- **Multiplayer:** planned. It needs a game server.

## Features
- Digging, claiming, gold and gem mining, and a hand that picks up, drops and slaps creatures
- Rooms that work once 4 or more tiles are joined: Treasury, Lair, Hatchery, Library, Training Ground, Ember Shrine, Prison and Workshop
- Rooms grow as they merge: at 16 tiles they become Great rooms with a centerpiece and a 15% bonus, and at 36 tiles Grand rooms with a bigger, animated centerpiece and a 30% bonus (more gold per Treasury tile, faster sleep, eating, research, training and prisoner conversion, more ember from Shrines and more traps per Workshop). Libraries are lined with bookshelves and big ones get a floating magical tome
- Wooden Bridges (water) and Stone Bridges (water or lava), each unlocked by research
- Four terrains: Caverns, Waterways, Flooded keep and Lava fields (pick one in Skirmish)
- 5 creatures, 5 hero types, raids that tunnel toward you, and a garrisoned hero fortress
- Research, 6 spells, prisoners who turn to your side, and traps and doors
- Scuttlers fortify the rock walls around your territory. Raiders can still break through, but it takes them about five times longer
- Fog of war: unexplored rock and hidden heroes are revealed as your Scuttlers and creatures explore
- Possession: take direct control of any of your creatures with the Possess spell. WASD or an on-screen joystick to move, click, Space or the Attack button to strike heroes or dig rock, Escape or Release to let go. It drains ember while active
- Synthesised sound effects for digging, combat, spells, traps and raids, plus adaptive music that builds as heroes close in. Volume, music and effects levels in Options, and M to mute
- Autosave, plus 3 manual save slots (Save game and Load game in the pause menu, Load game on the main menu)

## Controls
| Mouse and keyboard | Touch |
| --- | --- |
| Left click or drag: use the tool | Tap or drag: use the tool |
| Right click: drop, slap or cancel | Hand tool: tap to lift, tap floor to drop, drag to pan |
| WASD or arrows, right drag: pan | Two fingers: pan, pinch to zoom, twist to rotate |
| Q and E: rotate. Wheel, Z and X: zoom | Tap the minimap to jump |
| H, B, T, V: Hand, Slap, Dig, Sell. Tab and 1 to 9: panels | |
| Space: pause. Escape: menu. M: mute | |

## Tech
`index.html` plus models in `assets/models/`. Uses [Three.js r128](https://threejs.org/) and its GLTFLoader from a CDN. There is no build step. If the models can't load, the game falls back to its built-in shapes.

**Play locally:** model files can't load from `file://`, so serve the folder instead, for example with `python3 -m http.server`, then open `http://localhost:8000`.

## Credits
3D models by Kay Lousberg (KayKit Dungeon Remastered, Adventurers and Skeletons packs), released under CC0. See `assets/models/LICENSE.md`.

## Optional: Stylized Dungeon Modular Kit
If the files from the free *Stylized Dungeon Modular Kit* by Nickben12 are placed in `assets/kit/`, the game uses them for fortified and fortress walls, arched doorways and doors, wall torches, workshop tables and crates, prison bones and mine plates. Its licence does not allow the files to be redistributed, so they are not in this repo, and the game falls back to its own pieces without them.

## Backup
The branch `backup/pre-models` holds the version from before the models were added.
