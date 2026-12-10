# I acknowledge the use of Claude (Opus 5.5, Anthropic, https://claude.ai/) to review a draft of my work and provide feedback

import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

import core

SORT_OPTIONS = {
    "Newest first": ("date", True),
    "Oldest first": ("date", False),
    "Highest volume": ("volume", True),
}


class ExerciseChooser(ttk.Frame):

    def __init__(self, parent, exercise_list):
        super().__init__(parent)
        self.exercise_list = exercise_list
        self.group_box = ttk.Combobox(self, state="readonly", width=14,
                                      values=core.get_muscle_groups(exercise_list))
        self.group_box.pack(side="left")
        self.exercise_box = ttk.Combobox(self, state="readonly", width=32)
        self.exercise_box.pack(side="left", padx=(6, 0))
        self.group_box.bind("<<ComboboxSelected>>", lambda event: self.show_group())
        self.group_box.current(0)
        self.show_group()

    def show_group(self):
        self.exercise_box["values"] = core.exercise_names_in_group(self.exercise_list,
                                                                   self.group_box.get())
        self.exercise_box.current(0)

    def get(self):
        return self.exercise_box.get()


def ask_set(parent, title, weight="", reps=""):
    weight = simpledialog.askstring(title, "Weight (kg):", initialvalue=weight, parent=parent)
    if weight is None:
        return None
    reps = simpledialog.askstring(title, "Reps:", initialvalue=reps, parent=parent)
    if reps is None:
        return None
    return weight, reps


def ask_exercise(parent, exercise_list):
    window = tk.Toplevel(parent)
    window.title("Choose exercise")
    window.transient(parent)
    chooser = ExerciseChooser(window, exercise_list)
    chooser.pack(padx=10, pady=10)
    chosen = []
    ttk.Button(window, text="OK",
               command=lambda: (chosen.append(chooser.get()), window.destroy())).pack(pady=(0, 10))
    window.grab_set()
    window.wait_window()
    return chosen[0] if chosen else None


class NewWorkoutWindow(tk.Toplevel):

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.workout = core.create_workout()
        self.title("New workout")

        frame = ttk.Frame(self, padding=10)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=f"Started: {self.workout['date']}").pack(anchor="w")
        self.chooser = ExerciseChooser(frame, app.exercise_list)
        self.chooser.pack(anchor="w", pady=6)

        row = ttk.Frame(frame)
        row.pack(anchor="w")
        ttk.Label(row, text="Weight (kg):").pack(side="left")
        self.weight = ttk.Entry(row, width=8)
        self.weight.pack(side="left", padx=(4, 10))
        ttk.Label(row, text="Reps:").pack(side="left")
        self.reps = ttk.Entry(row, width=6)
        self.reps.pack(side="left", padx=(4, 10))
        ttk.Button(row, text="Add set", command=self.add_set).pack(side="left")
        self.reps.bind("<Return>", lambda event: self.add_set())

        self.listbox = tk.Listbox(frame, width=50, height=12)
        self.listbox.pack(fill="both", expand=True, pady=6)
        ttk.Button(frame, text="Save workout", command=self.save).pack(side="right")
        ttk.Button(frame, text="Cancel", command=self.cancel).pack(side="right", padx=6)
        self.protocol("WM_DELETE_WINDOW", self.cancel)

    def add_set(self):
        name = self.chooser.get()
        try:
            core.validate_weight(self.weight.get())
            core.validate_reps(self.reps.get())
            if core.find_exercise(self.workout, name) is None:
                core.add_exercise(self.workout, name, self.app.exercise_list)
            core.add_set(self.workout, name, self.weight.get(), self.reps.get())
        except ValueError as error:
            messagebox.showerror("Invalid set", str(error), parent=self)
            return
        self.listbox.delete(0, "end")
        for line in core.workout_lines(self.workout)[0]:
            self.listbox.insert("end", line)
        self.reps.delete(0, "end")
        self.reps.focus_set()

    def save(self):
        try:
            core.save_workout(self.app.history, self.workout)
        except (ValueError, OSError) as error:
            messagebox.showerror("Cannot save", str(error), parent=self)
            return
        self.app.refresh(keep=self.workout)
        self.app.status.config(text=f"Workout saved ({self.workout['date']}).")
        self.destroy()

    def cancel(self):
        if self.workout["exercises"] and not messagebox.askyesno(
                "Cancel workout", "Discard this workout? It has not been saved.", parent=self):
            return
        self.destroy()


