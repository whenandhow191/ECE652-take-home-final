"""Regression and edge-case tests for the ECE652 scheduler."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
import unittest

import ece_652_final as scheduler


class SchedulerTests(unittest.TestCase):
    def run_main(self, filename: str):
        output = StringIO()
        with redirect_stdout(output):
            return_code = scheduler.main([filename])
        return return_code, output.getvalue()

    def test_all_provided_workloads(self):
        expected = {
            1: "1\n0,1\n",
            2: "0\n\n",
            3: "1\n0,0,0,7,0\n",
            4: "1\n0,1,0,0\n",
            5: "1\n0,3,0,0\n",
            6: "0\n\n",
        }
        for workload, expected_output in expected.items():
            with self.subTest(workload=workload):
                return_code, output = self.run_main(
                    "workload{}.txt".format(workload)
                )
                self.assertEqual(return_code, 0)
                self.assertEqual(output, expected_output)

    def test_fractional_values_have_an_exact_hyperperiod(self):
        with TemporaryDirectory() as directory:
            workload = Path(directory, "fractional.txt")
            workload.write_text("0.5,1.5,1\n0.25,2,2\n", encoding="utf-8")
            tasks = scheduler.load_tasks(str(workload))
        self.assertEqual(scheduler.hyperperiod(tasks), 6000)

    def test_arbitrary_deadline_task_can_span_its_next_release(self):
        tasks = [
            scheduler.Task(0, 1000, 3000, 3000),
            scheduler.Task(1, 2500, 4000, 5000),
        ]
        self.assertTrue(scheduler.is_schedulable(tasks))
        self.assertEqual(scheduler.simulate_first_hyperperiod(tasks), (True, [0, 3]))

    def test_equal_deadlines_use_input_order_as_tie_breaker(self):
        tasks = [
            scheduler.Task(0, 1000, 4000, 4000),
            scheduler.Task(1, 3000, 6000, 4000),
        ]
        self.assertEqual(
            [task.index for task in scheduler.deadline_monotonic_order(tasks)],
            [0, 1],
        )
        self.assertEqual(scheduler.simulate_first_hyperperiod(tasks), (True, [0, 1]))

    def test_completion_at_a_release_is_not_a_preemption(self):
        tasks = [
            scheduler.Task(0, 1000, 2000, 2000),
            scheduler.Task(1, 1000, 4000, 5000),
        ]
        self.assertEqual(scheduler.simulate_first_hyperperiod(tasks), (True, [0, 0]))

    def test_release_at_hyperperiod_boundary_is_excluded(self):
        tasks = [
            scheduler.Task(0, 1000, 4000, 1000),
            scheduler.Task(1, 4000, 4000, 5000),
        ]
        self.assertEqual(scheduler.simulate_first_hyperperiod(tasks), (False, [0, 0]))

    def test_job_completing_exactly_at_deadline_is_feasible(self):
        tasks = [scheduler.Task(0, 2000, 5000, 2000)]
        self.assertTrue(scheduler.is_schedulable(tasks))
        self.assertEqual(scheduler.simulate_first_hyperperiod(tasks), (True, [0]))

    def test_job_remaining_at_deadline_is_infeasible(self):
        tasks = [scheduler.Task(0, 3000, 5000, 2000)]
        self.assertFalse(scheduler.is_schedulable(tasks))
        self.assertEqual(scheduler.simulate_first_hyperperiod(tasks), (False, [0]))

    def test_multiple_jobs_of_same_task_can_overlap(self):
        tasks = [
            scheduler.Task(0, 1000, 3000, 3000),
            scheduler.Task(1, 2500, 4000, 5000),
        ]
        simulated_schedulable, preemptions = scheduler.simulate_first_hyperperiod(
            tasks
        )
        self.assertTrue(simulated_schedulable)
        self.assertEqual(preemptions, [0, 3])

    def test_large_hyperperiod_finishes_in_reasonable_time(self):
        tasks = [
            scheduler.Task(0, 1, 991, 991),
            scheduler.Task(1, 1, 997, 997),
        ]
        started = perf_counter()
        result = scheduler.simulate_first_hyperperiod(tasks)
        elapsed = perf_counter() - started
        self.assertTrue(result[0])
        self.assertLess(elapsed, 2.0)

    def test_malformed_input_still_prints_exactly_two_lines(self):
        with TemporaryDirectory() as directory:
            workload = Path(directory, "invalid.txt")
            workload.write_text("1.0001,2,2\n", encoding="utf-8")
            return_code, output = self.run_main(str(workload))
        self.assertEqual(return_code, 2)
        self.assertEqual(output, "0\n\n")


if __name__ == "__main__":
    unittest.main()
