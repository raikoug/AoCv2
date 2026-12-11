from __future__ import annotations

from pathlib import Path
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

from typing import TypeAlias
from dataclasses import dataclass
from collections import deque
from heapq import heappop, heappush
from itertools import combinations, product
from time import perf_counter

G: TypeAlias = list[list[str]]
P: TypeAlias = tuple[int, int]
State: TypeAlias = tuple[P, int]
P2State: TypeAlias = tuple[int, ...]
Transitions: TypeAlias = tuple[int, int, int, int]

EXAMPLE: str = """###################
#@#...#@....#@....#
#.#.#.#.###.#.#####
#...#.#.#.#.#.#...#
#.#####.#.#.#.#.#.#
#....S#...#S#...#S#
###################

#########################
#@..#.#@....#@..#.#@....#
#.###.#.#####.#.#.#####.#
#.....#.#...#.#.#.#.#...#
#####.#.#.###.###.#.#.###
#....S#....S#....S#....S#
#########################

#########################
#@..#...#@....#.#@......#
#.#.#.#.#.#####.#.#.#####
#.#...#.#.#.....#.#.....#
#.#######.#.###.#.#####.#
#...#...#.#...#.#.#...#.#
#.#.#.###.###.#.#.###.#.#
#.#....S#.....#S#...#..S#
#########################
"""

DIRECTIONS: tuple[P, ...] = ((1, 0), (0, 1), (-1, 0), (0, -1))


def around_P(actual: P) -> list[P]:
    return [(actual[0] + dr, actual[1] + dc) for dr, dc in DIRECTIONS]


def print_grid(grid: G) -> None:
    for line in grid:
        print("".join(line))


@dataclass
class Maze:
    grid: G
    robots: list[P]

    def print_maze(self) -> None:
        print_grid(self.grid)

    @classmethod
    def from_text(cls, text: str) -> Maze:
        grid: G = [list(line) for line in text.splitlines()]
        robots: list[P] = [
            (row, col)
            for row, line in enumerate(grid)
            for col, char in enumerate(line)
            if char == "@"
        ]
        return cls(grid, robots)


def parse_mazes(puzzle_input: str) -> list[Maze]:
    mazes: list[Maze] = []
    lines: list[str] = []
    for line in puzzle_input.splitlines():
        if line.strip():
            lines.append(line)
        elif lines:
            mazes.append(Maze.from_text("\n".join(lines)))
            lines.clear()
    if lines:
        mazes.append(Maze.from_text("\n".join(lines)))
    return mazes


def possible_ps(grid: G, actual_p: P, seen: set[P]) -> list[P]:
    return [p for p in around_P(actual_p)
            if p not in seen and grid[p[0]][p[1]] in {".", "S"}]


def solve_1(puzzle_input: str) -> int:
    debug = 0
    if debug:
        puzzle_input = EXAMPLE
    total = 1
    for maze in parse_mazes(puzzle_input):
        tmp_total = 0
        for robot in maze.robots:
            seen_p: set[P] = {robot}
            q: deque[State] = deque([(robot, 0)])
            while q:
                actual_p, distance = q.popleft()
                if maze.grid[actual_p[0]][actual_p[1]] == "S":
                    tmp_total += distance
                    break
                for new_p in possible_ps(maze.grid, actual_p, seen_p):
                    seen_p.add(new_p)
                    q.append((new_p, distance + 1))
        total *= tmp_total
    return total


@dataclass(frozen=True, slots=True)
class BroadcastMaze:
    positions: tuple[P, ...]
    transitions: tuple[Transitions, ...]
    initial: P2State
    goal: P2State

    @classmethod
    def from_maze(cls, maze: Maze) -> BroadcastMaze:
        positions: tuple[P, ...] = tuple(
            (r, c) for r, line in enumerate(maze.grid)
            for c, char in enumerate(line) if char != "#"
        )
        ids: dict[P, int] = {p: i for i, p in enumerate(positions)}
        transitions: list[Transitions] = []
        for i, (r, c) in enumerate(positions):
            transitions.append((
                ids.get((r + 1, c), i),  # DOWN
                ids.get((r, c + 1), i),  # RIGHT
                ids.get((r - 1, c), i),  # UP
                ids.get((r, c - 1), i),  # LEFT
            ))
        initial: P2State = tuple(ids[p] for p in maze.robots)
        # Match each robot with the only shelter in its connected component.
        goals: list[int] = []
        occupied: set[int] = set()
        for start in initial:
            seen: set[int] = {start}
            q: deque[int] = deque([start])
            shelters: list[int] = []
            while q:
                node = q.popleft()
                r, c = positions[node]
                if maze.grid[r][c] == "S":
                    shelters.append(node)
                for neighbor in transitions[node]:
                    if neighbor not in seen:
                        seen.add(neighbor)
                        q.append(neighbor)
            if occupied.intersection(seen) or len(shelters) != 1:
                raise ValueError("Expected one robot and one reachable shelter per component")
            occupied.update(seen)
            goals.append(shelters[0])
        return cls(positions, tuple(transitions), initial, tuple(goals))

    def broadcast_move(self, state: P2State, direction: int) -> P2State:
        return tuple(self.transitions[node][direction] for node in state)

    def is_solved(self, state: P2State) -> bool:
        return state == self.goal

    def decode(self, state: P2State) -> tuple[P, ...]:
        return tuple(self.positions[node] for node in state)


