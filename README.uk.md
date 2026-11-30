# Лідерборди — Elyzium

[English](README.md) · **Українська**

Лідерборди на спавні: топ балансу, топ вбивств гравців (K/D) і топ арени.

## Можливості
- Текстові сутності з панелями або без
- /lb place, remove, offset, style, panels

## Встановлення
1. Відкрийте **Releases** праворуч і завантажте **`endstone_leaderboards-1.0.0-py3-none-any.whl`** з останнього релізу.
2. Скопіюйте файл `.whl` у папку `plugins/` вашого сервера [Endstone](https://github.com/EndstoneMC/endstone).
3. Перезапустіть сервер. У консолі має з’явитися `Enabling leaderboards`.

**Вимоги:** Endstone 0.11 або новіший, Bedrock Dedicated Server 1.26.60+, Python 3.10+.

### Інші плагіни Elyzium
- **elyzium-economy** — необов’язково, дає додаткові можливості
- **elyzium-arena** — необов’язково, дає додаткові можливості

## Команди
| Команда | Що робить | Використання |
|---|---|---|
| `/lb` | Лідерборди на спавні (адмін) | `/lb [action: str] [value: message]` |

## Дозволи
| Дозвіл | Що дає | За замовчуванням |
|---|---|---|
| `leaderboards.admin` | Ставити й налаштовувати лідерборди | оператори |

Дозволи видаються будь-яким плагіном дозволів (на Elyzium — [elyzium-ranks](https://github.com/Maxim6321ua/elyzium-ranks), `/rank`).

## Налаштування
Стандартний конфіг — `src/endstone_leaderboards/config.toml`; під час першого запуску він копіюється в `plugins/leaderboards/config.toml` у папці сервера (правити там, потім перезапуск). Розділи/опції верхнього рівня: `size`, `update_seconds`, `rate`.

## Мови
Усі тексти — ключі `ely.*`: гравець з українською мовою гри бачить українську, решта — англійську. Серверні тексти беруться з `lang.json`, вшитого у wheel. Форми й перекладні повідомлення чату перекладає клієнт, тож встановіть пак ресурсів **Elyzium Texts** з [elyzium-i18n](https://github.com/Maxim6321ua/elyzium-i18n) (без нього гравці бачитимуть сирі ключі на кшталт `ely.arena.title`).

## Примітки
Потрібен **elyzium-leaderboards-pack**.

## Збірка з вихідників
```bash
pip install build
python -m build --wheel   # wheel з’явиться в dist/
```

---
Приватний репозиторій Timoxa Craft Studio (TCS). Частина набору плагінів Elyzium Network.
