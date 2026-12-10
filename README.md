# I acknowledge the use of Claude (Opus 5.5, Anthropic, https://claude.ai/) to review a draft of my work and provide feedback

# Gym Tracker

A Python application for logging gym workouts, tracking personal bests and estimating
one-rep maxes. It comes in two versions with the same features:

- a **text-based (command-line) version**, `cli.py`
- a **GUI version** built with Tkinter, `gui.py`

Both versions are front ends over one shared module, `core.py`, which holds all the data
handling, validation, calculations and file reading and writing.

Built for CSC-44102 Foundations of Programming and Software Engineering, Keele University.

## Features

- **Log a workout** from a list of 63 exercises across 15 muscle groups, with the weight
  and reps of every set. The date and time are recorded automatically.
- **Save and load** the workout history (stored as JSON in `data/workouts.json`).
- **View, edit and delete** saved workouts: edit or delete a set, add sets or exercises,
  remove an exercise, or delete a whole workout (with confirmation).
- **Search** by exercise name, muscle group or date range, and **sort** by date or total
  volume (using a hand-written merge sort).
- **Personal bests**: the best set (weight x reps) for every exercise, recalculated after
  every change.
- **Estimated one-rep max** using the Epley formula, from sets of 1-10 reps.
- **Input validation** everywhere: invalid input shows an error message and never crashes
  the program.

| Input | Allowed values |
|---|---|
| Weight | 0-1000 kg, decimals allowed (0 kg for bodyweight exercises) |
| Reps | Whole number, 1-100 |
| Dates (search) | `YYYY-MM-DD` |

## Requirements

- **Python 3.10 or later** (developed with Python 3.14)
- **No extra packages.** Tkinter is part of the Python standard library, so there is no
  `requirements.txt`. To check Tkinter works, run `python -m tkinter`: a small window
  should open.

## How to install and run

1. Download or clone this repository:
   ```bash
   git clone <this repository's URL>
   cd gym_tracker
   ```
2. Run either version from inside the `gym_tracker` folder:

   | Version | Windows | macOS / Linux |
   |---|---|---|
   | Text version | `py cli.py` | `python3 cli.py` |
   | GUI version | `py gui.py` | `python3 gui.py` |
   | Tests | `py -m unittest -v test_core` | `python3 -m unittest -v test_core` |

The first time you save a workout, `data/workouts.json` is created. Delete that file to
start again with an empty history.

## Using the app

**Text version:** choose options by number from the menus. `0` goes back; `Ctrl+C` exits.

**GUI version:**
- **New workout:** choose a muscle group and exercise, enter the weight and reps, click
  **Add set**, then **Save workout**.
- **Main window:** click a workout to see its sets, then use the buttons to edit or
  delete. The **Search** buttons filter the list and **Show all** clears the search.
- **Personal bests and 1RM** opens a summary of every exercise.

## Project structure

```
gym_tracker/
├── core.py              shared logic used by both versions
├── cli.py               text-based version
├── gui.py               Tkinter GUI version
├── test_core.py         48 automated tests for core.py (unittest)
├── data/
│   └── exercises.json   the exercise list (name and muscle group)
├── report/              technical report (submitted with Assessment 1, not tracked here)
└── demo/                demo video (submitted with Assessment 1, not tracked here)
```

## Testing

`test_core.py` contains 48 tests covering every requirement with normal, boundary and
invalid cases, including a performance test (searching and sorting 1,000 workouts in
under 0.5 seconds). The tests use a temporary folder, so they never change your saved
workouts.
