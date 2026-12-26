# Plan: Walking skeleton: echo bot (#3)

| | |
|---|---|
| **Issue** | #3 |
| **Spec** | specs/product.md — [v0.1 walking skeleton](../../specs/product.md#v01--foundation-local); FND-2, FND-3, FND-5, PRV-1 |
| **Mode** | Guide |
| **Status** | Done |
| **Branch** | wp/3-walking-skeleton |

## Goal

Any text sent to the bot on your laptop comes back unchanged, started by one command. Settings come from env vars, and a missing token fails loudly without leaking anything.

## Approach

Use the smallest real version of the target layout from [product.md → Module layout](../../specs/product.md#module-layout-target), so later WPs extend these files instead of moving them:

```
pyproject.toml, uv.lock, .python-version, .env.example
app/
  __init__.py
  config.py              # Settings (pydantic-settings) + load_settings()
  main.py                # entry point: asyncio.run(main())
  bot/
    __init__.py
    handlers/
      __init__.py
      echo.py            # Router with one handler (temporary)
tests/
  test_config.py         # FND-3
```

- **Toolchain:** uv and Python 3.14 ([ADR-0002](../adr/0002-use-python-3-14-and-uv.md)).
- **Runtime dependencies:** `aiogram`, `pydantic-settings`.
- **Dev dependency:** `pytest`.
- **Run command:** `uv run python -m app.main`. This needs no build backend and no console-script entry point. Add one later only if something needs it.
- **The handler goes on a `Router` in `bot/handlers/`, not directly on the `Dispatcher`.** This is the thin bot layer from the start. Onboarding (#9) later replaces this router instead of editing `main.py`.

**Rejected:** putting everything in one `bot.py`. It would be about 20 lines and fine for a demo, but #4 to #9 would then have to split it up. Starting in the target layout costs three empty `__init__.py` files.

## Tasks

- [x] 1. **Project setup.** `uv init` (app), Python 3.14 pinned, `uv add aiogram pydantic-settings`, `uv add --dev pytest`, create the `app/` packages. Done when `uv run python -c "import aiogram, pydantic_settings"` works and `uv.lock` exists. — owner: you — reqs: D-12
- [x] 2. **Settings** (after 1). `app/config.py`:
  - `Settings(BaseSettings)` reading `.env`, with `bot_token: SecretStr` (required) and `bot_mode: Literal["polling"] = "polling"`.
  - `load_settings()` catches `ValidationError`, prints **only** each error's field name and message, and exits non-zero.
  - `.env.example` with placeholders.
  - `tests/test_config.py`: a missing token gives an error naming `BOT_TOKEN`, and a test proves the token value never appears in the error output.

  Done when the tests pass. — owner: you — reqs: FND-2, FND-3, PRV-1
- [x] 3. **Echo handler** (after 1). `app/bot/handlers/echo.py`: a `Router`, and one handler filtered to text messages that sends the text back unchanged. Non-text updates match no handler and are ignored. Done when it imports cleanly and you can explain the path an update takes to reach it (learning note B). — owner: you — reqs: walking skeleton
- [x] 4. **Entry point** (after 2, 3). `app/main.py`:
  - an `async def main()` that loads settings, builds `Bot` and `Dispatcher`, includes the echo router and calls `start_polling`;
  - `asyncio.run(main())` under `if __name__ == "__main__"`;
  - `logging.basicConfig(level=INFO)`.

  Done when `uv run python -m app.main` starts, logs that polling began, and stops cleanly on Ctrl+C. — owner: you — reqs: FND-5
- [x] 5. **Docs** (after 4). README "Run locally" section (`cp .env.example .env`, token from BotFather, `uv run python -m app.main`). CLAUDE.md: fill in **Commands**, set **Status**. — owner: you — reqs: issue AC "one command"
- [x] 6. **Manual check on the laptop** (after 4). Send plain text, formatted text, a sticker and a photo, then run without `BOT_TOKEN`. Record the results in the PR. — owner: you (Claude reviews via `/wp-review`) — reqs: all

Claude's part throughout: explain each task before you start it, answer questions, review the code (fix small mistakes in place, explain design-level ones).

## Acceptance criteria → verification

| Criterion | Requirement | How we verify |
|---|---|---|
| Text comes back unchanged; non-text is ignored | walking skeleton | Manual check: plain + **formatted** text echoed; sticker and photo get no reply |
| Config read from env via pydantic-settings; `.env.example` lists every variable with placeholders | FND-2 | Code review; `.env.example` diffed against the `Settings` fields |
| Missing required setting → exit with error naming it, no secret printed | FND-3 | `tests/test_config.py`; manual run with `BOT_TOKEN` unset |
| Long polling with `BOT_MODE=polling` | FND-5 | Manual run: log shows polling start; `BOT_MODE=webhook` is rejected at startup |
| Token only in git-ignored `.env`; no secret in the repo | PRV-1 | `.gitignore` has `.env`; `git grep` for the token prefix finds nothing |
| One command runs the bot, documented | issue AC | README section; fresh `uv run python -m app.main` |

## Watch out for

- **pydantic leaks inputs in error messages.** A "field required" `ValidationError` includes `input_value=` with *all the other values it received*. If any other field is missing, that dict contains your token. That's why `load_settings()` prints only `loc` + `msg`, and why the test checks for the secret, not just the field name. `SecretStr` protects `repr()` and logs, but not this.
- **"Unchanged" includes formatting.** `message.answer(message.text)` drops bold, italic and links, because those live in `message.entities`, not in the text. Look at `message.send_copy(...)`, or pass the entities along. The manual check uses formatted text on purpose.
- **Don't block the event loop.** No `time.sleep`, `requests` or other sync I/O in handlers (learning note C).
- **Don't log message text.** PRV-3 formally lands in #8, but don't start a habit #8 has to undo. aiogram's own INFO logs show update IDs only.
- **`BOT_MODE` only allows `polling` for now.** Webhook mode is OPS-6 (v0.3). A `Literal["polling"]` makes any other value fail at startup with a clear error, instead of silently polling.
- **Over-engineering to skip:** middlewares, FSM, `DefaultBotProperties`/parse mode, a custom logging config, Docker, `[project.scripts]`. None of them is required here.
- **Temporary:** the echo router is deleted in #9.

## Learning notes

You know uv. You want depth on **aiogram** and **asyncio**. Read A and B before task 3, and C before task 4. We'll go through each at the start of its task.

### A. asyncio: the model (before tasks 3–4)

- **Coroutine.** `async def f()` doesn't run when called; it returns a coroutine object. It runs only when something awaits it or schedules it.
- **Event loop.** One thread runs one loop, and the loop switches between tasks **only at `await` points**. This is cooperative multitasking: concurrency without threads.
- **`await`** = "pause me here until this is ready, and let the loop run others meanwhile". Waiting on network I/O (Telegram's `getUpdates`, later Postgres and LLM calls) is where the bot spends nearly all its time. That's why async suits it.
- **`asyncio.run(main())`** creates the loop, runs `main()` to completion, then closes the loop. Call it once, at the program's edge. Everything inside is `async`.
- **Tasks.** `asyncio.create_task(coro)` runs a coroutine concurrently. aiogram does this per update, so two users get answered in parallel. Later, the background mistake analyzer (MST-1) needs the same idea.
- **Cancellation.** Ctrl+C cancels the running tasks: `CancelledError` is raised at their current `await`. aiogram's polling catches it and shuts down cleanly. Don't swallow `CancelledError` in your own code.
- Docs: [Coroutines and tasks](https://docs.python.org/3/library/asyncio-task.html), [Developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html) (blocking calls, debug mode).

### B. aiogram 3: how an update reaches your handler (before task 3)

```
Telegram ──getUpdates──▶ Dispatcher (root Router)
                            └─ included Routers (echo_router, later onboarding, …)
                                 └─ observer by update type: .message, .callback_query, …
                                      └─ filters (F.text) ──match──▶ handler(message)
```

- **`Bot`** is the HTTP client for the Bot API (`send_message`, …). It holds the token.
- **`Dispatcher`** is the root router plus the polling/webhook machinery. It feeds updates into the router tree.
- **`Router`** is a group of handlers. Routers are checked in the order they are included, and the **first matching handler wins**. Nothing matched means "not handled", which is how non-text messages are ignored.
- **Observers** like `router.message` pick the update type. **Filters** like `F.text` (magic filter) decide whether a handler applies. `F.text` is true only when the message has text, so stickers and photos fall through.
- **The handler** is `async def handler(message: Message)`. aiogram injects arguments by name and type annotation (`message`, later `state`, `bot`, …).
- **`message.answer(...)`** is a shortcut for `bot.send_message(chat_id=message.chat.id, ...)`.
- Docs: [Dispatcher](https://docs.aiogram.dev/en/latest/dispatcher/index.html), [Router](https://docs.aiogram.dev/en/latest/dispatcher/router.html), [Magic filters](https://docs.aiogram.dev/en/latest/dispatcher/filters/magic_filters.html), [Long polling](https://docs.aiogram.dev/en/latest/dispatcher/long_polling.html).

### C. Long polling and the blocking trap (before task 4)

- **Long polling.** `start_polling` calls Telegram's [`getUpdates`](https://core.telegram.org/bots/api#getupdates) with a timeout. Telegram holds the request open until an update arrives or the timeout ends, then aiogram asks again with the next `offset`. No public URL is needed, which is why it's the local mode (D-5).
- **Only one poller per token.** A second running copy gets `TelegramConflictError`.
- **The blocking trap.** `time.sleep(5)` in a handler freezes *every* user for 5 s, because the loop can't switch while sync code runs. Use `await asyncio.sleep(5)` and async libraries (aiohttp/httpx, asyncpg). For unavoidable sync work, use `await asyncio.to_thread(fn)`.

### D. pydantic-settings (task 2)

- [Settings management](https://docs.pydantic.dev/latest/concepts/pydantic_settings/): env var names map case-insensitively to fields, and `.env` loads through `model_config = SettingsConfigDict(env_file=".env")`.
- Real env vars win over `.env`.
- [`SecretStr`](https://docs.pydantic.dev/latest/api/types/#pydantic.types.SecretStr): call `.get_secret_value()` only at the one place it's needed (building `Bot`).

## Mode log

- 2026-11-22 — started in Guide. Toolchain settled by ADR-0002 (uv, Python 3.14). Learning focus: aiogram and asyncio in depth.
- 2026-12-26 — still Guide. On request, Claude wrote the lint tooling (ruff, pre-commit, Makefile; groundwork for FND-9) and the docs, and applied formatting and small line-length fixes.
- 2026-12-26 — closed. On request, Claude also wrote the review fixes (token validator and tests, gitleaks rule, `make help`). Manual check passed. Still open from task 3: the author's own explanation of the update path (learning note B).
