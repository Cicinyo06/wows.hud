# TacticalCitadelHUD

Standalone 2D battle HUD mod for World of Warships built with official ModsAPI (`API_v1.0`) and Unbound 2.

## Features

- Target and self relative angle display (`0°-90°`) with bounce/RNG/pen color thresholds
- Live shell flight time and target distance
- Bow/stern plating, icebreaker info, and `14.3` AP overmatch calculation
- Static citadel aiming reference (131 ship-specific entries, nation+class rules, and 1,278 ship code mappings)
- Auto-detected UI language across 11 EU languages (`en`, `tr`, `de`, `fr`, `pl`, `es`, `it`, `cs`, `nl`, `uk`, `ru`)
- No third-party dependencies (works on a clean `res_mods` folder)

## Install

1. Close World of Warships.
2. Copy the `res_mods` folder into `World_of_Warships/bin/<build_number>/`.
3. Launch the game.

If you already use another mod that edits `gui/battle_elements.xml`, keep yours and add this entry inside `<elementList>`:

```xml
<element class="lesta.unbound2.UbElement" elementName="TacticalCitadelHUD" name="unbound2TacticalCitadelHUD">
    <properties hitTest="true"/>
</element>
```

## Controls

- `Ctrl + Left-Click & Drag` - Move panel (`Shift` snaps to 20px grid)
- `Ctrl + Click [LANG]` or `Alt + L` - Switch language
- `Alt + H` - Toggle visibility
- `Alt + Arrow Keys` - Nudge position (`Shift` for larger step)
- `Alt + R` - Reset position

Settings are saved to `res_mods/PnFMods/TacticalCitadelHUD/config.json`.

## License

MIT
