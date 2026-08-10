# Post Maker — Telegram Channel Posting Bot

A Telegram bot (aiogram 3 + MongoDB) that lets users build formatted channel posts
(media + caption with rich formatting + inline buttons) and publish them instantly
or on a schedule.

## Features

- **Channel connection** — users connect their channels; the bot verifies it's an
  admin with *Post Messages* permission before saving.
- **Media** — photo, video, GIF (animation), document — with confirm/resend.
- **Formatted caption** — toolbar with bold, italic, underline, strike, code,
  quote, spoiler and links; plain text can be typed directly too.
- **Buttons** — sent as `(emoji)[name](link)(color)` lines, colors: blue / green / red.
- **Publish** — send now or schedule (exact datetime, `HH:MM`, or `in 2 hours`).
- **Scheduling** — stored in MongoDB, a background loop publishes due posts
  (survives restarts), cancellable from the Scheduled Posts menu.

## Setup

1. Create a bot with [@BotFather](https://t.me/BotFather) and copy the token.
2. Install Python 3.10+ (developed on 3.14) and MongoDB (local or
   [Atlas](https://www.mongodb.com/atlas) connection string).
3. Install dependencies:

   ```
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt    # Windows
   # or: source .venv/bin/pip install -r requirements.txt   # Linux/macOS
   ```

4. Configure:

   ```
   copy .env.example .env
   ```

   Fill in `BOT_TOKEN` (required), `MONGO_URI`, `TZ` (e.g. `Asia/Kolkata` for
   schedule times).

5. Run:

   ```
   .venv\Scripts\python -m bot.main     # Windows
   ```

6. Add the bot as **admin** in your channel (enable *Post Messages*),
   then in the bot tap **Connect Channel** and send the channel link/username or
   forward a message from the channel.

## Button format

One button per line:

```
(🎉)[Visit Site](https://example.com)(blue)
(🛒)[Buy Now](https://shop.com)(green)
(⚠️)[Warning](https://alert.com)(red)
```

## Project layout

```
bot/
  main.py          # entrypoint (polling + scheduler task)
  config.py        # env settings
  database.py      # MongoDB layer (users, channels, drafts, scheduled)
  states.py        # FSM states
  utils.py         # time/button parsing, helpers
  keyboards.py     # inline keyboards
  poster.py        # media+HTML caption+buttons sending
  scheduler.py     # due-post publisher loop
  handlers/
    start.py       # menu, cancel, channels list, scheduled list
    channels.py    # connect-channel flow (admin verification)
    create_post.py # media -> caption -> buttons FSM
    actions.py     # send now / schedule / channel select / confirm
```
