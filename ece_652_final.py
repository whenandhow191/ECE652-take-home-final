"""Deadline Monotonic scheduler simulator for the ECE652 final exam."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from heapq import heappop, heappush
from math import gcd
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple


# Workload values have precision up to 0.001.  Converting every value to an
# integer tick keeps all release, completion, and deadline comparisons exact.
TICKS_PER_TIME_UNIT = 1000


@dataclass(frozen=True)
class Task:
    """A periodic task expressed in integer ticks."""

    index: int
    execution: int
    period: int
    deadline: int


@dataclass
class Job:
    """One released job tracked by the event-driven simulation."""

    task: Task
    release: int
    job_id: int
    remaining: int


def _parse_time(value: str, line_number: int) -> int:
    """Parse one positive workload value into exact integer ticks."""

    try:
        number = Decimal(value.strip())
    except InvalidOperation as error:
        raise ValueError("invalid number on line {}".format(line_number)) from error

    scaled = number * TICKS_PER_TIME_UNIT
    if not number.is_finite() or number <= 0:
        raise ValueError("non-positive number on line {}".format(line_number))
    if scaled != scaled.to_integral_value():
        raise ValueError("more than three decimal places on line {}".format(line_number))
    return int(scaled)


def load_tasks(filename: str) -> List[Task]:
    """Load tasks in execution,period,deadline order from *filename*."""

    lines = Path(filename).read_text(encoding="utf-8-sig").splitlines()
    if not lines:
        raise ValueError("the workload is empty")

    tasks = []
    for index, line in enumerate(lines):
        fields = line.split(",")
        if len(fields) != 3:
            raise ValueError("line {} must contain three values".format(index + 1))
        execution, period, deadline = (
            _parse_time(field, index + 1) for field in fields
        )
        tasks.append(Task(index, execution, period, deadline))
    return tasks


def _lcm(left: int, right: int) -> int:
    """Return the least common multiple of two positive integers."""

    return left // gcd(left, right) * right


def hyperperiod(tasks: List[Task]) -> int:
    """Return the workload hyperperiod in integer ticks."""

    result = 1
    for task in tasks:
        result = _lcm(result, task.period)
    return result


def _ceil_div(numerator: int, denominator: int) -> int:
    """Return ceil(numerator / denominator) for positive integers."""

    return (numerator + denominator - 1) // denominator


def deadline_monotonic_order(tasks: List[Task]) -> List[Task]:
    """Return tasks from highest to lowest Deadline Monotonic priority."""

    return sorted(tasks, key=lambda task: (task.deadline, task.index))


def _completion_time(task: Task, higher_priority: List[Task], job: int) -> int:
    """Return the completion time of one job in its level-i busy period."""

    completion = (job + 1) * task.execution + sum(
        other.execution for other in higher_priority
    )
    while True:
        next_completion = (job + 1) * task.execution + sum(
            _ceil_div(completion, other.period) * other.execution
            for other in higher_priority
        )
        if next_completion == completion:
            return completion
        completion = next_completion


def is_schedulable(tasks: List[Task]) -> bool:
    """Apply exact fixed-priority response-time analysis.

    The arbitrary-deadline form checks every job of a task in its level-i
    busy period.  This is necessary because the input format does not require
    a task's relative deadline to be no greater than its period.
    """

    ordered = deadline_monotonic_order(tasks)
    for position, task in enumerate(ordered):
        higher_priority = ordered[:position]

        # A processor demand above 100% can never produce a feasible schedule.
        utilization = sum(
            (Fraction(other.execution, other.period) for other in ordered[: position + 1]),
            Fraction(0, 1),
        )
        if utilization > 1:
            return False

        # Check the first job before computing the complete busy period.  This
        # gives an early answer for many infeasible workloads.
        first_completion = _completion_time(task, higher_priority, 0)
        if first_completion > task.deadline:
            return False

        busy_period = sum(other.execution for other in ordered[: position + 1])
        while True:
            next_busy_period = sum(
                _ceil_div(busy_period, other.period) * other.execution
                for other in ordered[: position + 1]
            )
            if next_busy_period == busy_period:
                break
            busy_period = next_busy_period

        jobs_in_busy_period = _ceil_div(busy_period, task.period)
        for job in range(1, jobs_in_busy_period):
            completion = _completion_time(task, higher_priority, job)
            response_time = completion - job * task.period
            if response_time > task.deadline:
                return False
    return True


def _simulation_horizon(tasks: List[Task]) -> int:
    utilization = sum(
        (Fraction(task.execution, task.period) for task in tasks),
        Fraction(0, 1),
    )
    if utilization <= 1:
        busy_period = sum(task.execution for task in tasks)
        while True:
            next_busy_period = sum(
                _ceil_div(busy_period, task.period) * task.execution
                for task in tasks
            )
            if next_busy_period == busy_period:
                return max(hyperperiod(tasks), busy_period)
            busy_period = next_busy_period

    horizon = max(task.deadline for task in tasks)
    while True:
        demand = sum(
            0
            if horizon < task.deadline
            else ((horizon - task.deadline) // task.period + 1) * task.execution
            for task in tasks
        )
        if demand > horizon:
            return horizon
        horizon *= 2


def simulate_first_hyperperiod(tasks: List[Task]) -> Tuple[bool, List[int]]:
    """Simulate Deadline Monotonic and count preemptions in [0, H)."""

    first_hyperperiod = hyperperiod(tasks)
    end_time = _simulation_horizon(tasks)
    ordered = deadline_monotonic_order(tasks)
    priority: Dict[int, int] = {
        task.index: rank for rank, task in enumerate(ordered)
    }

    # A release entry is (release time, input index, per-task job number).
    releases: List[Tuple[int, int, int]] = []
    tasks_by_index = {task.index: task for task in tasks}
    for task in tasks:
        heappush(releases, (0, task.index, 0))

    # A ready entry is (priority rank, release time, unique job id, job).
    ready: List[Tuple[int, int, int, Job]] = []
    deadlines: List[Tuple[int, int, Job]] = []
    current: Optional[Job] = None
    preemptions = [0] * len(tasks)
    now = 0
    next_job_id = 0

    while now < end_time:
        while deadlines and deadlines[0][2].remaining == 0:
            heappop(deadlines)
        while deadlines and deadlines[0][0] <= now:
            _, _, job = heappop(deadlines)
            if job.remaining > 0:
                return False, preemptions

        while releases and releases[0][0] == now:
            release, task_index, task_job = heappop(releases)
            task = tasks_by_index[task_index]
            new_job = Job(task, release, next_job_id, task.execution)
            next_job_id += 1
            heappush(
                ready,
                (priority[task.index], new_job.release, new_job.job_id, new_job),
            )
            heappush(
                deadlines,
                (new_job.release + task.deadline, new_job.job_id, new_job),
            )

            next_release = release + task.period
            if next_release < end_time:
                heappush(releases, (next_release, task_index, task_job + 1))

        if current is not None and ready:
            waiting_priority = ready[0][0]
            if waiting_priority < priority[current.task.index]:
                interrupted_task = current.task.index
                heappush(
                    ready,
                    (
                        priority[current.task.index],
                        current.release,
                        current.job_id,
                        current,
                    ),
                )
                current = heappop(ready)[3]
                if now < first_hyperperiod:
                    preemptions[interrupted_task] += 1

        if current is None and ready:
            current = heappop(ready)[3]

        if current is None:
            if not releases:
                break
            now = min(releases[0][0], end_time)
            continue

        next_release_time = releases[0][0] if releases else end_time
        next_deadline_time = deadlines[0][0] if deadlines else end_time
        completion_time = now + current.remaining
        next_event = min(
            next_release_time, next_deadline_time, completion_time, end_time
        )
        current.remaining -= next_event - now
        now = next_event
        if current.remaining == 0:
            current = None

    while deadlines and deadlines[0][0] <= end_time:
        _, _, job = heappop(deadlines)
        if job.remaining > 0:
            return False, preemptions
    return True, preemptions


def main(arguments: Optional[List[str]] = None) -> int:
    """Run the command-line interface while keeping stdout to two lines."""

    if arguments is None:
        arguments = sys.argv[1:]

    if len(arguments) != 1:
        print(0)
        print()
        return 2

    try:
        tasks = load_tasks(arguments[0])
    except (OSError, UnicodeError, ValueError):
        print(0)
        print()
        return 2

    analytical_schedulable = is_schedulable(tasks)
    simulated_schedulable, preemptions = simulate_first_hyperperiod(tasks)
    if analytical_schedulable != simulated_schedulable:
        print(0)
        print()
        return 1

    if not analytical_schedulable:
        print(0)
        print()
        return 0

    print(1)
    print(",".join(str(count) for count in preemptions))
    return 0


if __name__ == "__main__":
    sys.exit(main())