def shortest_broadcast(maze: BroadcastMaze) -> tuple[int, int]:
    seen: set[P2State] = {maze.initial}
    q: deque[tuple[P2State, int]] = deque([(maze.initial, 0)])
    while q:
        state, distance = q.popleft()
        if maze.is_solved(state):
            return distance, len(seen)
        for direction in range(len(DIRECTIONS)):
            new_state = maze.broadcast_move(state, direction)
            if new_state not in seen:
                seen.add(new_state)
                q.append((new_state, distance + 1))
    raise ValueError("No broadcast sequence reaches all shelters")



# Pattern databases: exact distances for projections of the global state.
Pattern: TypeAlias = tuple[int, ...]
ReverseTransitions: TypeAlias = tuple[tuple[tuple[int, ...], ...], ...]


def reverse_transitions(maze: BroadcastMaze) -> ReverseTransitions:
    # reverse[node][direction] contains every possible predecessor.
    reverse: list[list[list[int]]] = [
        [[] for _ in DIRECTIONS] for _ in maze.positions
    ]
    for source, targets in enumerate(maze.transitions):
        for direction, target in enumerate(targets):
            reverse[target][direction].append(source)
    return tuple(tuple(tuple(nodes) for nodes in row) for row in reverse)


@dataclass(frozen=True, slots=True)
class PatternDatabase:
    robots: Pattern
    distances: dict[P2State, int]

    @classmethod
    def build(
        cls, maze: BroadcastMaze, reverse: ReverseTransitions,
        robots: Pattern,
    ) -> PatternDatabase:
        goal = tuple(maze.goal[i] for i in robots)
        distances: dict[P2State, int] = {goal: 0}
        q: deque[P2State] = deque([goal])
        while q:
            state = q.popleft()
            distance = distances[state] + 1
            for direction in range(len(DIRECTIONS)):
                for predecessor in product(*(reverse[node][direction] for node in state)):
                    if predecessor not in distances:
                        distances[predecessor] = distance
                        q.append(predecessor)
        return cls(robots, distances)

    def estimate(self, state: P2State) -> int | None:
        return self.distances.get(tuple(state[i] for i in self.robots))


@dataclass(frozen=True, slots=True)
class BroadcastHeuristic:
    patterns: tuple[PatternDatabase, ...]

    @classmethod
    def build(cls, maze: BroadcastMaze, pattern_size: int = 2) -> BroadcastHeuristic:
        if pattern_size < 1:
            raise ValueError("pattern_size must be positive")
        size = min(pattern_size, len(maze.initial))
        reverse = reverse_transitions(maze)
        return cls(tuple(
            PatternDatabase.build(maze, reverse, robots)
            for robots in combinations(range(len(maze.initial)), size)
        ))

    def estimate(self, state: P2State) -> int | None:
        result = 0
        for pattern in self.patterns:
            distance = pattern.estimate(state)
            if distance is None:
                return None  # Even this subset cannot reach its goals.
            result = max(result, distance)
        return result


@dataclass(frozen=True, slots=True)
class SearchResult:
    distance: int
    discovered: int
    expanded: int
    pattern_entries: int
    preprocessing_seconds: float
    search_seconds: float


def shortest_broadcast_astar(
    maze: BroadcastMaze, pattern_size: int = 2,
) -> SearchResult:
    started = perf_counter()
    heuristic = BroadcastHeuristic.build(maze, pattern_size)
    preprocessing = perf_counter() - started
    started = perf_counter()
    initial_h = heuristic.estimate(maze.initial)
    if initial_h is None:
        raise ValueError("No broadcast sequence reaches all shelters")

    # Heap entries: (f, -g, state). Prefer deeper states on equal f.
    heap: list[tuple[int, int, P2State]] = [(initial_h, 0, maze.initial)]
    best_g: dict[P2State, int] = {maze.initial: 0}
    expanded = 0
    while heap:
        _, negative_g, state = heappop(heap)
        g = -negative_g
        if g != best_g[state]:
            continue  # Obsolete heap entry after finding a shorter route.
        expanded += 1
        if maze.is_solved(state):
            return SearchResult(g, len(best_g), expanded,
                                sum(len(p.distances) for p in heuristic.patterns),
                                preprocessing, perf_counter() - started)
        next_g = g + 1
        for direction in range(len(DIRECTIONS)):
            successor = maze.broadcast_move(state, direction)
            previous = best_g.get(successor)
            if previous is not None and previous <= next_g:
                continue
            h = heuristic.estimate(successor)
            if h is None:
                continue
            best_g[successor] = next_g
            heappush(heap, (next_g + h, -next_g, successor))
    raise ValueError("No broadcast sequence reaches all shelters")

def solve_2(puzzle_input: str) -> int:
    debug = 0
    if debug:
        puzzle_input = EXAMPLE
    total = 1
    for i, maze in enumerate(parse_mazes(puzzle_input), start=1):
        broadcast = BroadcastMaze.from_maze(maze)
        result = shortest_broadcast_astar(broadcast)
        print(f"Maze {i}: {len(maze.robots)} robots, {result.distance} instructions, "
              f"{result.discovered:,} discovered, {result.expanded:,} expanded, "
              f"{result.pattern_entries:,} pattern entries, "
              f"precompute={result.preprocessing_seconds:.3f}s, "
              f"search={result.search_seconds:.3f}s", flush=True)
        total *= result.distance
    return total


if __name__ == "__main__":
    from get_input import GetInput
    puzzle_input = GetInput().input
    print(f"Part 1: {solve_1(puzzle_input)}")
    print(f"Part 2: {solve_2(puzzle_input)}")
