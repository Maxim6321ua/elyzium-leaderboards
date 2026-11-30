"""Leaderboards at spawn: a decorative panel entity (elyzium:lb_panel) and in front of it an invisible
entity whose nametag is the text (elyzium:lb_text). Both come from the elysium_waypoints BP and the
elysium_leaderboards RP. Positions live in plugins/leaderboards/layout.json and are changed with /lb.
"""

import json
import math
from pathlib import Path

from endstone import Player
from endstone.command import Command, CommandSender
from endstone.event import PlayerDeathEvent, event_handler
from endstone.level import Location
from endstone.plugin import Plugin

from . import boards
from .db import Stats
from .i18n import T, tr  # noqa: F401

__all__ = ["LeaderboardsPlugin"]

# The panel turns to face every viewer (bone animation on query.camera_rotation). Two types differ only in
# the sign of that turn; /lb style a|b picks the one that looks right in game, no pack update needed.
PANELS = {"a": "elyzium:lb_panel", "b": "elyzium:lb_panel_b"}
TEXT = "elyzium:lb_text"
MARK = "elyzium_lb"


def pid(player: Player) -> str:
    return player.xuid or str(player.unique_id)


class LeaderboardsPlugin(Plugin):
    prefix = "Leaderboards"
    api_version = "0.11"
    soft_depend = ["economy", "arena"]

    commands = {
        "lb": {
            "description": "ely.cmd.lb",
            "usages": ["/lb [action: str] [value: message]"],
            "permissions": ["leaderboards.admin"],
        }
    }
    permissions = {
        "leaderboards.admin": {"description": "Ставити й налаштовувати лідерборди", "default": "op"},
    }

    def on_enable(self) -> None:
        self.save_default_config()
        config = self.config or {}
        self.size = max(3, min(10, int(config.get("size", 10))))
        self.update_seconds = max(10, int(config.get("update_seconds", 30)))
        rate = dict(config.get("rate") or {})
        self.rate = {"iron": int(rate.get("iron", 1)), "gold": int(rate.get("gold", 10)), "diamond": int(rate.get("diamond", 100))}
        self.economy_db = str(Path(self.data_folder).parent / "economy" / "economy.db")
        self.stats = Stats(Path(self.data_folder) / "stats.db")
        self.layout_path = Path(self.data_folder) / "layout.json"
        self.layout = self._load_layout()
        self.texts: dict[str, str] = {}
        self._name_warned = False
        self.register_events(self)
        self.get_command("lb").executor = self
        self.refresh_texts()
        self.server.scheduler.run_task(self, self.refresh_texts, delay=20 * self.update_seconds, period=20 * self.update_seconds)
        self.server.scheduler.run_task(self, self.keep_entities, delay=100, period=100)
        self.logger.info(f"Лідерборди: {len(self.layout['boards'])} на місцях, оновлення кожні {self.update_seconds} с")

    def on_disable(self) -> None:
        self.server.scheduler.cancel_tasks(self)
        stats = getattr(self, "stats", None)
        if stats is not None:
            stats.close()

    # ---- layout ----

    def _load_layout(self) -> dict:
        try:
            data = json.loads(self.layout_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            data = {}
        except Exception:
            self.logger.exception("Не вдалося прочитати layout.json")
            data = {}
        data.setdefault("dimension", "Overworld")
        # Height of the text entity above the panel entity; the nametag is drawn above that point.
        data.setdefault("text_offset", 0.4)
        # How far in front of the panel the text stands (blocks), so the panel never covers it.
        data.setdefault("text_forward", 0.15)
        data.setdefault("boards", {})
        data.setdefault("style", "a")
        # false = text only, no panel behind it (owner's choice 16.11.2026)
        data.setdefault("panels", True)
        return data

    @property
    def panel_type(self) -> str:
        return PANELS.get(str(self.layout.get("style", "a")), PANELS["a"])

    @staticmethod
    def _type_of(actor) -> str:
        try:
            kind = actor.type
            return str(getattr(kind, "id", None) or kind)
        except Exception:
            return ""

    def _save_layout(self) -> None:
        self.layout_path.parent.mkdir(parents=True, exist_ok=True)
        self.layout_path.write_text(json.dumps(self.layout, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- texts ----

    def refresh_texts(self) -> None:
        texts = {}
        try:
            texts["balance"] = boards.balance_text(boards.read_balances(self.economy_db), self.rate, self.size)
        except Exception:
            self.logger.exception("Лідерборд балансу: не вдалося прочитати економіку")
        try:
            texts["kills"] = boards.kills_text(self.stats.top_kills(self.size), self.size)
        except Exception:
            self.logger.exception("Лідерборд вбивств: помилка")
        arena = self._plugin("arena")
        if arena is not None:
            try:
                session = arena.session
                texts["arena"] = boards.arena_text(session.storage.top_players(self.size), len(session.waves), self.size)
            except Exception:
                self.logger.exception("Лідерборд арени: помилка")
        texts = {k: v + "\n\n§8оновлюється кожні " + str(self.update_seconds) + " с" for k, v in texts.items()}
        self.texts.update(texts)
        self.keep_entities()

    # ---- entities ----

    def _dimension(self):
        try:
            return self.server.level.get_dimension(self.layout["dimension"])
        except Exception:
            return None

    def _spots(self, board: dict) -> tuple[tuple, tuple]:
        """(panel x, y, z, yaw), (text x, y, z, yaw). Yaw 0 = facing south (+Z)."""
        x, y, z, yaw = float(board["x"]), float(board["y"]), float(board["z"]), float(board["yaw"])
        forward = float(self.layout["text_forward"])
        rad = math.radians(yaw)
        fx, fz = -math.sin(rad) * forward, math.cos(rad) * forward
        return (x, y, z, yaw), (x + fx, y + float(self.layout["text_offset"]), z + fz, yaw)

    def keep_entities(self) -> None:
        dimension = self._dimension()
        if dimension is None:
            return
        try:
            loaded = {(c.x, c.z) for c in dimension.loaded_chunks}
            actors = list(dimension.actors)
        except Exception:
            return
        found: dict[str, list] = {}
        for actor in actors:
            try:
                tags = list(actor.scoreboard_tags)
            except Exception:
                continue
            if MARK not in tags:
                continue
            for tag in tags:
                if tag.startswith("lb_"):
                    found.setdefault(tag, []).append(actor)
        wanted = set()
        for board_id, board in self.layout["boards"].items():
            if (int(math.floor(board["x"])) >> 4, int(math.floor(board["z"])) >> 4) not in loaded:
                for role in ("panel", "text"):
                    wanted.add(f"lb_{board_id}_{role}")
                continue
            panel_spot, text_spot = self._spots(board)
            roles = [("panel", self.panel_type, panel_spot)] if self.layout.get("panels", True) else []
            roles.append(("text", TEXT, text_spot))
            for role, kind, spot in roles:
                tag = f"lb_{board_id}_{role}"
                wanted.add(tag)
                mine = found.get(tag, [])
                stale = [a for a in mine if self._type_of(a) not in ("", kind)]
                for actor in stale:  # the other panel style
                    self._remove(actor)
                mine = [a for a in mine if a not in stale]
                for extra in mine[1:]:
                    self._remove(extra)
                actor = mine[0] if mine else self._spawn(dimension, kind, tag, spot)
                if actor is None:
                    continue
                self._place(actor, dimension, spot)
                if role == "text":
                    self._set_name(actor, self.texts.get(board.get("kind", board_id), "§7Завантаження..."))
        for tag, mine in found.items():
            if tag not in wanted:
                for actor in mine:
                    self._remove(actor)

    def _spawn(self, dimension, kind: str, tag: str, spot: tuple):
        x, y, z, yaw = spot
        try:
            actor = dimension.spawn_actor(Location(dimension, x, y, z, 0.0, yaw), kind)
        except Exception:
            self.logger.exception(f"Не вдалося створити {kind}")
            return None
        if actor is None:
            return None
        try:
            actor.add_scoreboard_tag(MARK)
            actor.add_scoreboard_tag(tag)
        except Exception:
            self.logger.exception("Не вдалося позначити лідерборд")
        return actor

    def _place(self, actor, dimension, spot: tuple) -> None:
        x, y, z, yaw = spot
        try:
            loc = actor.location
            if abs(loc.x - x) < 0.01 and abs(loc.y - y) < 0.01 and abs(loc.z - z) < 0.01 and abs(loc.yaw - yaw) < 0.5:
                return
            actor.teleport(Location(dimension, x, y, z, 0.0, yaw))
        except Exception:
            pass

    def _set_name(self, actor, text: str) -> None:
        try:
            if actor.name_tag != text:
                actor.name_tag = text
        except Exception:
            if not self._name_warned:
                self._name_warned = True
                self.logger.exception("Не вдалося змінити напис лідерборду")

    def _remove(self, actor) -> None:
        try:
            actor.remove()
        except Exception:
            pass

    def _plugin(self, name: str):
        try:
            plugin = self.server.plugin_manager.get_plugin(name)
        except Exception:
            return None
        return plugin if plugin is not None and plugin.is_enabled else None

    # ---- stats ----

    @event_handler
    def on_death(self, event: PlayerDeathEvent) -> None:
        victim = event.player
        killer = None
        for attr in ("actor", "damaging_actor"):
            try:
                found = getattr(event.damage_source, attr)
            except Exception:
                continue
            if isinstance(found, Player) and pid(found) != pid(victim):
                killer = found
                break
        try:
            self.stats.add(pid(victim), victim.name, deaths=1)
            if killer is not None:
                self.stats.add(pid(killer), killer.name, kills=1)
        except Exception:
            self.logger.exception("Не вдалося записати вбивство")

    # ---- admin ----

    def on_command(self, sender: CommandSender, command: Command, args: list[str]) -> bool:
        action = (args[0] if args else "status").lower()
        value = " ".join(args[1:]).strip() if len(args) > 1 else ""
        boards_ = self.layout["boards"]
        if action == "status":
            lines = [tr(sender, 'ely.leaderboards.__init__.on_command.13', self.layout['text_offset'], self.layout['text_forward'])]
            for board_id, b in boards_.items():
                lines.append(tr(sender, 'ely.leaderboards.__init__.on_command.17', board_id, b.get('kind', board_id), f"{b['x']:.1f}", f"{b['y']:.1f}", f"{b['z']:.1f}", f"{b['yaw']:.0f}"))
            lines.append(tr(sender, 'ely.leaderboards.__init__.on_command.14'))
            lines.append(tr(sender, 'ely.leaderboards.__init__.on_command.15'))
            lines.append(tr(sender, 'ely.leaderboards.__init__.on_command.16', self.layout.get('style', 'a')))
            sender.send_message("\n".join(lines))
        elif action == "place":
            if not isinstance(sender, Player):
                sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.2'))
                return True
            kind = value.lower()
            if kind not in boards.KINDS:
                sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.3'))
                return True
            loc = sender.location
            # The panel faces the admin: their yaw turned around.
            yaw = (loc.yaw + 180.0) % 360.0
            boards_[kind] = {"kind": kind, "x": round(loc.x, 2), "y": round(loc.y, 2), "z": round(loc.z, 2), "yaw": round(yaw, 1)}
            self.layout["dimension"] = loc.dimension.name
            self._save_layout()
            self.keep_entities()
            sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.1', kind))
        elif action == "remove":
            if boards_.pop(value, None) is None:
                sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.5'))
                return True
            self._save_layout()
            self.keep_entities()
            sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.4', value))
        elif action in ("offset", "forward"):
            try:
                number = float(value.replace(",", "."))
            except ValueError:
                sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.8'))
                return True
            self.layout["text_offset" if action == "offset" else "text_forward"] = max(-5.0, min(5.0, number))
            self._save_layout()
            self.keep_entities()
            sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.6', action, number))
        elif action == "style":
            if value.lower() not in PANELS:
                sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.9'))
                return True
            self.layout["style"] = value.lower()
            self._save_layout()
            self.keep_entities()
            sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.7', value.lower()))
        elif action == "panels":
            if value.lower() not in ("on", "off"):
                sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.11'))
                return True
            self.layout["panels"] = value.lower() == "on"
            self._save_layout()
            self.keep_entities()
            sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.10', 'увімкнено' if self.layout['panels'] else 'вимкнено, лише текст'))
        elif action == "refresh":
            self.refresh_texts()
            sender.send_message(tr(sender, 'ely.leaderboards.__init__.on_command.12'))
        else:
            sender.send_message("§c/lb [status|place|remove|offset|forward|refresh]")
        return True
