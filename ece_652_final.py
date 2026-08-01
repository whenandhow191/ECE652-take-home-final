"""Deadline Monotonic scheduler simulator for the ECE652 final exam."""

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from math import gcd
from pathlib import Path
from typing import List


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

