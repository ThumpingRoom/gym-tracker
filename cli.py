# I acknowledge the use of Claude (Opus 5.5, Anthropic, https://claude.ai/) to review a draft of my work and provide feedback

import core


def ask_yes_no(prompt):
    while True:
        answer = input(f"{prompt} (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please enter y or n.")


def choose_from(options, title):
    print(f"\n{title}")
    for number, option in enumerate(options, start=1):
        print(f"  {number}. {option}")
    print("  0. Back")

    while True:
        choice = input("> ").strip()
        if choice.isdigit():
            number = int(choice)
            if number == 0:
                return None
            if 1 <= number <= len(options):
                return number - 1
        print(f"Please enter a number from 0 to {len(options)}.")


def pick_exercise(exercise_list):
    groups = core.get_muscle_groups(exercise_list)
    while True:
        group_index = choose_from(groups, "Choose a muscle group:")
        if group_index is None:
            return None

        group = groups[group_index]
        names = core.exercise_names_in_group(exercise_list, group)
        exercise_index = choose_from(names, f"{group} exercises:")
        if exercise_index is not None:
            return names[exercise_index]


def log_sets(workout, exercise_name):
    set_number = len(core.find_exercise(workout, exercise_name)["sets"]) + 1
    while True:
        print(f"\n{exercise_name} - set {set_number}")
        weight = input("  Weight (kg): ")
        reps = input("  Reps: ")
        try:
            core.add_set(workout, exercise_name, weight, reps)
        except ValueError as error:
            print(f"  Error: {error} Please try again.")
            continue

        print(f"  Set {set_number} logged.")
        set_number += 1
        if not ask_yes_no("Add another set?"):
            return


def print_workout(workout):
    print(f"Date: {workout['date']}")
    lines, _ = core.workout_lines(workout)
    for line in lines:
        print(f"  {line}")


def start_workout(history, exercise_list):
    workout = core.create_workout()
    print(f"\nNew workout started ({workout['date']}).")

    while True:
        print("\n--- Current workout ---")
        if workout["exercises"]:
            print_workout(workout)
        else:
            print("No exercises yet.")
        print("\n1. Add exercise")
        print("2. Finish and save")
        print("3. Cancel workout")
        choice = input("> ").strip()

        if choice == "1":
            name = pick_exercise(exercise_list)
            if name is None:
                continue
            try:
                core.add_exercise(workout, name, exercise_list)
            except ValueError as error:
                print(f"Error: {error}")
                continue
            log_sets(workout, name)

        elif choice == "2":
            try:
                core.save_workout(history, workout)
            except (ValueError, OSError) as error:
                print(f"Error: {error}")
                continue
            print(f"\nWorkout saved ({workout['date']}).")
            return

        elif choice == "3":
            if ask_yes_no("Discard this workout?"):
                print("Workout discarded.")
                return

        else:
            print("Please enter 1, 2 or 3.")


def view_history(history):
    if not history:
        print("\nNo workouts saved yet.")
        return

    print(f"\n=== Workout history ({len(history)} saved) ===")
    for number, workout in enumerate(reversed(history), start=1):
        print(f"\nWorkout {number}")
        print_workout(workout)


def describe_workout(workout):
    names = ", ".join(exercise["name"] for exercise in workout["exercises"])
    return f"{workout['date']} - {names}"


def pick_workout(history, title):
    if not history:
        print("\nNo workouts saved yet.")
        return None

    newest_first = list(reversed(history))
    choice = choose_from([describe_workout(w) for w in newest_first], title)
    if choice is None:
        return None
    return len(history) - 1 - choice


def pick_exercise_in(workout, title):
    names = [exercise["name"] for exercise in workout["exercises"]]
    choice = choose_from(names, title)
    return None if choice is None else names[choice]


def pick_set(workout, exercise_name):
    sets = core.find_exercise(workout, exercise_name)["sets"]
    labels = [f"{core.format_weight(s['weight'])} kg x {s['reps']}" for s in sets]
    return choose_from(labels, f"{exercise_name} - choose a set:")


def edit_one_set(history, index, workout):
    name = pick_exercise_in(workout, "Which exercise?")
    if name is None:
        return
    set_index = pick_set(workout, name)
    if set_index is None:
        return

    current = core.find_exercise(workout, name)["sets"][set_index]
    print("Press Enter to keep the current value.")
    weight = input(f"  Weight (kg) [{core.format_weight(current['weight'])}]: ").strip()
    reps = input(f"  Reps [{current['reps']}]: ").strip()
    try:
        core.edit_set(history, index, name, set_index,
                      weight or current["weight"], reps or current["reps"])
    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        return
    print("Set updated.")


def delete_one_set(history, index, workout):
    name = pick_exercise_in(workout, "Which exercise?")
    if name is None:
        return
    set_index = pick_set(workout, name)
    if set_index is None:
        return
    if not ask_yes_no("Delete this set?"):
        return
    try:
        core.delete_set(history, index, name, set_index)
    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        return
    print("Set deleted.")


def add_sets_to_existing(history, workout):
    name = pick_exercise_in(workout, "Add sets to which exercise?")
    if name is None:
        return
    log_sets(workout, name)
    save_changes(history)


