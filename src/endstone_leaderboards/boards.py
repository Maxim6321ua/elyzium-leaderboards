"""Board texts. Pure functions: rows in, nametag text out (no Endstone here, easy to test).

The text is the nametag of an invisible entity in front of the panel. Bedrock centres every line,
so rows are kept short. No emoji: the Minecraft font has no glyphs for them.
"""

import sqlite3

PLACE = {1: "§e", 2: "§f", 3: "§6"}   # gold, silver, bronze; the rest grey
KINDS = ("balance", "kills", "arena")


def num(value: int) -> str:
    return f"{int(value):,}".replace(",", " ")


def name_cut(name: str, limit: int = 16) -> str:
    return name if len(name) <= limit else name[: limit - 1] + "."


def _rows(entries: list[str], size: int) -> list[str]:
    lines = []
    for place in range(1, size + 1):
        colour = PLACE.get(place, "§7")
        if place <= len(entries):
            lines.append(f"{colour}§l{place}. §r{entries[place - 1]}")
        else:
            lines.append(f"§8{place}. -")
    return lines


def balance_text(rows: list[tuple[str, int, int, int]], rate: dict[str, int], size: int = 10) -> str:
    """rows: [(name, iron, gold, diamond)] in any order."""
    valued = sorted(
        ((n, i * rate["iron"] + g * rate["gold"] + d * rate["diamond"]) for n, i, g, d in rows),
        key=lambda item: item[1],
        reverse=True,
    )
    entries = [f"§f{name_cut(n)} §8- §e{num(v)}" for n, v in valued if v > 0][:size]
    head = [
        "§l§dТОП БАЛАНСУ §r§8| §l§dTOP BALANCE",
        f"§7у залізі / in iron: §6\ue301 {rate['gold']}§7, §b\ue302 {rate['diamond']}",
        "",
    ]
    return "\n".join(head + _rows(entries, size))


def kills_text(rows: list[tuple[str, int, int]], size: int = 10) -> str:
    """rows: [(name, kills, deaths)] already sorted."""
    entries = []
    for n, kills, deaths in rows[:size]:
        kd = kills / deaths if deaths else float(kills)
        entries.append(f"§f{name_cut(n)} §8- §c{kills}§7/§8{deaths} §7K/D {kd:.1f}")
    head = ["§l§cТОП ВБИВЦЬ §r§8| §l§cTOP KILLERS", "§7вбивства / смерті §8| §7kills / deaths", ""]
    return "\n".join(head + _rows(entries, size))


def arena_text(rows: list[tuple[str, int, int]], total_waves: int, size: int = 10) -> str:
    """rows: [(name, best_wave, wins)] already sorted."""
    entries = [
        f"§f{name_cut(n)} §8- §b{wave}/{total_waves} §8| §a{wins} W" for n, wave, wins in rows[:size]
    ]
    head = ["§l§bТОП АРЕНИ §r§8| §l§bTOP ARENA", "§7хвиля / wave §8| §aW §7= перемоги / wins", ""]
    return "\n".join(head + _rows(entries, size))


def read_balances(path: str) -> list[tuple[str, int, int, int]]:
    """Economy accounts, read-only (same query as the site's stats export)."""
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=2)
    try:
        rows = con.execute("SELECT name, iron, gold, diamond FROM accounts").fetchall()
    finally:
        con.close()
    return [(str(r[0]), int(r[1] or 0), int(r[2] or 0), int(r[3] or 0)) for r in rows]
