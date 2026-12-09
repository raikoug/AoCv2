from __future__ import annotations

import argparse
import colorsys
import io
from contextlib import redirect_stdout
from dataclasses import dataclass, field
from pathlib import Path

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Static, Footer

import day_09 as solver

Coordinate = solver.Coordinate
E = solver.EventType


def island_color(index: int) -> str:
    rgb = colorsys.hsv_to_rgb((index * 0.61803398875) % 1, .65, .95)
    return '#{:02x}{:02x}{:02x}'.format(*(int(x * 255) for x in rgb))


@dataclass
class VisualState:
    initial: dict[Coordinate, str]
    owners: dict[Coordinate, int]
    cells: dict[Coordinate, str] = field(init=False)
    styles: dict[Coordinate, str] = field(default_factory=dict)
    active: set[int] = field(default_factory=set)
    completed: set[int] = field(default_factory=set)
    selected: set[int] = field(default_factory=set)
    configurations: int = 0
    path: tuple[Coordinate, ...] = ()
    phase: str = 'propagation'
    message: str = 'Ready'

    def __post_init__(self) -> None:
        self.cells = self.initial.copy()

    def apply(self, event: solver.SolverEvent) -> None:
        self.phase = event.phase
        self.message = f'{event.event.name} | island={event.island_id} | depth={event.depth} {event.message or ""}'
        i = event.island_id
        kind = event.event
        if i is not None:
            if kind is E.ISLAND_STARTED:
                self.active.add(i)
            elif kind is E.ISLAND_COMPLETED:
                self.active.discard(i)
                self.completed.add(i)
            elif kind is E.GLOBAL_CONNECTION:
                self.selected.add(i)
            elif kind is E.ROLLBACK and event.phase == 'global':
                self.selected.discard(i)
        if kind is E.CONFIGURATION_FOUND:
            self.configurations += 1
        if kind in (E.GUESS, E.DEDUCTION, E.ROLLBACK):
            if event.coordinate is not None and event.trace is not None:
                self.cells[event.coordinate] = event.trace
                self.styles[event.coordinate] = {E.GUESS:'#ffda66', E.DEDUCTION:'#62e6a7', E.ROLLBACK:'#ff9155'}[kind]
        if kind in (E.GLOBAL_CONNECTION, E.ROLLBACK):
            for coordinate, char in event.assignments:
                self.cells[coordinate] = char
                self.styles[coordinate] = '#62e6a7' if kind is E.GLOBAL_CONNECTION else '#ff9155'
        if kind is E.FIXED_PATH:
            for coordinate in event.path:
                self.styles[coordinate] = '#478a8c'
        if kind is E.SOLUTION_FOUND:
            self.path = event.path


