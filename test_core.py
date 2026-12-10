# I acknowledge the use of Claude (Opus 5.5, Anthropic, https://claude.ai/) to review a draft of my work and provide feedback

import json
import random
import shutil
import tempfile
import time
import unittest
from pathlib import Path

import core


def make_workout(date, *exercises):
    return {
        "date": date,
        "exercises": [
            {"name": name, "sets": [{"weight": kg, "reps": reps} for kg, reps in sets]}
            for name, sets in exercises
        ],
    }


class TempFilesTestCase(unittest.TestCase):

    def setUp(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.original_workouts_file = core.WORKOUTS_FILE
        self.original_exercises_file = core.EXERCISES_FILE
        core.WORKOUTS_FILE = self.temp_dir / "workouts.json"
        self.exercises = core.load_exercises()

    def tearDown(self):
        core.WORKOUTS_FILE = self.original_workouts_file
        core.EXERCISES_FILE = self.original_exercises_file
        shutil.rmtree(self.temp_dir)

    def sample_history(self):
        history = [
            make_workout("2026-12-01 18:00",
                         ("Barbell Bench Press", [(60, 8), (62.5, 6)]),
                         ("Deadlift", [(120, 5)])),
            make_workout("2026-12-03 18:00",
                         ("Leg Press", [(150, 10)])),
        ]
        core.save_history(history)
        return history


class TestExerciseList(TempFilesTestCase):

    def test_T01_load_exercise_list(self):
        self.assertEqual(len(self.exercises), 63)
        for exercise in self.exercises:
            self.assertIn("name", exercise)
            self.assertIn("muscle_group", exercise)

    def test_T02_missing_exercise_file(self):
        core.EXERCISES_FILE = self.temp_dir / "missing.json"
        with self.assertRaises(ValueError):
            core.load_exercises()

    def test_T03_corrupted_exercise_file(self):
        bad_file = self.temp_dir / "bad.json"
        bad_file.write_text("{ not json", encoding="utf-8")
        core.EXERCISES_FILE = bad_file
        with self.assertRaises(ValueError):
            core.load_exercises()

    def test_T04_add_exercise_ignores_case_and_spaces(self):
        workout = core.create_workout()
        entry = core.add_exercise(workout, " deadlift ", self.exercises)
        self.assertEqual(entry["name"], "Deadlift")

    def test_T05_add_exercise_not_in_list(self):
        workout = core.create_workout()
        with self.assertRaises(ValueError):
            core.add_exercise(workout, "Zumba", self.exercises)

    def test_T06_add_same_exercise_twice(self):
        workout = core.create_workout()
        core.add_exercise(workout, "Deadlift", self.exercises)
        with self.assertRaises(ValueError):
            core.add_exercise(workout, "deadlift", self.exercises)


class TestValidation(unittest.TestCase):

    def test_T07_valid_weights(self):
        cases = {"60": 60, "22.5": 22.5, " 0 ": 0, str(core.MAX_WEIGHT): core.MAX_WEIGHT}
        for text, expected in cases.items():
            with self.subTest(weight=text):
                self.assertEqual(core.validate_weight(text), expected)

    def test_T08_invalid_weights(self):
        for text in ["-0.5", "-5", str(core.MAX_WEIGHT + 1), "", "abc", "nan", "inf"]:
            with self.subTest(weight=text):
                with self.assertRaises(ValueError):
                    core.validate_weight(text)

    def test_T09_valid_reps(self):
        for text, expected in {"1": 1, "8": 8, str(core.MAX_REPS): core.MAX_REPS}.items():
            with self.subTest(reps=text):
                self.assertEqual(core.validate_reps(text), expected)

    def test_T10_invalid_reps(self):
        for text in ["0", "-3", "8.5", str(core.MAX_REPS + 1), "", "x"]:
            with self.subTest(reps=text):
                with self.assertRaises(ValueError):
                    core.validate_reps(text)


class TestBuildingWorkouts(TempFilesTestCase):

    def test_T11_log_multiple_sets(self):
        workout = core.create_workout()
        core.add_exercise(workout, "Barbell Bench Press", self.exercises)
        core.add_set(workout, "Barbell Bench Press", "60", "8")
        core.add_set(workout, "Barbell Bench Press", "62.5", "6")
        sets = core.find_exercise(workout, "Barbell Bench Press")["sets"]
        self.assertEqual(sets, [{"weight": 60, "reps": 8}, {"weight": 62.5, "reps": 6}])

    def test_T12_set_for_exercise_not_in_workout(self):
        workout = core.create_workout()
        with self.assertRaises(ValueError):
            core.add_set(workout, "Leg Press", "100", "10")

    def test_T13_invalid_set_not_added(self):
        workout = core.create_workout()
        core.add_exercise(workout, "Deadlift", self.exercises)
        with self.assertRaises(ValueError):
            core.add_set(workout, "Deadlift", "120", "0")
        self.assertEqual(core.find_exercise(workout, "Deadlift")["sets"], [])

    def test_T14_workout_date_recorded_automatically(self):
        workout = core.create_workout()
        self.assertRegex(workout["date"], r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$")

    def test_T15_save_valid_workout(self):
        history = []
        workout = core.create_workout()
        core.add_exercise(workout, "Deadlift", self.exercises)
        core.add_set(workout, "Deadlift", "120", "5")
        core.save_workout(history, workout)
        self.assertEqual(core.load_history(), [workout])

    def test_T16_save_empty_workout(self):
        history = []
        with self.assertRaises(ValueError):
            core.save_workout(history, core.create_workout())
        self.assertEqual(history, [])

    def test_T17_save_exercise_without_sets(self):
        history = []
        workout = core.create_workout()
        core.add_exercise(workout, "Deadlift", self.exercises)
        with self.assertRaises(ValueError):
            core.save_workout(history, workout)


class TestFileStorage(TempFilesTestCase):

    def test_T18_load_when_no_file(self):
        self.assertEqual(core.load_history(), [])

    def test_T19_save_and_reload(self):
        history = self.sample_history()
        self.assertEqual(core.load_history(), history)

    def test_T20_corrupted_history_file(self):
        core.WORKOUTS_FILE.write_text("{ not json", encoding="utf-8")
        with self.assertRaises(ValueError):
            core.load_history()

    def test_T21_history_file_not_a_list(self):
        core.WORKOUTS_FILE.write_text(json.dumps({"a": 1}), encoding="utf-8")
        with self.assertRaises(ValueError):
            core.load_history()

    def test_T22_no_temporary_file_left(self):
        self.sample_history()
        self.assertFalse(core.WORKOUTS_FILE.with_suffix(".tmp").exists())


class TestDelete(TempFilesTestCase):

    def test_T23_delete_workout(self):
        history = self.sample_history()
        core.delete_workout(history, 1)
        self.assertEqual(len(history), 1)
        self.assertEqual(core.load_history(), history)

    def test_T24_delete_workout_that_does_not_exist(self):
        history = self.sample_history()
        for index in (-1, 2, 99):
            with self.subTest(index=index):
                with self.assertRaises(ValueError):
                    core.delete_workout(history, index)
        self.assertEqual(len(history), 2)

    def test_T25_delete_set(self):
        history = self.sample_history()
        core.delete_set(history, 0, "Barbell Bench Press", 1)
        self.assertEqual(history[0]["exercises"][0]["sets"], [{"weight": 60, "reps": 8}])

    def test_T26_delete_last_set_removes_exercise(self):
        history = self.sample_history()
        core.delete_set(history, 0, "Deadlift", 0)
        names = [e["name"] for e in history[0]["exercises"]]
        self.assertEqual(names, ["Barbell Bench Press"])

    def test_T27_cannot_empty_a_workout(self):
        history = self.sample_history()
        with self.assertRaises(ValueError):
            core.delete_set(history, 1, "Leg Press", 0)
        with self.assertRaises(ValueError):
            core.remove_exercise(history, 1, "Leg Press")

    def test_T28_remove_exercise(self):
        history = self.sample_history()
        core.remove_exercise(history, 0, "Deadlift")
        self.assertIsNone(core.find_exercise(history[0], "Deadlift"))


class TestEdit(TempFilesTestCase):

    def test_T29_edit_set(self):
        history = self.sample_history()
        core.edit_set(history, 0, "Barbell Bench Press", 0, "65", "10")
        self.assertEqual(history[0]["exercises"][0]["sets"][0], {"weight": 65, "reps": 10})
        self.assertEqual(core.load_history(), history)

    def test_T30_edit_with_invalid_values(self):
        history = self.sample_history()
        with self.assertRaises(ValueError):
            core.edit_set(history, 0, "Barbell Bench Press", 0, "65", "0")
        self.assertEqual(history[0]["exercises"][0]["sets"][0], {"weight": 60, "reps": 8})

    def test_T31_edit_something_that_does_not_exist(self):
        history = self.sample_history()
        cases = [(5, "Deadlift", 0), (0, "Leg Press", 0), (0, "Deadlift", 3)]
        for workout_index, name, set_index in cases:
            with self.subTest(workout=workout_index, exercise=name, set=set_index):
                with self.assertRaises(ValueError):
                    core.edit_set(history, workout_index, name, set_index, "100", "5")


class TestSearchAndSort(TempFilesTestCase):

    def setUp(self):
        super().setUp()
        self.history = [
            make_workout("2026-12-01 18:00", ("Barbell Bench Press", [(60, 8)])),
            make_workout("2026-12-03 18:00", ("Leg Press", [(150, 10)])),
            make_workout("2026-12-05 09:30", ("Barbell Curl", [(30, 10)])),
        ]

    @staticmethod
    def days(workouts):
        return [w["date"][:10] for w in workouts]

    def test_T32_merge_sort_matches_builtin(self):
        random.seed(1)
        for _ in range(200):
            data = [(random.randint(0, 20), i) for i in range(random.randint(0, 40))]
            for reverse in (False, True):
                expected = sorted(data, key=lambda t: t[0], reverse=reverse)
                self.assertEqual(core.merge_sort(data, key=lambda t: t[0], reverse=reverse), expected)

    def test_T33_sort_by_date_and_volume(self):
        self.assertEqual(self.days(core.sort_workouts(self.history)),
                         ["2026-12-05", "2026-12-03", "2026-12-01"])
        self.assertEqual(self.days(core.sort_workouts(self.history, "date", False)),
                         ["2026-12-01", "2026-12-03", "2026-12-05"])
        volumes = [core.workout_volume(w) for w in core.sort_workouts(self.history, "volume")]
        self.assertEqual(volumes, [1500, 480, 300])
        self.assertEqual(self.days(self.history), ["2026-12-01", "2026-12-03", "2026-12-05"])

    def test_T34_sort_by_unknown_field(self):
        with self.assertRaises(ValueError):
            core.sort_workouts(self.history, "reps")

    def test_T35_search_by_exercise_name(self):
        self.assertEqual(self.days(core.search_by_exercise(self.history, "BARBELL")),
                         ["2026-12-01", "2026-12-05"])
        self.assertEqual(core.search_by_exercise(self.history, "zumba"), [])

    def test_T36_search_blank_name(self):
        with self.assertRaises(ValueError):
            core.search_by_exercise(self.history, "   ")

    def test_T37_search_by_muscle_group(self):
        self.assertEqual(self.days(core.search_by_muscle_group(self.history, "quads", self.exercises)),
                         ["2026-12-03"])
        with self.assertRaises(ValueError):
            core.search_by_muscle_group(self.history, "Neck", self.exercises)

    def test_T38_search_by_date_range(self):
        self.assertEqual(self.days(core.search_by_date_range(self.history, "2026-12-01", "2026-12-03")),
                         ["2026-12-01", "2026-12-03"])
        self.assertEqual(self.days(core.search_by_date_range(self.history, "2026-12-5", "")),
                         ["2026-12-05"])
        self.assertEqual(len(core.search_by_date_range(self.history)), 3)

    def test_T39_invalid_date_range(self):
        cases = [("01/12/2026", ""), ("2026-02-30", ""), ("2026-12-05", "2026-12-01")]
        for start, end in cases:
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    core.search_by_date_range(self.history, start, end)

    def test_T40_search_speed_with_1000_workouts(self):
        names = [e["name"] for e in self.exercises]
        big_history = [
            make_workout(f"2026-{1 + i % 12:02d}-{1 + i % 28:02d} 18:00",
                         (names[i % len(names)], [(50 + i % 50, 1 + i % 12)] * 3),
                         (names[(i * 7) % len(names)], [(20 + i % 30, 8)] * 3))
            for i in range(1000)
        ]
        for label, action in [
            ("search by name", lambda: core.search_by_exercise(big_history, "press")),
            ("search by date", lambda: core.search_by_date_range(big_history, "2026-03-01", "2026-06-30")),
            ("sort by volume", lambda: core.sort_workouts(big_history, "volume")),
        ]:
            with self.subTest(action=label):
                start = time.perf_counter()
                action()
                self.assertLess(time.perf_counter() - start, 0.5)


class TestPersonalBestsAndOneRepMax(TempFilesTestCase):

    def test_T41_epley_formula(self):
        self.assertEqual(core.epley_one_rep_max(100, 1), 100)
        self.assertAlmostEqual(core.epley_one_rep_max(100, 5), 116.667, places=3)
        self.assertAlmostEqual(core.epley_one_rep_max(100, 10), 133.333, places=3)
        with self.assertRaises(ValueError):
            core.epley_one_rep_max(100, 0)

    def test_T42_personal_best_highest_volume(self):
        history = self.sample_history()
        pb = core.personal_bests(history)["Barbell Bench Press"]
        self.assertEqual((pb["weight"], pb["reps"], pb["volume"]), (60, 8, 480))

    def test_T43_personal_best_tie_rules(self):
        history = [
            make_workout("2026-12-01 18:00", ("Barbell Bench Press", [(100, 6), (60, 10)])),
            make_workout("2026-12-03 18:00", ("Barbell Bench Press", [(60, 10)])),
        ]
        pb = core.personal_bests(history)["Barbell Bench Press"]
        self.assertEqual((pb["weight"], pb["reps"], pb["date"]), (60, 10, "2026-12-01 18:00"))

    def test_T44_personal_best_bodyweight(self):
        history = [make_workout("2026-12-01 18:00", ("Pull-Up", [(0, 8), (0, 12), (0, 10)]))]
        self.assertEqual(core.personal_bests(history)["Pull-Up"]["reps"], 12)

    def test_T45_personal_best_updates_after_edit_and_delete(self):
        history = [
            make_workout("2026-12-01 18:00", ("Deadlift", [(140, 5), (120, 5)])),
            make_workout("2026-12-03 18:00", ("Deadlift", [(130, 5)])),
        ]
        core.edit_set(history, 0, "Deadlift", 0, "100", "5")
        self.assertEqual(core.personal_bests(history)["Deadlift"]["weight"], 130)
        core.delete_workout(history, 1)
        self.assertEqual(core.personal_bests(history)["Deadlift"]["weight"], 120)

    def test_T46_personal_bests_empty_history(self):
        self.assertEqual(core.personal_bests([]), {})

    def test_T47_one_rep_max_uses_best_qualifying_set(self):
        history = [make_workout("2026-12-01 18:00",
                                ("Barbell Bench Press", [(60, 20), (100, 6), (90, 8)]))]
        result = core.estimate_one_rep_max(history, "barbell bench press")
        self.assertAlmostEqual(result["one_rep_max"], 120.0)
        self.assertEqual((result["weight"], result["reps"]), (100, 6))

    def test_T48_one_rep_max_not_enough_data(self):
        history = [make_workout("2026-12-01 18:00",
                                ("Pull-Up", [(0, 10)]),
                                ("Leg Press", [(150, 20)]))]
        for name in ("Pull-Up", "Leg Press", "Hack Squat"):
            with self.subTest(exercise=name):
                self.assertIsNone(core.estimate_one_rep_max(history, name))


if __name__ == "__main__":
    unittest.main(verbosity=2)
