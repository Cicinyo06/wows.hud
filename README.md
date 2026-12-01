# ApproxAngleHUD (v1.0.0)

Standalone 2D visual angle indicator for World of Warships built exclusively with official ModsAPI (`API_v1.0`) and Unbound 2.

## Features

- **Approximate Visual Angle Indicator:** Displays a rotating hull orientation pointer and 3-tier color status (`BROADSIDE`, `ANGLED`, `STEEP`) for the locked spotted target and your own ship, without displaying exact numeric degree values.
- **Target & Flight Info:** Shows locked target tier, ship name, shell flight time, and distance.
- **11 EU Languages:** Auto-detects the client language (`en`, `tr`, `de`, `fr`, `pl`, `es`, `it`, `cs`, `nl`, `uk`, `ru`) with an in-battle language button (`Ctrl + Click [LANG]`) and hotkey (`Alt + L`).
- **Draggable Panel:** Hold `Ctrl` + Left-Click & Drag to move anywhere on screen (`Shift` snaps to a 20px grid). Normal combat stays click-through (`hitTest = false`).
- **Standalone:** Works on a clean `res_mods` folder with zero third-party modpack dependencies.

## Fair Play Compliance

- 2D Unbound 2 HUD panel only (no 3D world drawing, no hitboxes, no X-ray overlays).
- Uses only official WoWS `ModsAPI` (`API_v1.0`) and standard `Unbound 2` components for spotted targets.
- No exact numeric degree readout.
- No external memory reading, binary injection, or network calls.
- 100% open-source plain `.py`, `.unbound`, and `.xml` files (no compiled `.pyc` or obfuscated code).

## Installation

1. Close World of Warships.
2. Extract the archive and copy the `res_mods` folder into `World_of_Warships/bin/<build_number>/` (merge folders when prompted).
3. Launch the game.

If you already use another mod that edits `gui/battle_elements.xml`, keep your existing file and add this single element inside `<elementList>` after `MainHud`:

```xml
<element class="lesta.unbound2.UbElement" elementName="ApproxAngleHUD" name="unbound2ApproxAngleHUD">
    <properties hitTest="true"/>
</element>
```

## Controls

- `Ctrl + Left-Click & Drag` - Move panel (`Shift` snaps to 20px grid)
- `Ctrl + Click [LANG]` or `Alt + L` - Cycle UI language
- `Alt + H` - Toggle panel visibility
- `Alt + Arrow Keys` - Fine-tune position (`Shift` for larger step)
- `Alt + R` - Reset position to default

Position, visibility, and language settings are saved locally inside the mod directory.

## License

MIT — see [LICENSE](LICENSE).
