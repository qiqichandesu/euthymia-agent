# Euthymia — an agent that remembers why

Built during **Advent of 0G** (24–30 December 2026) on **0GM-2.0**, the
long-term-memory model on 0G. Euthymia is a personal agent whose memory
lives in the model itself: what she is told in one session, she can quote
back in a fresh session days later — and act on it with tools of her own.

## What was built, door by door

- **Door I — The Mailroom:** Euthymia got her name and a Christmas wish
  letter, saved into her memory.
- **Door II — The Toy Factory:** her first chat app (`chat.ts`), multi-turn,
  every turn logged.
- **Door III — The Library:** a long document saved into memory in one
  call past 65,536 tokens — original words kept, not a summary.
- **Door IV — The Whispering Gallery:** in a fresh session with no history,
  she quoted the wish and its date back from memory alone (Memory Card).
- **Door V — The Workbench:** coding-agent memory via `0gm-memory` —
  decisions saved, then recalled when asked *why*.
- **Door VI — The Reindeer Stables:** her own function-calling tool,
  `create_reminder_from_memory` (`tool_reminder.py`). Asked for a rule she
  had only ever been told in earlier sessions, she recalled it from memory
  and registered a reminder for herself with the tool. See
  `TRANSCRIPT-door6.md` and `data/reminders.jsonl`.
- **Door VII — The Sleigh Launch:** this repo. Ship it.

Six doors stamped, 4/4 lanterns lit, and a Golden Stamp along the way.
This launch is the seventh.

## Run it

`chat.ts` and `tool_reminder.py` call model `0gm-2.0` through the 0G
router with the campaign header `X-0G-Source-Id: advent-of-0g`. Bring your
own API key from pc.0g.ai via environment variable — no key is included
in this repo, and none should ever be committed.

> Note: whoever chats with the agent writes into the account's memory.
> Euthymia is a personal agent — she is shown here through her transcripts,
> not opened to the public.

## Why memory matters

A coding agent that remembers *why* a decision was made doesn't re-litigate
it next week. A personal agent that remembers your rules honors them
without being re-told. That is what Euthymia proved, one door at a time.
