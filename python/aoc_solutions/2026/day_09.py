from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import TypeAlias, Protocol
from enum import Enum, auto
from time import monotonic_ns
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from queue import Empty
import sys

PYTHON_DIR = Path(__file__).resolve().parents[2]
if str(PYTHON_DIR) not in sys.path:
    sys.path.append(str(PYTHON_DIR))

Direction: TypeAlias = tuple[int, int]
Coordinate: TypeAlias = tuple[int, int]
UP: Direction = (-1, 0)
DOWN: Direction = (1, 0)
LEFT: Direction = (0, -1)
RIGHT: Direction = (0, 1)
DIRECTIONS: frozenset[Direction] = frozenset({UP, DOWN, LEFT, RIGHT})


class EventType(Enum):
    ISLAND_STARTED = auto()
    GUESS = auto()
    DEDUCTION = auto()
    CONTRADICTION = auto()
    ROLLBACK = auto()
    CONFIGURATION_FOUND = auto()
    ISLAND_COMPLETED = auto()
    GLOBAL_CONNECTION = auto()
    PREMATURE_CYCLE = auto()
    SOLUTION_FOUND = auto()
    FIXED_PATH = auto()


@dataclass(frozen=True, slots=True)
class SolverEvent:
    event: EventType
    island_id: int | None = None
    coordinate: Coordinate | None = None
    trace: str | None = None
    depth: int = 0
    timestamp_ns: int = field(default_factory=monotonic_ns)
    message: str | None = None
    phase: str = "local"
    connections: tuple[tuple[Port, Port], ...] = ()
    assignments: tuple[tuple[Coordinate, str], ...] = ()
    path: tuple[Coordinate, ...] = ()


class EventSink(Protocol):
    def emit(self, event: SolverEvent) -> None: ...


class NullEventSink:
    def emit(self, event: SolverEvent) -> None:
        pass


class ConsoleEventSink:
    def emit(self, event: SolverEvent) -> None:
        print(event)


@dataclass
class RecordingEventSink:
    events: list[SolverEvent] = field(default_factory=list)

    def emit(self, event: SolverEvent) -> None:
        self.events.append(event)


class EventQueue(Protocol):
    def put(self, item: SolverEvent) -> None: ...
    def get_nowait(self) -> SolverEvent: ...


@dataclass
class QueueEventSink:
    queue: EventQueue

    def emit(self, event: SolverEvent) -> None:
        self.queue.put(event)


def opposite(direction: Direction) -> Direction:
    return (-direction[0], -direction[1])


def move(coordinate: Coordinate, direction: Direction) -> Coordinate:
    return (coordinate[0] + direction[0], coordinate[1] + direction[1])