class App(tk.Tk):

    def __init__(self):
        super().__init__()
        self.title("Gym Tracker")
        try:
            self.exercise_list = core.load_exercises()
            self.history = core.load_history()
        except ValueError as error:
            self.withdraw()
            messagebox.showerror("Could not start", str(error))
            self.destroy()
            self.started = False
            return
        self.started = True
        self.search = None
        self.search_name = "All workouts"
        self.shown = []
        self.detail_keys = []

        top = ttk.Frame(self, padding=10)
        top.pack(fill="x")
        ttk.Button(top, text="New workout", command=lambda: NewWorkoutWindow(self)).pack(side="left")
        ttk.Button(top, text="Personal bests and 1RM", command=self.show_bests).pack(side="left", padx=6)
        ttk.Label(top, text="Search:").pack(side="left", padx=(20, 4))
        for text, command in [("Exercise", self.search_exercise), ("Muscle group", self.search_group),
                              ("Dates", self.search_dates), ("Show all", self.show_all)]:
            ttk.Button(top, text=text, command=command).pack(side="left", padx=2)
        ttk.Label(top, text="Sort:").pack(side="left", padx=(20, 4))
        self.sort_box = ttk.Combobox(top, state="readonly", width=15, values=list(SORT_OPTIONS))
        self.sort_box.current(0)
        self.sort_box.pack(side="left")
        self.sort_box.bind("<<ComboboxSelected>>", lambda event: self.refresh())

        self.status = ttk.Label(self, text="Ready.", relief="sunken", padding=(6, 2))
        self.status.pack(side="bottom", fill="x", padx=10, pady=(0, 10))

        left = ttk.Frame(self, padding=(10, 0))
        left.pack(side="left", fill="both", expand=True)
        self.list_label = ttk.Label(left)
        self.list_label.pack(anchor="w")
        self.workout_list = tk.Listbox(left, width=60, height=20, exportselection=False)
        self.workout_list.pack(fill="both", expand=True)
        self.workout_list.bind("<<ListboxSelect>>", lambda event: self.show_detail())
        ttk.Button(left, text="Delete workout", command=self.delete_workout).pack(anchor="w", pady=6)

        right = ttk.Frame(self, padding=(0, 0, 10, 0))
        right.pack(side="left", fill="both", expand=True)
        ttk.Label(right, text="Selected workout:").pack(anchor="w")
        self.detail = tk.Listbox(right, width=45, height=20, exportselection=False)
        self.detail.pack(fill="both", expand=True)
        buttons = ttk.Frame(right)
        buttons.pack(anchor="w", pady=6)
        for text, command in [("Edit set", self.edit_set), ("Delete set", self.delete_set),
                              ("Add set", self.add_set), ("Add exercise", self.add_exercise),
                              ("Remove exercise", self.remove_exercise)]:
            ttk.Button(buttons, text=text, command=command).pack(side="left", padx=(0, 4))

        self.refresh()

    def refresh(self, keep=None):
        if keep is None:
            keep = self.selected_workout()
        found = self.search(self.history) if self.search else self.history
        by, descending = SORT_OPTIONS[self.sort_box.get()]
        self.shown = core.sort_workouts(found, by, descending)

        self.workout_list.delete(0, "end")
        for i, workout in enumerate(self.shown):
            names = ", ".join(e["name"] for e in workout["exercises"])
            self.workout_list.insert("end", f"{workout['date']}  -  {names}")
            if workout is keep:
                self.workout_list.selection_set(i)
                self.workout_list.see(i)
        self.list_label.config(text=f"{self.search_name}: {len(self.shown)} of {len(self.history)}")
        self.show_detail()

    def set_search(self, search, name):
        try:
            search(self.history)
        except ValueError as error:
            messagebox.showerror("Invalid search", str(error))
            return
        self.search, self.search_name = search, name
        self.refresh()

    def search_exercise(self):
        text = simpledialog.askstring("Search", "Exercise name (or part of it):", parent=self)
        if text is not None:
            self.set_search(lambda h: core.search_by_exercise(h, text), f"Workouts with '{text.strip()}'")

    def search_group(self):
        groups = ", ".join(core.get_muscle_groups(self.exercise_list))
        group = simpledialog.askstring("Search", f"Muscle group ({groups}):", parent=self)
        if group is not None:
            self.set_search(lambda h: core.search_by_muscle_group(h, group, self.exercise_list),
                            f"Workouts with {group.strip()}")

    def search_dates(self):
        start = simpledialog.askstring("Search", "From (YYYY-MM-DD, blank = no limit):", parent=self)
        if start is None:
            return
        end = simpledialog.askstring("Search", "To (YYYY-MM-DD, blank = no limit):", parent=self)
        if end is not None:
            self.set_search(lambda h: core.search_by_date_range(h, start, end), "Workouts in date range")

    def show_all(self):
        self.search, self.search_name = None, "All workouts"
        self.refresh()

    def show_bests(self):
        lines = core.personal_best_lines(self.history)
        if not lines:
            messagebox.showinfo("Personal bests", "No workouts saved yet.")
            return
        window = tk.Toplevel(self)
        window.title("Personal bests and 1RM")
        text = tk.Text(window, width=85, height=25)
        text.pack(fill="both", expand=True, padx=10, pady=10)
        text.insert("end", f"PB = highest weight x reps in one set. 1RM = Epley estimate "
                           f"from sets of 1-{core.MAX_REPS_FOR_1RM} reps.\n")
        for line in lines:
            text.insert("end", (line if line.startswith(" ") else f"\n{line}") + "\n")
        text.config(state="disabled")

    def selected_workout(self):
        selection = self.workout_list.curselection()
        return self.shown[selection[0]] if selection else None

    def show_detail(self):
        workout = self.selected_workout()
        lines, self.detail_keys = core.workout_lines(workout) if workout else ([], [])
        self.detail.delete(0, "end")
        for line in lines:
            self.detail.insert("end", line)

    def get_selection(self, need_line=True, need_set=False):
        workout = self.selected_workout()
        selection = self.detail.curselection()
        line = self.detail_keys[selection[0]] if selection else (None, None)
        if workout is None or (need_line and line[0] is None) or (need_set and line[1] is None):
            thing = "a set" if need_set else "an exercise or set"
            messagebox.showwarning("Nothing selected",
                                   f"Select a workout{f', then {thing} in it' if need_line else ''}.")
            return None
        index = next(i for i, saved in enumerate(self.history) if saved is workout)
        return workout, index, line[0], line[1]

    def change(self, action, workout, message):
        try:
            action()
        except (ValueError, OSError) as error:
            messagebox.showerror("Error", str(error))
            return
        self.refresh(keep=workout)
        self.status.config(text=message)

    def edit_set(self):
        selected = self.get_selection(need_set=True)
        if selected is None:
            return
        workout, index, name, set_index = selected
        current = core.find_exercise(workout, name)["sets"][set_index]
        new = ask_set(self, f"Edit {name} set {set_index + 1}",
                      core.format_weight(current["weight"]), str(current["reps"]))
        if new:
            self.change(lambda: core.edit_set(self.history, index, name, set_index, *new),
                        workout, "Set updated.")

    def delete_set(self):
        selected = self.get_selection(need_set=True)
        if selected and messagebox.askyesno("Delete set", f"Delete {selected[2]} set {selected[3] + 1}?"):
            workout, index, name, set_index = selected
            self.change(lambda: core.delete_set(self.history, index, name, set_index),
                        workout, "Set deleted.")

    def add_set(self):
        selected = self.get_selection()
        if selected is None:
            return
        workout, _, name, _ = selected
        new = ask_set(self, f"Add set - {name}")
        if new:
            def add():
                core.add_set(workout, name, *new)
                core.save_history(self.history)
            self.change(add, workout, f"Set added to {name}.")

    def add_exercise(self):
        selected = self.get_selection(need_line=False)
        if selected is None:
            return
        workout = selected[0]
        name = ask_exercise(self, self.exercise_list)
        new = ask_set(self, f"First set - {name}") if name else None
        if new:
            def add():
                core.validate_weight(new[0])
                core.validate_reps(new[1])
                core.add_exercise(workout, name, self.exercise_list)
                core.add_set(workout, name, *new)
                core.save_history(self.history)
            self.change(add, workout, f"{name} added.")

    def remove_exercise(self):
        selected = self.get_selection()
        if selected and messagebox.askyesno("Remove exercise", f"Remove {selected[2]} and all its sets?"):
            workout, index, name, _ = selected
            self.change(lambda: core.remove_exercise(self.history, index, name),
                        workout, f"{name} removed.")

    def delete_workout(self):
        selected = self.get_selection(need_line=False)
        if selected and messagebox.askyesno("Delete workout",
                                            f"Delete the workout from {selected[0]['date']}?\n"
                                            "This cannot be undone."):
            self.change(lambda: core.delete_workout(self.history, selected[1]), None, "Workout deleted.")


if __name__ == "__main__":
    app = App()
    if app.started:
        app.mainloop()
