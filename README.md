# AquaSpide 🕷️💧

A Windows desktop hydration companion. After 2 hours of *active* computer use,
a cute web-slinging hero drops from the top of your screen, says something
funny, and reminds you to drink water.

## Features
- Smart active-usage tracking (idle, lock and sleep time are not counted)
- Transparent always-on-top overlay that never steals keyboard focus
- Randomized dialogue in several styles (flirty, funny, friendly, sarcastic)
- Buttons: I Drank Water / Remind Me Later / Dismiss, with reactions
- Hydration log in a local SQLite database, fully offline

## Run it
Requires Windows and Python 3.10+.

    python -m venv .venv
    .venv\Scripts\activate
    python -m pip install -r requirements.txt
    python main.py

Use `python main.py --fast` for a 1-minute test interval.

## Tech
Python, PySide6 (Qt), SQLite, Windows APIs via ctypes.

## Status
In development. Dashboard, settings, autostart and packaging are next.

The hero is an original character drawn in code.