class ParlorApp(App[None]):
    TITLE = 'PEACEFUL PARLOR // Circuit debugger'
    CSS = '''
    Screen { background: #071311; color: #b6e4d4; }
    #status { height: 3; background: #142a24; padding: 0 1; }
    #board { height: 1fr; overflow: hidden hidden; }
    #log { height: 2; background: #142a24; padding: 0 1; }
    Footer { background: #142a24; }
    '''
    BINDINGS = [
        Binding('space', 'pause', 'Play/Pause'),
        Binding('right', 'step(1)', 'Step'), Binding('left', 'step(-1)', 'Back'),
        Binding('plus', 'faster', 'Faster'), Binding('minus', 'slower', 'Slower'),
        Binding('w', 'pan(-5,0)', 'Pan up', show=False),
        Binding('s', 'pan(5,0)', 'Pan down', show=False),
        Binding('a', 'pan(0,-10)', 'Pan left', show=False),
        Binding('d', 'pan(0,10)', 'Pan right', show=False),
        Binding('home', 'seek_start', 'Restart'), Binding('end', 'seek_end', 'Finish'),
        Binding('f', 'follow', 'Follow pulse'), Binding('q', 'quit', 'Quit'),
    ]

    def __init__(self, initial: dict[Coordinate, str], owners: dict[Coordinate, int], events: list[solver.SolverEvent], cost: int) -> None:
        super().__init__()
        self.initial, self.owners, self.events, self.cost = initial, owners, events, cost
        self.state = VisualState(initial, owners)
        self.index = 0
        self.playing = True
        self.batch = 8
        self.row = self.col = self.pulse = 0
        self.following = False
        self.rows = max((r for r,c in initial), default=0)+1
        self.cols = max((c for r,c in initial), default=0)+1
        self.palette = {i:island_color(i) for i in set(owners.values())}

    def compose(self) -> ComposeResult:
        yield Static(id='status', markup=False)
        yield Static(id='board', markup=False)
        yield Static(id='log', markup=False)
        yield Footer()

    def on_mount(self) -> None:
        self.set_interval(1/30, self.tick)
        self.draw_board()

    def seek(self, target: int) -> None:
        target = max(0, min(len(self.events), target))
        if target < self.index:
            self.state = VisualState(self.initial, self.owners)
            self.index = 0
            self.pulse = 0
        while self.index < target:
            self.state.apply(self.events[self.index])
            self.index += 1

    def tick(self) -> None:
        if self.playing:
            if self.index < len(self.events):
                self.seek(self.index + self.batch)
            elif self.state.path:
                self.pulse = (self.pulse + max(1,self.batch)) % len(self.state.path)
        self.draw_board()

    def draw_board(self) -> None:
        widget = self.query_one('#board', Static)
        height, width = max(1,widget.size.height), max(1,widget.size.width)
        if self.following and self.state.path:
            r,c = self.state.path[self.pulse]
            self.row,self.col = r-height//2,c-width//2
        self.row = max(0,min(self.row,max(0,self.rows-height)))
        self.col = max(0,min(self.col,max(0,self.cols-width)))
        glow: dict[Coordinate,str] = {}
        if self.state.path:
            for n in range(min(90,len(self.state.path))):
                glow[self.state.path[(self.pulse-n)%len(self.state.path)]] = '#faffc0' if n<8 else '#66ffb0' if n<30 else '#299762'
        frame = Text(no_wrap=True, overflow='crop')
        for r in range(self.row,min(self.rows,self.row+height)):
            for c in range(self.col,min(self.cols,self.col+width)):
                p=(r,c); char=self.state.cells.get(p,' '); i=self.owners.get(p)
                color = '#365b4c' if char != '#' else '#46505a'
                if char=='.': color='#556b64'
                if i is not None and self.state.phase != 'propagation':
                    color=self.palette[i]
                    if i in self.state.active: color=self.state.styles.get(p,color)
                    elif i in self.state.selected: color='#62e6a7'
                elif p in self.state.styles: color=self.state.styles[p]
                frame.append('·' if char=='.' else char, style=glow.get(p,color))
            if r+1<min(self.rows,self.row+height): frame.append('\n')
        widget.update(frame)
        st=self.state
        self.query_one('#status',Static).update(f'{st.phase.upper()} | {self.index:,}/{len(self.events):,} events | {"PLAY" if self.playing else "PAUSE"} | {self.batch*30} events/s\nIslands active {len(st.active)} / completed {len(st.completed)} / selected {len(st.selected)} | configs {st.configurations} | viewport {self.row},{self.col}')
        self.query_one('#log',Static).update(st.message + (f' | Cost {self.cost:,} | cycle {len(st.path):,}' if st.path else ''))

    def action_pause(self) -> None: self.playing = not self.playing
    def action_step(self, delta: int) -> None:
        self.playing=False; self.seek(self.index+delta); self.draw_board()
    def action_faster(self) -> None: self.batch=min(4096,self.batch*2)
    def action_slower(self) -> None: self.batch=max(1,self.batch//2)
    def action_pan(self, dr: int, dc: int) -> None:
        self.following=False; self.row+=dr; self.col+=dc; self.draw_board()
    def action_follow(self) -> None: self.following=not self.following
    def action_seek_start(self) -> None: self.playing=False; self.seek(0); self.draw_board()
    def action_seek_end(self) -> None: self.playing=False; self.seek(len(self.events)); self.draw_board()


def main() -> None:
    parser=argparse.ArgumentParser(description='Replay the real solver events in Textual')
    parser.add_argument('--example',action='store_true')
    parser.add_argument('--input',type=Path)
    parser.add_argument('--serial',action='store_true')
    parser.add_argument('--workers',type=int,default=8)
    args=parser.parse_args()
    if args.example: puzzle=solver.EXAMPLE
    elif args.input: puzzle=args.input.read_text()
    else:
        from get_input import GetInput
        puzzle=GetInput().input
    board=solver.Board.from_input(puzzle)
    initial={p.coordinate:p.trace for row in board.grid for p in row}
    board.propagate()
    owners={c:i.id for i in board.get_islands() for c in i.cells}
    recorder=solver.RecordingEventSink()
    print('Recording solver events...')
    with redirect_stdout(io.StringIO()):
        cost=solver.solve_2(puzzle,sink=recorder,parallel=not args.serial,max_workers=args.workers)
    # Preserve the delivered event order, including each worker's local sequence.
    ParlorApp(initial,owners,recorder.events,cost).run()


if __name__=='__main__':
    main()