@dataclass(frozen=True)
class Trace:
    directions: frozenset[Direction]
    cost: int
    unknown: bool = False
    required: Mapping[Direction, frozenset[Direction]] = field(
        init=False, repr=False, compare=False
    )
    possible: Mapping[Direction, frozenset[Direction]] = field(
        init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        required: dict[Direction, frozenset[Direction]] = {
            d: frozenset({opposite(d)}) if d in self.directions and not self.unknown
            else frozenset() for d in DIRECTIONS
        }
        possible: dict[Direction, frozenset[Direction]] = {
            d: frozenset({opposite(d)}) if d in self.directions or self.unknown
            else frozenset() for d in DIRECTIONS
        }
        object.__setattr__(self, 'required', MappingProxyType(required))
        object.__setattr__(self, 'possible', MappingProxyType(possible))


T: dict[str, Trace] = {
    '─': Trace(frozenset({LEFT, RIGHT}), 3),
    '│': Trace(frozenset({UP, DOWN}), 2),
    '┌': Trace(frozenset({DOWN, RIGHT}), 5),
    '┐': Trace(frozenset({DOWN, LEFT}), 7),
    '└': Trace(frozenset({UP, RIGHT}), 11),
    '┘': Trace(frozenset({UP, LEFT}), 13),
    '.': Trace(frozenset(), 0, unknown=True),
    '#': Trace(frozenset(), 0),
}
TRANSLATION = str.maketrans('-|F7LJ', '─│┌┐└┘')
EXAMPLE = '''..........
.|.F..|...
..|....-..
...L.F-..J
L...#...-.
.....-...|
..7#L..|..
|.........
..||..-.-.
..........'''


def get_candidates(required: set[Direction], possible: set[Direction]) -> list[str]:
    return [char for char, trace in T.items()
            if len(trace.directions) == 2
            and required <= trace.directions <= possible]


def print_cost(coordinate: Coordinate, char: str) -> int:
    row, col = coordinate
    return T[char].cost * (1 + row + 1000 * col)


class ContradictionError(ValueError):
    pass


@dataclass
class Point:
    row: int
    col: int
    trace: str = field(compare=False)

    @property
    def coordinate(self) -> Coordinate:
        return (self.row, self.col)

    def __add__(self, direction: Direction) -> Coordinate:
        return move(self.coordinate, direction)

    def __repr__(self) -> str:
        return f'{self.row},{self.col}'


Grid: TypeAlias = list[list[Point]]


@dataclass(frozen=True, order=True)
class Port:
    inside: Coordinate
    outside: Coordinate


@dataclass
class Configuration:
    traces: dict[Coordinate, str]
    connections: tuple[tuple[Port, Port], ...]
    cost: int
    # A closed component wholly within the island can only be valid
    # when that island contains every non-obstruction cell.
    closed_cycles: int = 0


@dataclass
class Island:
    id: int
    cells: frozenset[Coordinate]
    boundary: dict[Coordinate, str]
    ports: tuple[Port, ...]
    covers_board: bool = False

    def __len__(self) -> int:
        return len(self.cells)


@dataclass
class Board:
    grid: Grid

    @classmethod
    def from_input(cls, puzzle_input: str) -> Board:
        return cls([
            [Point(row, col, char) for col, char in enumerate(line)]
            for row, line in enumerate(puzzle_input.translate(TRANSLATION).splitlines())
        ])

    @property
    def dots(self) -> list[Point]:
        return [p for row in self.grid for p in row if p.trace == '.']

    @property
    def cost(self) -> int:
        return sum(print_cost(p.coordinate, p.trace) for row in self.grid for p in row)

    def get_point(self, coordinate: Coordinate) -> Point | None:
        row, col = coordinate
        if 0 <= row < len(self.grid) and 0 <= col < len(self.grid[row]):
            return self.grid[row][col]
        return None

    def get_neighbor(self, point: Point, direction: Direction) -> Point | None:
        return self.get_point(point + direction)

    def get_constraints(self, point: Point) -> tuple[set[Direction], set[Direction]]:
        required: set[Direction] = set()
        possible: set[Direction] = set()
        for direction in DIRECTIONS:
            neighbor = self.get_neighbor(point, direction)
            if neighbor is None:
                continue
            trace = T[neighbor.trace]
            required.update(trace.required[opposite(direction)])
            possible.update(trace.possible[opposite(direction)])
        return required, possible

    def validate_known(self) -> None:
        for row in self.grid:
            for point in row:
                if point.trace in '.#':
                    continue
                required, possible = self.get_constraints(point)
                if not required <= T[point.trace].directions <= possible:
                    raise ContradictionError(f'Inconsistent trace at {point}')

    def propagate(self, sink: EventSink | None = None) -> list[Point]:
        self.validate_known()
        queue: deque[Point] = deque(self.dots)
        pending = {p.coordinate for p in queue}
        while queue:
            point = queue.popleft()
            pending.remove(point.coordinate)
            if point.trace != '.':
                continue
            candidates = get_candidates(*self.get_constraints(point))
            if not candidates:
                raise ContradictionError(f'No candidates at {point}')
            if len(candidates) != 1:
                continue
            point.trace = candidates[0]
            if sink is not None:
                sink.emit(SolverEvent(EventType.DEDUCTION, coordinate=point.coordinate, trace=point.trace, phase="propagation"))
            for direction in DIRECTIONS:
                neighbor = self.get_neighbor(point, direction)
                if (neighbor is not None and neighbor.trace == '.'
                        and neighbor.coordinate not in pending):
                    queue.append(neighbor)
                    pending.add(neighbor.coordinate)
        return self.dots

    def get_islands(self) -> list[Island]:
        remaining = {p.coordinate for p in self.dots}
        total_cells = sum(p.trace != '#' for row in self.grid for p in row)
        islands: list[Island] = []
        while remaining:
            start = min(remaining)
            remaining.remove(start)
            cells = {start}
            queue: deque[Coordinate] = deque([start])
            boundary: dict[Coordinate, str] = {}
            ports: list[Port] = []
            while queue:
                coordinate = queue.popleft()
                for direction in DIRECTIONS:
                    neighbor = move(coordinate, direction)
                    if neighbor in cells:
                        continue
                    point = self.get_point(neighbor)
                    if point is None:
                        boundary[neighbor] = '#'
                    elif point.trace == '.':
                        cells.add(neighbor)
                        remaining.remove(neighbor)
                        queue.append(neighbor)
                    else:
                        boundary[neighbor] = point.trace
                        if opposite(direction) in T[point.trace].directions:
                            ports.append(Port(coordinate, neighbor))
            islands.append(Island(len(islands), frozenset(cells), boundary,
                                  tuple(sorted(ports)), len(cells) == total_cells))
        return islands

    def print_grid(self) -> None:
        for row in self.grid:
            print(''.join(p.trace for p in row))


class IslandSolver:
    def __init__(self, island: Island, sink: EventSink | None = None) -> None:
        self.island = island
        self.sink = sink
        self.state: dict[Coordinate, str] = dict.fromkeys(island.cells, '.')
        self.trail: list[Coordinate] = []
        self.configurations: list[Configuration] = []

    def get_constraints(self, coordinate: Coordinate) -> tuple[set[Direction], set[Direction]]:
        required: set[Direction] = set()
        possible: set[Direction] = set()
        for direction in DIRECTIONS:
            neighbor = move(coordinate, direction)
            char = self.state.get(neighbor, self.island.boundary.get(neighbor, '#'))
            trace = T[char]
            required.update(trace.required[opposite(direction)])
            possible.update(trace.possible[opposite(direction)])
        return required, possible

    def emit(self, event: EventType, depth: int = 0,
             coordinate: Coordinate | None = None, trace: str | None = None,
             message: str | None = None) -> None:
        if self.sink is not None:
            self.sink.emit(SolverEvent(event, self.island.id, coordinate, trace,
                                       depth, message=message))

    def assign(self, coordinate: Coordinate, char: str,
               event: EventType = EventType.DEDUCTION, depth: int = 0) -> None:
        assert self.state[coordinate] == '.'
        self.state[coordinate] = char
        self.trail.append(coordinate)
        self.emit(event, depth, coordinate, char)

    def rollback(self, checkpoint: int, depth: int = 0) -> None:
        while len(self.trail) > checkpoint:
            coordinate = self.trail.pop()
            self.state[coordinate] = '.'
            self.emit(EventType.ROLLBACK, depth, coordinate, '.')

    def propagate(self, seeds: list[Coordinate], depth: int = 0) -> None:
        queue: deque[Coordinate] = deque(seeds)
        pending = set(seeds)
        while queue:
            coordinate = queue.popleft()
            pending.remove(coordinate)
            if self.state[coordinate] != '.':
                continue
            candidates = get_candidates(*self.get_constraints(coordinate))
            if not candidates:
                raise ContradictionError(f'No candidates at {coordinate}')
            if len(candidates) != 1:
                continue
            self.assign(coordinate, candidates[0], depth=depth)
            for direction in DIRECTIONS:
                neighbor = move(coordinate, direction)
                if self.state.get(neighbor) == '.' and neighbor not in pending:
                    pending.add(neighbor)
                    queue.append(neighbor)

    def get_topology(self) -> tuple[tuple[tuple[Port, Port], ...], int]:
        """Follow reciprocal edges between assigned cells only.

        Reject a closed component unless it covers the entire board.
        On a completed island every open path must have two external ports.
        """
        visited: set[Coordinate] = set()
        pairs: list[tuple[Port, Port]] = []
        closed_cycles = 0
        for start, char in self.state.items():
            if char == '.' or start in visited:
                continue
            queue: deque[Coordinate] = deque([start])
            visited.add(start)
            component: set[Coordinate] = {start}
            endpoints: list[Port] = []
            unfinished = False
            while queue:
                coordinate = queue.popleft()
                for direction in T[self.state[coordinate]].directions:
                    neighbor = move(coordinate, direction)
                    other = self.state.get(neighbor)
                    if other == '.':
                        unfinished = True
                    elif other is not None:
                        if opposite(direction) not in T[other].directions:
                            raise ContradictionError('Non-reciprocal edge')
                        if neighbor not in visited:
                            visited.add(neighbor)
                            component.add(neighbor)
                            queue.append(neighbor)
                    else:
                        port = Port(coordinate, neighbor)
                        if port not in self.island.ports:
                            raise ContradictionError('Invalid external connection')
                        endpoints.append(port)
            if unfinished:
                continue
            if not endpoints:
                if not self.island.covers_board or component != self.island.cells:
                    raise ContradictionError('Premature closed cycle')
                closed_cycles += 1
            elif len(endpoints) == 2:
                a, b = sorted(endpoints)
                pairs.append((a, b))
            else:
                raise ContradictionError('Invalid path endpoints')
        return tuple(sorted(pairs)), closed_cycles

    def choose_cell(self) -> tuple[Coordinate, list[str]] | None:
        best: tuple[Coordinate, list[str]] | None = None
        for coordinate in sorted(self.state):
            if self.state[coordinate] != '.':
                continue
            candidates = get_candidates(*self.get_constraints(coordinate))
            if not candidates:
                raise ContradictionError(f'No candidates at {coordinate}')
            if best is None or len(candidates) < len(best[1]):
                best = (coordinate, candidates)
        return best

    def search(self, seeds: list[Coordinate], depth: int = 0) -> None:
        checkpoint = len(self.trail)
        try:
            self.propagate(seeds, depth)
            connections, closed_cycles = self.get_topology()
            choice = self.choose_cell()
            if choice is None:
                used_ports = {port for pair in connections for port in pair}
                if used_ports != set(self.island.ports):
                    raise ContradictionError('Missing external ports')
                self.configurations.append(Configuration(
                    self.state.copy(), connections,
                    sum(print_cost(c, char) for c, char in self.state.items()),
                    closed_cycles,
                ))
                self.emit(EventType.CONFIGURATION_FOUND, depth)
                return
            coordinate, candidates = choice
            branch_checkpoint = len(self.trail)
            for char in candidates:
                self.assign(coordinate, char, EventType.GUESS, depth + 1)
                neighbors = [move(coordinate, d) for d in DIRECTIONS]
                self.search([c for c in neighbors if self.state.get(c) == '.'], depth + 1)
                self.rollback(branch_checkpoint, depth + 1)
        except ContradictionError as exc:
            event = (EventType.PREMATURE_CYCLE if str(exc) == "Premature closed cycle"
                     else EventType.CONTRADICTION)
            self.emit(event, depth, message=str(exc))
            return
        finally:
            self.rollback(checkpoint, depth)

    def solve(self) -> list[Configuration]:
        self.configurations.clear()
        self.emit(EventType.ISLAND_STARTED)
        self.search(sorted(self.island.cells))
        self.emit(EventType.ISLAND_COMPLETED, message=str(len(self.configurations)))
        return self.configurations.copy()


def solve_island(island: Island, sink: EventSink | None = None) -> list[Configuration]:
    return IslandSolver(island, sink).solve()


def enumerate_islands(islands: list[Island], *, parallel: bool = True,
                      sink: EventSink | None = None,
                      max_workers: int | None = None) -> dict[int, list[Configuration]]:
    if not islands:
        return {}
    if not parallel:
        return {island.id: solve_island(island, sink) for island in islands}

    context = get_context('spawn')
    results: dict[int, list[Configuration]] = {}
    # FAST mode: no queue, no event construction, no manager.
    if sink is None:
        with ProcessPoolExecutor(max_workers=max_workers, mp_context=context) as pool:
            futures = {pool.submit(solve_island, island): island.id for island in islands}
            for future in as_completed(futures):
                results[futures[future]] = future.result()
        return results

    # A manager queue can be passed to workers even under spawn.
    from concurrent.futures import wait, FIRST_COMPLETED
    with context.Manager() as manager:
        queue: EventQueue = manager.Queue()
        worker_sink = QueueEventSink(queue)
        with ProcessPoolExecutor(max_workers=max_workers, mp_context=context) as pool:
            futures = {pool.submit(solve_island, island, worker_sink): island.id
                       for island in islands}
            pending = set(futures)

            def drain(limit: int | None = None) -> None:
                count = 0
                while limit is None or count < limit:
                    try:
                        event = queue.get_nowait()
                    except Empty:
                        break
                    sink.emit(event)
                    count += 1

            while pending:
                done, pending = wait(pending, timeout=0.01, return_when=FIRST_COMPLETED)
                drain(1024)
                for future in done:
                    results[futures[future]] = future.result()
            drain()
    return results


@dataclass(frozen=True, slots=True)
class FixedPath:
    """A maximal known path between two island ports."""

    start: Port
    end: Port
    cells: tuple[Coordinate, ...]


def compress_fixed_paths(board: Board, islands: list[Island]) -> list[FixedPath]:
    """Contract known traces, preserving the exact path for visualization."""
    board.validate_known()
    ports = {port for island in islands for port in island.ports}
    visited: set[Coordinate] = set()
    used: set[Port] = set()
    paths: list[FixedPath] = []

    for start in sorted(ports):
        if start in used:
            continue
        previous, current = start.inside, start.outside
        cells: list[Coordinate] = []
        while True:
            point = board.get_point(current)
            if point is None or point.trace in '.#' or current in visited:
                raise ContradictionError('Invalid fixed path')
            visited.add(current)
            cells.append(current)
            neighbors = {move(current, d) for d in T[point.trace].directions}
            if previous not in neighbors:
                raise ContradictionError('Non-reciprocal fixed path')
            following = next(iter(neighbors - {previous}))
            neighbor = board.get_point(following)
            if neighbor is None or neighbor.trace == '#':
                raise ContradictionError('Fixed path runs into an obstruction')
            if neighbor.trace == '.':
                end = Port(following, current)
                if end not in ports or end in used or end == start:
                    raise ContradictionError('Invalid fixed path endpoint')
                used.update((start, end))
                paths.append(FixedPath(start, end, tuple(cells)))
                break
            previous, current = current, following

    known = {p.coordinate for row in board.grid for p in row if p.trace not in '.#'}
    if visited != known:
        raise ContradictionError('A fixed closed cycle is disconnected from the islands')
    return paths


class RollbackUnionFind:
    """Union by size, deliberately without path compression."""

    def __init__(self, count: int) -> None:
        self.parent = list(range(count))
        self.size = [1] * count
        self.components = count
        self.trail: list[tuple[int, int, int]] = []

    def find(self, node: int) -> int:
        while self.parent[node] != node:
            node = self.parent[node]
        return node

    def checkpoint(self) -> int:
        return len(self.trail)

    def union(self, a: int, b: int) -> bool:
        a, b = self.find(a), self.find(b)
        if a == b:
            return False
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.trail.append((b, a, self.size[a]))
        self.parent[b] = a
        self.size[a] += self.size[b]
        self.components -= 1
        return True

    def rollback(self, checkpoint: int) -> None:
        while len(self.trail) > checkpoint:
            child, root, old_size = self.trail.pop()
            self.parent[child] = child
            self.size[root] = old_size
            self.components += 1


@dataclass(frozen=True, slots=True)
class GlobalOption:
    configuration: Configuration
    edges: tuple[tuple[int, int], ...]


@dataclass
class GlobalStats:
    nodes: int = 0
    guesses: int = 0
    forced: int = 0
    rejected: int = 0
    disconnected: int = 0
    backtracks: int = 0


class GlobalSolver:
    """Choose one local topology per island, without premature cycles.

    Only connectivity is used for deduplication: we keep the first geometric
    representative of each topology. This is a feasibility solver, not a
    minimum-cost or uniqueness solver.
    """

    def __init__(self, islands: list[Island], paths: list[FixedPath],
                 configurations: dict[int, list[Configuration]],
                 sink: EventSink | None = None) -> None:
        self.sink = sink
        self.stats = GlobalStats()
        self.selected: dict[int, Configuration] = {}
        self.trail: list[int] = []
        ports = sorted(port for island in islands for port in island.ports)
        if len(set(ports)) != len(ports):
            raise ContradictionError('Duplicate ports')
        self.port_ids = {port: i for i, port in enumerate(ports)}
        self.dsu = RollbackUnionFind(len(ports))
        self.domains: dict[int, tuple[GlobalOption, ...]] = {}
        fixed_ports: set[Port] = set()
        for path in paths:
            a, b = path.start, path.end
            if a == b or a in fixed_ports or b in fixed_ports:
                raise ContradictionError('Fixed paths are not a matching')
            fixed_ports.update((a, b))
            self.dsu.union(self.port_ids[a], self.port_ids[b])
            if sink is not None:
                sink.emit(SolverEvent(EventType.FIXED_PATH, phase='global',
                                      connections=((a, b),), path=path.cells))
        if fixed_ports != set(ports):
            raise ContradictionError('Not all ports have a fixed path')

        for island in islands:
            if not island.ports:
                raise ContradictionError('Portless island in a multi-region board')
            distinct: dict[tuple[tuple[Port, Port], ...], GlobalOption] = {}
            for config in configurations[island.id]:
                if config.closed_cycles:
                    continue
                endpoints = [p for pair in config.connections for p in pair]
                if len(endpoints) != len(island.ports) or set(endpoints) != set(island.ports):
                    raise ContradictionError('Local configuration is not a port matching')
                key = tuple(sorted((min(a, b), max(a, b))
                                   for a, b in config.connections))
                if key not in distinct:
                    edges = tuple((self.port_ids[a], self.port_ids[b])
                                  for a, b in config.connections)
                    distinct[key] = GlobalOption(config, edges)
            if not distinct:
                raise ContradictionError(f'No topology for island {island.id}')
            self.domains[island.id] = tuple(distinct.values())

    def emit_option(self, event: EventType, island_id: int, option: GlobalOption,
                    depth: int, message: str | None = None) -> None:
        if self.sink is not None:
            self.sink.emit(SolverEvent(
                event, island_id=island_id, depth=depth, message=message,
                phase='global', connections=option.configuration.connections,
                assignments=tuple(sorted(option.configuration.traces.items())),
            ))

    def add_edges(self, option: GlobalOption) -> bool:
        """A cycle may close only if it includes every port.

        The fixed and selected edges are matchings, so degrees never exceed 2.
        """
        for a, b in option.edges:
            if not self.dsu.union(a, b) and self.dsu.components != 1:
                return False
        return True

    def feasible(self, option: GlobalOption) -> bool:
        checkpoint = self.dsu.checkpoint()
        valid = self.add_edges(option)
        self.dsu.rollback(checkpoint)
        return valid

    def select(self, island_id: int, option: GlobalOption, depth: int,
               *, forced: bool = False) -> None:
        if not self.add_edges(option):
            raise AssertionError('Selecting an infeasible option')
        self.selected[island_id] = option.configuration
        self.trail.append(island_id)
        if forced:
            self.stats.forced += 1
        else:
            self.stats.guesses += 1
        self.emit_option(EventType.GLOBAL_CONNECTION, island_id, option, depth,
                         'forced' if forced else 'guess')

    def rollback(self, checkpoint: int, selected_checkpoint: int, depth: int) -> None:
        self.dsu.rollback(checkpoint)
        while len(self.trail) > selected_checkpoint:
            island_id = self.trail.pop()
            config = self.selected.pop(island_id)
            if self.sink is not None:
                self.sink.emit(SolverEvent(
                    EventType.ROLLBACK, island_id=island_id, depth=depth,
                    phase='global', connections=config.connections,
                    assignments=tuple((c, '.') for c in sorted(config.traces)),
                ))

    def potentially_connected(self, domains: dict[int, tuple[GlobalOption, ...]]) -> bool:
        """Relaxation: allow all remaining edges at once.

        If even this supergraph is disconnected, no completion is possible.
        """
        checkpoint = self.dsu.checkpoint()
        try:
            for options in domains.values():
                for option in options:
                    for a, b in option.edges:
                        self.dsu.union(a, b)
                    if self.dsu.components == 1:
                        return True
            return self.dsu.components == 1
        finally:
            self.dsu.rollback(checkpoint)

    def search(self, domains: dict[int, tuple[GlobalOption, ...]], depth: int = 0) -> bool:
        self.stats.nodes += 1
        entry = self.dsu.checkpoint(), len(self.trail)
        success = False
        try:
            # Filtering is monotone: a premature closed cycle cannot be reopened.
            # Propagate singleton domains before making another guess.
            while domains:
                filtered: dict[int, tuple[GlobalOption, ...]] = {}
                forced: list[tuple[int, GlobalOption]] = []
                for island_id, options in domains.items():
                    valid: list[GlobalOption] = []
                    for option in options:
                        if self.feasible(option):
                            valid.append(option)
                        else:
                            self.stats.rejected += 1
                            self.emit_option(EventType.PREMATURE_CYCLE, island_id,
                                             option, depth, 'Rejected topology')
                    if not valid:
                        return False
                    if len(valid) == 1:
                        forced.append((island_id, valid[0]))
                    filtered[island_id] = tuple(valid)
                domains = filtered
                if not forced:
                    break
                for island_id, option in forced:
                    # Earlier forced selections may invalidate this one.
                    if not self.feasible(option):
                        return False
                    self.select(island_id, option, depth, forced=True)
                    del domains[island_id]

            if not domains:
                success = self.dsu.components == 1
                return success
            if not self.potentially_connected(domains):
                self.stats.disconnected += 1
                return False

            # MRV; ties favor more ports, which tends to constrain more paths.
            island_id = min(domains, key=lambda i: (len(domains[i]), -len(domains[i][0].edges), i))
            rest = {i: options for i, options in domains.items() if i != island_id}
            for option in domains[island_id]:
                branch = self.dsu.checkpoint(), len(self.trail)
                self.select(island_id, option, depth + 1)
                if self.search(rest, depth + 1):
                    success = True
                    return True
                self.stats.backtracks += 1
                self.rollback(*branch, depth + 1)
            return False
        finally:
            if not success:
                if self.sink is not None:
                    self.sink.emit(SolverEvent(EventType.CONTRADICTION, depth=depth,
                                               phase='global', message='Dead search branch'))
                self.rollback(*entry, depth)

    def solve(self) -> dict[int, Configuration]:
        if not self.search(self.domains.copy()):
            raise ContradictionError('No single global cycle exists')
        return self.selected.copy()


def validate_hamiltonian(board: Board) -> tuple[Coordinate, ...]:
    """Independently verify the full grid; return the ordered cycle, without
    repeating the first coordinate at the end.
    """
    if board.dots:
        raise ContradictionError('Board still contains damaged traces')
    board.validate_known()
    cells = {p.coordinate for row in board.grid for p in row if p.trace != '#'}
    if not cells:
        raise ContradictionError('Empty board has no cycle')
    start = min(cells)
    previous: Coordinate | None = None
    current = start
    visited: set[Coordinate] = set()
    path: list[Coordinate] = []
    while current not in visited:
        visited.add(current)
        path.append(current)
        point = board.get_point(current)
        if point is None or point.trace in '.#':
            raise ContradictionError('Invalid cycle cell')
        neighbors = {move(current, d) for d in T[point.trace].directions}
        if len(neighbors) != 2 or not neighbors <= cells:
            raise ContradictionError('Invalid cycle degree')
        if previous is not None and previous not in neighbors:
            raise ContradictionError('Non-reciprocal cycle edge')
        following = min(neighbors) if previous is None else next(iter(neighbors - {previous}))
        previous, current = current, following
    if current != start or visited != cells:
        raise ContradictionError(f'Not a Hamiltonian cycle: visited {len(visited)}/{len(cells)} cells')
    return tuple(path)


def complete_board(board: Board, islands: list[Island],
                   configurations: dict[int, list[Configuration]],
                   sink: EventSink | None = None) -> tuple[tuple[Coordinate, ...], GlobalStats]:
    """Solve the compressed topology and reconstruct the original board."""
    if not islands:
        selected: dict[int, Configuration] = {}
        stats = GlobalStats()
    elif len(islands) == 1 and islands[0].covers_board:
        # No external ports: the local solver already checked the full cycle.
        island = islands[0]
        options = [c for c in configurations[island.id] if c.closed_cycles == 1]
        if not options:
            raise ContradictionError('No Hamiltonian configuration for the island')
        selected = {island.id: options[0]}
        stats = GlobalStats()
        if sink is not None:
            sink.emit(SolverEvent(EventType.GLOBAL_CONNECTION, island_id=island.id,
                                  phase='global', assignments=tuple(sorted(options[0].traces.items()))))
    else:
        paths = compress_fixed_paths(board, islands)
        print(f'Fixed paths: {len(paths)}')
        solver = GlobalSolver(islands, paths, configurations, sink)
        selected = solver.solve()
        stats = solver.stats
    for configuration in selected.values():
        for coordinate, trace in configuration.traces.items():
            point = board.get_point(coordinate)
            if point is None or point.trace != '.':
                raise ContradictionError('Invalid reconstruction coordinate')
            point.trace = trace
    cycle = validate_hamiltonian(board)
    if sink is not None:
        sink.emit(SolverEvent(EventType.SOLUTION_FOUND, phase='global', path=cycle,
                              message=f'{len(cycle)} cells, cost={board.cost}'))
    return cycle, stats


def solve_1(puzzle_input: str) -> int:
    debug = 0
    if debug:
        puzzle_input = EXAMPLE
    board = Board.from_input(puzzle_input)
    board.propagate()
    return board.cost


def solve_2(puzzle_input: str, *, sink: EventSink | None = None,
            parallel: bool = True, max_workers: int | None = None) -> int:
    debug = 0
    if debug:
        puzzle_input = EXAMPLE
    board = Board.from_input(puzzle_input)
    dots = board.propagate(sink)
    islands = board.get_islands()
    sizes = sorted(map(len, islands), reverse=True)
    print(f'Remaining dots: {len(dots)}')
    print(f'Islands: {len(islands)}')
    print(f'Island sizes: {sizes}')
    print(f'Largest island: {max(sizes, default=0)}')
    configurations = enumerate_islands(islands, parallel=parallel, sink=sink,
                                       max_workers=max_workers)
    for island in islands:
        options = configurations[island.id]
        if not options:
            raise ContradictionError(f'Island {island.id} has no configurations')
        print(f'Island {island.id}: {len(island)} cells, {len(island.ports)} ports, '
              f'{len(options)} configurations, '
              f'{len({c.connections for c in options})} distinct pairings')
    print(f'Total local configurations: {sum(map(len, configurations.values()))}')
    cycle, stats = complete_board(board, islands, configurations, sink)
    print(f"Global search: {stats}")
    print(f"Hamiltonian cycle: {len(cycle)} cells")
    if debug:
        board.print_grid()
    return board.cost


if __name__ == '__main__':
    from get_input import GetInput
    puzzle_input = GetInput().input
    print(f'Part 1: {solve_1(puzzle_input)}')
    print(f'Part 2: {solve_2(puzzle_input)}')
