# I acknowledge the use of Claude (Opus 5.5, Anthropic, https://claude.ai/) to review a draft of my work and provide feedback

import json
import math
from datetime import datetime
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
EXERCISES_FILE = DATA_DIR / "exercises.json"
WORKOUTS_FILE = DATA_DIR / "workouts.json"


MIN_WEIGHT = 0
MAX_WEIGHT = 1000
MIN_REPS = 1
MAX_REPS = 100
MAX_REPS_FOR_1RM = 10


def load_exercises():
    try:
        with open(EXERCISES_FILE, "r", encoding="utf-8") as file:
            exercises = json.load(file)
    except FileNotFoundError:
        raise ValueError(f"Exercise list not found at {EXERCISES_FILE}.")
    except json.JSONDecodeError:
        raise ValueError("Exercise list file is corrupted (invalid JSON).")

    if not isinstance(exercises, list):
        raise ValueError("Exercise list file must contain a list of exercises.")
    return exercises


def get_muscle_groups(exercise_list):
    groups = []
    for exercise in exercise_list:
        if exercise["muscle_group"] not in groups:
            groups.append(exercise["muscle_group"])
    return groups


def exercise_names_in_group(exercise_list, group):
    return [e["name"] for e in exercise_list if e["muscle_group"] == group]


def format_weight(weight):
    return f"{weight:g}"


def workout_lines(workout):
    lines, keys = [], []
    for exercise in workout["exercises"]:
        lines.append(exercise["name"])
        keys.append((exercise["name"], None))
        for number, s in enumerate(exercise["sets"], start=1):
            lines.append(f"  Set {number}: {format_weight(s['weight'])} kg x {s['reps']}")
            keys.append((exercise["name"], number - 1))
    return lines, keys


def validate_weight(value):
    try:
        weight = float(str(value).strip())
    except ValueError:
        raise ValueError("Weight must be a number.")

    if not math.isfinite(weight):
        raise ValueError("Weight must be a real number.")
    if weight < MIN_WEIGHT:
        raise ValueError(f"Weight cannot be less than {MIN_WEIGHT} kg.")
    if weight > MAX_WEIGHT:
        raise ValueError(f"Weight cannot be more than {MAX_WEIGHT} kg.")
    return weight


def validate_reps(value):
    try:
        reps = int(str(value).strip())
    except ValueError:
        raise ValueError("Reps must be a whole number.")

    if reps < MIN_REPS:
        raise ValueError(f"Reps must be at least {MIN_REPS}.")
    if reps > MAX_REPS:
        raise ValueError(f"Reps cannot be more than {MAX_REPS}.")
    return reps


def create_workout():
    return {
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "exercises": [],
    }


def find_exercise(workout, name):
    wanted = name.strip().lower()
    for exercise in workout["exercises"]:
        if exercise["name"].lower() == wanted:
            return exercise
    return None


def add_exercise(workout, name, exercise_list):
    wanted = name.strip().lower()
    match = None
    for exercise in exercise_list:
        if exercise["name"].lower() == wanted:
            match = exercise
            break
    if match is None:
        raise ValueError(f"'{name.strip()}' is not in the exercise list.")

    if find_exercise(workout, match["name"]) is not None:
        raise ValueError(f"{match['name']} is already in this workout.")

    entry = {"name": match["name"], "sets": []}
    workout["exercises"].append(entry)
    return entry


def add_set(workout, exercise_name, weight, reps):
    exercise = find_exercise(workout, exercise_name)
    if exercise is None:
        raise ValueError(f"{exercise_name.strip()} has not been added to this workout.")

    new_set = {"weight": validate_weight(weight), "reps": validate_reps(reps)}
    exercise["sets"].append(new_set)
    return new_set


def load_history(path=None):
    if path is None:
        path = WORKOUTS_FILE
    try:
        with open(path, "r", encoding="utf-8") as file:
            history = json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        raise ValueError("Workout history file is corrupted (invalid JSON).")

    if not isinstance(history, list):
        raise ValueError("Workout history file must contain a list of workouts.")
    return history


def save_history(history, path=None):
    path = Path(path if path is not None else WORKOUTS_FILE)
    temp_path = path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(history, file, indent=2)
    temp_path.replace(path)


def save_workout(history, workout, path=None):
    if not workout["exercises"]:
        raise ValueError("A workout must contain at least one exercise.")
    for exercise in workout["exercises"]:
        if not exercise["sets"]:
            raise ValueError(f"{exercise['name']} has no sets logged.")

    history.append(workout)
    save_history(history, path)


def get_workout(history, index):
    if not 0 <= index < len(history):
        raise ValueError("That workout does not exist.")
    return history[index]


def get_set_from(workout, exercise_name, set_index):
    exercise = find_exercise(workout, exercise_name)
    if exercise is None:
        raise ValueError(f"{exercise_name.strip()} is not in this workout.")
    if not 0 <= set_index < len(exercise["sets"]):
        raise ValueError("That set does not exist.")
    return exercise, exercise["sets"][set_index]


def delete_workout(history, index, path=None):
    get_workout(history, index)
    removed = history.pop(index)
    save_history(history, path)
    return removed


def edit_set(history, workout_index, exercise_name, set_index, weight, reps, path=None):
    workout = get_workout(history, workout_index)
    _, old_set = get_set_from(workout, exercise_name, set_index)
    new_weight = validate_weight(weight)
    new_reps = validate_reps(reps)

    old_set["weight"] = new_weight
    old_set["reps"] = new_reps
    save_history(history, path)
    return old_set