def add_exercise_to_existing(history, workout, exercise_list):
    name = pick_exercise(exercise_list)
    if name is None:
        return
    try:
        core.add_exercise(workout, name, exercise_list)
    except ValueError as error:
        print(f"Error: {error}")
        return
    log_sets(workout, name)
    save_changes(history)


def remove_one_exercise(history, index, workout):
    name = pick_exercise_in(workout, "Remove which exercise?")
    if name is None:
        return
    if not ask_yes_no(f"Remove {name} and all its sets?"):
        return
    try:
        core.remove_exercise(history, index, name)
    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        return
    print(f"{name} removed.")


def save_changes(history):
    try:
        core.save_history(history)
    except OSError as error:
        print(f"Error: could not save changes ({error}).")
        return
    print("Changes saved.")


def edit_workout(history, exercise_list):
    index = pick_workout(history, "Edit which workout?")
    if index is None:
        return

    while True:
        workout = history[index]
        print("\n--- Editing workout ---")
        print_workout(workout)
        print("\n1. Edit a set")
        print("2. Delete a set")
        print("3. Add sets to an exercise")
        print("4. Add an exercise")
        print("5. Remove an exercise")
        print("0. Done")
        choice = input("> ").strip()

        if choice == "1":
            edit_one_set(history, index, workout)
        elif choice == "2":
            delete_one_set(history, index, workout)
        elif choice == "3":
            add_sets_to_existing(history, workout)
        elif choice == "4":
            add_exercise_to_existing(history, workout, exercise_list)
        elif choice == "5":
            remove_one_exercise(history, index, workout)
        elif choice == "0":
            return
        else:
            print("Please enter a number from 0 to 5.")


def delete_workout(history):
    index = pick_workout(history, "Delete which workout?")
    if index is None:
        return

    print()
    print_workout(history[index])
    if not ask_yes_no("Delete this whole workout? This cannot be undone."):
        return
    try:
        core.delete_workout(history, index)
    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        return
    print("Workout deleted.")


def print_results(workouts, title):
    if not workouts:
        print(f"\n{title}: no matching workouts.")
        return

    print(f"\n=== {title} ({len(workouts)} found) ===")
    for number, workout in enumerate(workouts, start=1):
        print(f"\nResult {number} - volume {core.format_weight(core.workout_volume(workout))} kg")
        print_workout(workout)


def search_and_sort(history, exercise_list):
    if not history:
        print("\nNo workouts saved yet.")
        return

    while True:
        print("\n--- Search / sort ---")
        print("1. Search by exercise name")
        print("2. Search by muscle group")
        print("3. Search by date range")
        print("4. Sort by date (newest first)")
        print("5. Sort by date (oldest first)")
        print("6. Sort by total volume (highest first)")
        print("0. Back")
        choice = input("> ").strip()

        try:
            if choice == "1":
                text = input("Exercise name (or part of it): ")
                newest_first = core.sort_workouts(core.search_by_exercise(history, text))
                print_results(newest_first, f"Workouts with '{text.strip()}'")
            elif choice == "2":
                groups = core.get_muscle_groups(exercise_list)
                group_index = choose_from(groups, "Choose a muscle group:")
                if group_index is not None:
                    group = groups[group_index]
                    matches = core.search_by_muscle_group(history, group, exercise_list)
                    print_results(core.sort_workouts(matches), f"Workouts with {group}")
            elif choice == "3":
                print("Dates as YYYY-MM-DD. Leave blank for no limit.")
                start = input("From: ")
                end = input("To: ")
                matches = core.search_by_date_range(history, start, end)
                print_results(core.sort_workouts(matches), "Workouts in date range")
            elif choice == "4":
                print_results(core.sort_workouts(history, "date", True), "Newest first")
            elif choice == "5":
                print_results(core.sort_workouts(history, "date", False), "Oldest first")
            elif choice == "6":
                print_results(core.sort_workouts(history, "volume", True), "Highest volume first")
            elif choice == "0":
                return
            else:
                print("Please enter a number from 0 to 6.")
        except ValueError as error:
            print(f"Error: {error}")


def show_personal_bests(history):
    lines = core.personal_best_lines(history)
    if not lines:
        print("\nNo workouts saved yet.")
        return

    print("\n=== Personal bests ===")
    print("PB = highest weight x reps in one set. "
          f"1RM = Epley estimate from sets of 1-{core.MAX_REPS_FOR_1RM} reps.")
    for line in lines:
        print(line if line.startswith(" ") else f"\n{line}")


def main():
    try:
        exercise_list = core.load_exercises()
        history = core.load_history()
    except ValueError as error:
        print(f"Could not start: {error}")
        return

    while True:
        print("\n=== Gym Tracker ===")
        print("1. Start new workout")
        print("2. View history")
        print("3. Edit a workout")
        print("4. Delete a workout")
        print("5. Search / sort history")
        print("6. Personal bests and 1RM")
        print("7. Exit")
        choice = input("> ").strip()

        if choice == "1":
            start_workout(history, exercise_list)
        elif choice == "2":
            view_history(history)
        elif choice == "3":
            edit_workout(history, exercise_list)
        elif choice == "4":
            delete_workout(history)
        elif choice == "5":
            search_and_sort(history, exercise_list)
        elif choice == "6":
            show_personal_bests(history)
        elif choice == "7":
            print("Goodbye!")
            return
        else:
            print("Please enter a number from 1 to 7.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nExiting.")
