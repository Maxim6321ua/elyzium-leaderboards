# Leaderboards — Elyzium

Floating leaderboards at spawn: top balance, top PvP kills (K/D) and top arena.

> 🇺🇦 Лідерборди на спавні: баланс, вбивства гравців, арена

Part of the **Elyzium Network** plugin set by Timoxa Craft Studio (Minecraft Bedrock, [Endstone](https://github.com/EndstoneMC/endstone)).

## Features
- Text entities with optional panels
- /lb place, remove, offset, style, panels

## Install
1. Download `endstone_leaderboards-1.0.0-py3-none-any.whl` from the latest **Release** of this repo.
2. Put the `.whl` file into the `plugins/` folder of your Endstone server.
3. Restart the server. The config appears in `plugins/leaderboards/config.toml` (the plugin data folder) on first start.

Requirements: Endstone 0.11+, Bedrock Dedicated Server 1.26.60+, Python 3.10+.

### Works with
- elyzium-economy (optional, extra features)
- elyzium-arena (optional, extra features)

## Commands
- `/lb [action: str] [value: message]`

## Permissions
| Permission | Description | Default |
|---|---|---|
| `leaderboards.admin` | Ставити й налаштовувати лідерборди | op |

## Languages
Texts are lang keys `ely.*`: Ukrainian for players whose game is in Ukrainian, English for everyone else. Server-side texts come from the bundled `lang.json`; forms and chat texts sent as translatable keys need the **Elyzium Texts** resource pack (repo `elyzium-i18n`, or the `elyzium-leaderboards-pack` RP).
## Notes
Needs the **elyzium-leaderboards-pack**.

## Build from source
```bash
pip install build
python -m build --wheel
```
The wheel is written to `dist/`.

---
Private repository of Timoxa Craft Studio. Version 1.0.0.