def delete_set(history, workout_index, exercise_name, set_index, path=None):
    workout = get_workout(history, workout_index)
    exercise, _ = get_set_from(workout, exercise_name, set_index)

    if len(exercise["sets"]) == 1 and len(workout["exercises"]) == 1:
        raise ValueError("This is the only set in the workout. Delete the whole workout instead.")

    exercise["sets"].pop(set_index)
    if not exercise["sets"]:
        workout["exercises"].remove(exercise)
    save_history(history, path)


def remove_exercise(history, workout_index, exercise_name, path=None):
    workout = get_workout(history, workout_index)
    exercise = find_exercise(workout, exercise_name)
    if exercise is None:
        raise ValueError(f"{exercise_name.strip()} is not in this workout.")
    if len(workout["exercises"]) == 1:
        raise ValueError("This is the only exercise in the workout. Delete the whole workout instead.")

    workout["exercises"].remove(exercise)
    save_history(history, path)


def workout_volume(workout):
    total = 0
    for exercise in workout["exercises"]:
        for s in exercise["sets"]:
            total += s["weight"] * s["reps"]
    return total


def merge_sort(items, key, reverse=False):
    if len(items) <= 1:
        return list(items)

    middle = len(items) // 2
    left = merge_sort(items[:middle], key, reverse)
    right = merge_sort(items[middle:], key, reverse)

    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        left_key, right_key = key(left[i]), key(right[j])
        take_left = left_key >= right_key if reverse else left_key <= right_key
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def sort_workouts(history, by="date", descending=True):
    if by == "date":
        return merge_sort(history, key=lambda w: w["date"], reverse=descending)
    if by == "volume":
        return merge_sort(history, key=workout_volume, reverse=descending)
    raise ValueError("Sort by must be 'date' or 'volume'.")


def search_by_exercise(history, text):
    wanted = text.strip().lower()
    if not wanted:
        raise ValueError("Please enter an exercise name to search for.")

    results = []
    for workout in history:
        for exercise in workout["exercises"]:
            if wanted in exercise["name"].lower():
                results.append(workout)
                break
    return results


def search_by_muscle_group(history, group, exercise_list):
    wanted = group.strip().lower()
    names_in_group = {e["name"] for e in exercise_list if e["muscle_group"].lower() == wanted}
    if not names_in_group:
        raise ValueError(f"'{group.strip()}' is not a muscle group in the exercise list.")

    results = []
    for workout in history:
        for exercise in workout["exercises"]:
            if exercise["name"] in names_in_group:
                results.append(workout)
                break
    return results


def validate_date(text):
    text = text.strip()
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        raise ValueError(f"'{text}' is not a valid date. Use YYYY-MM-DD, e.g. 2026-12-01.")
    return parsed.strftime("%Y-%m-%d")


def search_by_date_range(history, start="", end=""):
    start = validate_date(start) if start.strip() else None
    end = validate_date(end) if end.strip() else None
    if start and end and start > end:
        raise ValueError("The start date must be on or before the end date.")

    results = []
    for workout in history:
        day = workout["date"][:10]
        if (start is None or day >= start) and (end is None or day <= end):
            results.append(workout)
    return results


def epley_one_rep_max(weight, reps):
    if reps < 1:
        raise ValueError("Reps must be at least 1.")
    if reps == 1:
        return weight
    return weight * (1 + reps / 30)


def personal_bests(history):
    oldest_first = sort_workouts(history, "date", descending=False)
    bests = {}
    for workout in oldest_first:
        for exercise in workout["exercises"]:
            for s in exercise["sets"]:
                volume = s["weight"] * s["reps"]
                current = bests.get(exercise["name"])
                if current is None or (volume, s["reps"]) > (current["volume"], current["reps"]):
                    bests[exercise["name"]] = {
                        "weight": s["weight"],
                        "reps": s["reps"],
                        "volume": volume,
                        "date": workout["date"],
                    }
    return bests


def estimate_one_rep_max(history, exercise_name):
    wanted = exercise_name.strip().lower()
    best = None
    for workout in sort_workouts(history, "date", descending=False):
        for exercise in workout["exercises"]:
            if exercise["name"].lower() != wanted:
                continue
            for s in exercise["sets"]:
                if s["weight"] <= 0 or s["reps"] > MAX_REPS_FOR_1RM:
                    continue
                estimate = epley_one_rep_max(s["weight"], s["reps"])
                if best is None or estimate > best["one_rep_max"]:
                    best = {
                        "one_rep_max": estimate,
                        "weight": s["weight"],
                        "reps": s["reps"],
                        "date": workout["date"],
                    }
    return best


def personal_best_lines(history):
    bests = personal_bests(history)
    lines = []
    for name in merge_sort(list(bests), key=lambda n: n.lower()):
        pb = bests[name]
        one_rm = estimate_one_rep_max(history, name)
        lines.append(name)
        lines.append(f"  PB:  {format_weight(pb['weight'])} kg x {pb['reps']} "
                     f"(volume {format_weight(pb['volume'])} kg) on {pb['date'][:10]}")
        if one_rm is None:
            lines.append(f"  1RM: not enough data (needs a weighted set of {MAX_REPS_FOR_1RM} reps or fewer)")
        else:
            lines.append(f"  1RM: {one_rm['one_rep_max']:.1f} kg (from {format_weight(one_rm['weight'])} kg "
                         f"x {one_rm['reps']} on {one_rm['date'][:10]})")
    return lines
