"""NEON BROADCAST // AoC 2026 day 10. Run beside day_10_astar.py."""
from __future__ import annotations

import argparse
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from hashlib import sha256
import json
from heapq import heappop, heappush
from math import prod, sin, pi
from pathlib import Path
from time import monotonic
from typing import Any

import day_10_astar as solver

ROOT = Path(__file__).resolve().parent
PALETTE = ((53, 246, 255), (255, 76, 195), (174, 255, 80), (255, 196, 67), (155, 115, 255), (255, 111, 73))
BG = (7, 10, 23)
TEXT = (223, 239, 251)
MUTED = (119, 151, 177)
CYAN = PALETTE[0]

@dataclass(frozen=True, slots=True)
class Level:
    maze: solver.Maze
    board: solver.BroadcastMaze
    optimum: int
    solution: tuple[int, ...]
    routes: tuple[dict[int, int], ...] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, 'routes', tuple(
            shortest_route_tree(self.board, goal) for goal in self.board.goal
        ))

    def hint_paths(self, state: solver.P2State) -> tuple[tuple[solver.P, ...], ...]:
        paths: list[tuple[solver.P, ...]] = []
        for node, goal, route in zip(state, self.board.goal, self.routes):
            nodes = [node]
            while node != goal:
                node = route[node]
                nodes.append(node)
            paths.append(self.board.decode(tuple(nodes)))
        return tuple(paths)


def shortest_route_tree(board: solver.BroadcastMaze, goal: int) -> dict[int, int]:
    # Individual moves between adjacent free cells are reversible.
    # Each entry points one step closer to the shelter.
    next_hop: dict[int, int] = {goal: goal}
    queue: deque[int] = deque([goal])
    while queue:
        node = queue.popleft()
        for neighbor in board.transitions[node]:
            if neighbor not in next_hop:
                next_hop[neighbor] = node
                queue.append(neighbor)
    return next_hop

@dataclass(slots=True)
class Run:
    levels: list[Level]
    index: int = 0
    state: solver.P2State = ()
    moves: int = 0
    history: list[int] = field(default_factory=list)
    results: list[int] = field(default_factory=list)
    started: float = field(default_factory=monotonic)

    def __post_init__(self) -> None:
        self.reset_level()

    @property
    def level(self) -> Level:
        return self.levels[self.index]

    @property
    def done(self) -> bool:
        return len(self.results) == len(self.levels)

    @property
    def solved(self) -> bool:
        return self.level.board.is_solved(self.state)

    def reset_level(self) -> None:
        self.state = self.level.board.initial
        self.moves = 0
        self.history.clear()

    def move(self, direction: int) -> bool:
        if self.done or self.solved:
            return False
        self.state = self.level.board.broadcast_move(self.state, direction)
        self.moves += 1  # Even a broadcast blocked for every robot costs one.
        self.history.append(direction)
        return self.solved

    def advance(self) -> None:
        if not self.solved or self.done:
            return
        self.results.append(self.moves)
        if not self.done:
            self.index += 1
            self.reset_level()

    @property
    def optimum(self) -> int:
        return prod(level.optimum for level in self.levels)


def load_scores(path: Path, campaign: str) -> list[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        rows = data.get(campaign, [])
        return sorted([r for r in rows if isinstance(r, dict) and isinstance(r.get('score'), int) and isinstance(r.get('seconds'), (int, float))], key=lambda r: (r['score'], r['seconds']))
    except (OSError, ValueError, AttributeError, TypeError):
        return []


def save_score(path: Path, campaign: str, run: Run, name: str) -> None:
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    rows = load_scores(path, campaign)
    rows.append({'name': name, 'date': datetime.now().isoformat(timespec='seconds'),
                 'score': prod(run.results), 'optimal': run.optimum,
                 'moves': run.results.copy(), 'seconds': round(monotonic()-run.started, 2)})
    data[campaign] = sorted(rows, key=lambda r: (r['score'], r['seconds']))[:100]
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
    temp.replace(path)


def optimal_sequence(board: solver.BroadcastMaze) -> tuple[int, ...]:
    """A* with predecessor tracking; shares the solver's pattern heuristic."""
    heuristic = solver.BroadcastHeuristic.build(board)
    initial_h = heuristic.estimate(board.initial)
    if initial_h is None:
        raise ValueError('No broadcast solution')
    heap: list[tuple[int, int, solver.P2State]] = [(initial_h, 0, board.initial)]
    best_g: dict[solver.P2State, int] = {board.initial: 0}
    parent: dict[solver.P2State, tuple[solver.P2State, int]] = {}
    while heap:
        _, negative_g, state = heappop(heap)
        g = -negative_g
        if g != best_g[state]:
            continue
        if board.is_solved(state):
            sequence: list[int] = []
            while state != board.initial:
                state, direction = parent[state]
                sequence.append(direction)
            return tuple(reversed(sequence))
        for direction in range(len(solver.DIRECTIONS)):
            successor = board.broadcast_move(state, direction)
            previous = best_g.get(successor)
            if previous is not None and previous <= g + 1:
                continue
            h = heuristic.estimate(successor)
            if h is None:
                continue
            best_g[successor] = g + 1
            parent[successor] = (state, direction)
            heappush(heap, (g + 1 + h, -g - 1, successor))
    raise ValueError('No broadcast solution')


def prepare(text: str) -> tuple[list[Level], str]:
    mazes = solver.parse_mazes(text)
    if not mazes:
        raise ValueError('No mazes found')
    levels: list[Level] = []
    for i, maze in enumerate(mazes, 1):
        board = solver.BroadcastMaze.from_maze(maze)
        solution = optimal_sequence(board)
        optimum = len(solution)
        levels.append(Level(maze, board, optimum, solution))
        print(f'LEVEL {i:02}/{len(mazes):02} // OPTIMAL {optimum}', flush=True)
    normalized = '\n\n'.join('\n'.join(''.join(row) for row in m.grid) for m in mazes)
    return levels, sha256(normalized.encode()).hexdigest()


def play(levels: list[Level], campaign: str, name: str, score_path: Path, assets: Path) -> None:
    import pygame as pg
    pg.init()
    screen = pg.display.set_mode((1280, 800), pg.RESIZABLE)
    pg.display.set_caption('NEON BROADCAST // AoC 2026.10')
    clock = pg.time.Clock()
    fonts = {n: pg.font.SysFont('monospace', n, bold=n >= 24) for n in (14, 17, 20, 24, 34)}
    run = Run(levels)
    leaderboard = False
    hints = False
    simulation = False
    paused = False
    speed = 5
    speed_text = str(speed)
    editing_speed = False
    next_move_at = monotonic()
    hint_key: tuple[int, solver.P2State] | None = None
    hint_paths: tuple[tuple[solver.P, ...], ...] = ()
    saved = False
    save_error = ''
    win_at: float | None = None
    old_state = run.state
    move_at = 0.0
    scores = load_scores(score_path, campaign)
    images = {}
    for key in ('robot', 'crystal'):
        file = assets / f'{key}.png'
        if file.exists():
            try:
                images[key] = pg.image.load(str(file)).convert_alpha()
            except pg.error as exc:
                print(f'Asset {file}: {exc}')
    scaled = {}

    def label(text: str, x: int, y: int, size: int = 17, color: tuple[int,int,int] = TEXT) -> None:
        screen.blit(fonts[size].render(text, True, color), (x, y))

    def sprite(key: str, size: int, center: tuple[int,int]) -> bool:
        if key not in images:
            return False
        cache_key = (key, size)
        if cache_key not in scaled:
            image = images[key]
            ratio = size / max(image.get_size())
            scaled[cache_key] = pg.transform.smoothscale(image, (max(1,int(image.get_width()*ratio)), max(1,int(image.get_height()*ratio))))
        image = scaled[cache_key]
        screen.blit(image, image.get_rect(center=center))
        return True

    def glow(center: tuple[int,int], radius: int, color: tuple[int,int,int]) -> None:
        radius = max(1,radius)
        s = pg.Surface((radius*2+2, radius*2+2), pg.SRCALPHA)
        for k in (1.0, .75, .5):
            pg.draw.circle(s, (*color, 24), (radius+1,radius+1), max(1,int(radius*k)))
        screen.blit(s, (center[0]-radius-1, center[1]-radius-1), special_flags=pg.BLEND_RGBA_ADD)

    keys = {pg.K_DOWN:0, pg.K_s:0, pg.K_RIGHT:1, pg.K_d:1, pg.K_UP:2, pg.K_w:2, pg.K_LEFT:3, pg.K_a:3}
    def commit_speed() -> None:
        nonlocal speed, speed_text, editing_speed, next_move_at
        if speed_text.isdecimal():
            speed = max(1, min(60, int(speed_text)))
        speed_text = str(speed)
        editing_speed = False
        next_move_at = monotonic() + 1 / speed

    def new_run(auto: bool) -> None:
        nonlocal run, simulation, paused, saved, win_at, old_state
        nonlocal leaderboard, save_error, next_move_at, move_at, hint_key
        run = Run(levels)
        simulation = auto
        paused = False
        saved = False
        win_at = None
        old_state = run.state
        leaderboard = False
        save_error = ''
        move_at = 0.0
        hint_key = None
        next_move_at = monotonic() + 1 / speed

    def send(direction: int, now: float) -> None:
        nonlocal old_state, move_at, win_at
        old_state = run.state
        move_at = now
        if run.move(direction):
            win_at = now

    running = True
    while running:
        now = monotonic()
        mode_rect = pg.Rect(24, 164, 220, 32)
        speed_rect = pg.Rect(435, 164, 68, 32)
        for event in pg.event.get():
            if event.type == pg.QUIT:
                running = False
            elif event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
                if not leaderboard and not run.done and speed_rect.collidepoint(event.pos):
                    if not editing_speed:
                        speed_text = ''
                    editing_speed = True
                else:
                    if editing_speed:
                        commit_speed()
                    if not leaderboard and not run.done and mode_rect.collidepoint(event.pos):
                        new_run(not simulation)
            elif event.type == pg.KEYDOWN:
                if editing_speed:
                    if event.key in (pg.K_RETURN, pg.K_KP_ENTER, pg.K_TAB):
                        commit_speed()
                    elif event.key == pg.K_ESCAPE:
                        speed_text = str(speed)
                        commit_speed()
                    elif event.key == pg.K_BACKSPACE:
                        speed_text = speed_text[:-1]
                    elif event.unicode in '0123456789' and event.unicode and len(speed_text) < 3:
                        speed_text += event.unicode
                    continue
                if event.key in (pg.K_ESCAPE, pg.K_q):
                    running = False
                elif event.key == pg.K_m:
                    new_run(not simulation)
                elif event.key == pg.K_SPACE and simulation:
                    paused = not paused
                    next_move_at = now + 1 / speed
                elif event.key == pg.K_h:
                    hints = not hints
                elif event.key == pg.K_l:
                    leaderboard = not leaderboard
                    next_move_at = now + 1 / speed
                elif event.key == pg.K_n and run.done:
                    new_run(simulation)
                elif not leaderboard and not run.done and win_at is None:
                    if event.key == pg.K_r:
                        run.reset_level(); old_state = run.state; move_at = 0
                        next_move_at = now + 1 / speed
                    elif event.key in keys and not simulation:
                        send(keys[event.key], now)
        if simulation and not paused and not editing_speed and not leaderboard and not run.done and win_at is None and now >= next_move_at:
            if run.moves < len(run.level.solution):
                send(run.level.solution[run.moves], now)
            next_move_at = now + 1 / speed
        if win_at is not None and now-win_at >= 0.85 and not leaderboard and not editing_speed and not (simulation and paused):
            run.advance(); old_state = run.state; move_at = 0; win_at = None
            next_move_at = now + 1 / speed
        if run.done and not saved:
            if not simulation:
                try:
                    save_score(score_path, campaign, run, name)
                    scores = load_scores(score_path, campaign)
                except OSError as exc:
                    save_error = f'Could not save score: {exc}'
            saved = True
        w,h = screen.get_size()
        screen.fill(BG)
        for y in range(0,h,4):
            pg.draw.line(screen,(10,15,28),(0,y),(w,y))
        label('NEON // BROADCAST',24,16,34,CYAN)
        label('AOC 2026.10   |   TIME CRYSTAL SYNCHRONIZATION',26,60,14,MUTED)
        pg.draw.line(screen,CYAN,(24,86),(max(24,w-24),86))
        if leaderboard or run.done:
            y = 104
            if run.done and not leaderboard:
                score = prod(run.results)
                label('SIMULATION COMPLETE' if simulation else 'ALL CRYSTALS SYNCHRONIZED',24,y,24,PALETTE[2]); y+=38
                label(f'SCORE {score}   /   OPTIMAL {run.optimum}',24,y,20); y+=30
                label(f'EXCESS {sum(run.results)-sum(l.optimum for l in levels)} instructions | +{(score/run.optimum-1)*100:.2f}% product',24,y,17,PALETTE[1]); y+=28
                label('N: new run   M: switch mode   L: leaderboard   Q: exit',24,y,14,MUTED); y+=30
                if simulation:
                    label('SIMULATION // not saved to human leaderboard',24,y,14,CYAN); y+=24
                if save_error:
                    label(save_error[:100],24,y,14,PALETTE[1]); y+=24
            label('LOCAL LEADERBOARD // LOWER IS BETTER',24,y,24,CYAN); y+=40
            for i,row in enumerate(scores[:max(0,min(10,(h-y-45)//30))],1):
                label(f'{i:02}  {str(row.get("name","PLAYER"))[:16]:16}  {row["score"]:>16}   +{(row["score"]/run.optimum-1)*100:7.2f}%   {row["seconds"]:7.1f}s',24,y,17,PALETTE[2] if i==1 else TEXT); y+=30
            if not scores: label('No completed runs yet.',24,y,17,MUTED)
            label('L: toggle leaderboard   M: switch mode   Q: exit',24,h-28,14,MUTED)
        else:
            level = run.level
            label(f'SECTOR {run.index+1:02}/{len(levels):02}   |   ROBOTS {len(run.state)}',24,100,20)
            label(f'TX {run.moves:03}   /   OPTIMAL {level.optimum:03}   |   OVER TARGET {max(0,run.moves-level.optimum):03}',24,130,20,PALETTE[2] if run.moves<=level.optimum else PALETTE[1])
            pg.draw.rect(screen,(19,35,52),mode_rect,border_radius=5)
            pg.draw.rect(screen,PALETTE[2] if simulation else CYAN,mode_rect,1,border_radius=5)
            label('SIMULATION [M]' if simulation else 'MANUAL [M]',34,171,17,PALETTE[2] if simulation else CYAN)
            label('Mosse al secondo:',260,172,17,MUTED)
            pg.draw.rect(screen,(19,35,52),speed_rect,border_radius=4)
            pg.draw.rect(screen,PALETTE[2] if editing_speed else CYAN,speed_rect,2 if editing_speed else 1,border_radius=4)
            label((speed_text if editing_speed else str(speed)) + ('|' if editing_speed else ''),445,171,17,CYAN)
            if simulation:
                label('PAUSED [SPACE]' if paused else 'AUTO TX [SPACE]',520,172,17,PALETTE[1] if paused else PALETTE[2])
            grid = level.maze.grid
            rows,cols = len(grid),max(map(len,grid))
            tile = max(1,min(64,(w-48)//cols,(h-320)//rows))
            ox,oy = (w-cols*tile)//2,225+max(0,(h-320-rows*tile)//2)
            for r,line in enumerate(grid):
                for c,char in enumerate(line):
                    rect = pg.Rect(ox+c*tile,oy+r*tile,tile,tile)
                    pg.draw.rect(screen,(16,32,49) if char=='#' else (9,18,31),rect)
                    if char=='#':
                        pg.draw.rect(screen,(29,91,113),rect,1)
                        if tile>=12: pg.draw.line(screen,(35,120,143),rect.topleft,(rect.right-2,rect.top),1)
                    else: pg.draw.rect(screen,(16,29,44),rect,1)
            def center(p: solver.P) -> tuple[int,int]:
                return (ox+p[1]*tile+tile//2,oy+p[0]*tile+tile//2)
            if hints:
                key = (run.index, run.state)
                if key != hint_key:
                    hint_paths = level.hint_paths(run.state)
                    hint_key = key
                for i, path in enumerate(hint_paths):
                    if len(path) < 2:
                        continue
                    color = PALETTE[i % len(PALETTE)]
                    points = [center(p) for p in path]
                    dim = tuple(int(c * .24) for c in color)
                    pg.draw.lines(screen, dim, False, points, max(1, tile // 3))
                    pg.draw.lines(screen, color, False, points, max(1, tile // 12))
                    for j, point in enumerate(points[1:-1], 1):
                        radius = max(1, int(tile * (.045 + .035 * (1 + sin(now * 7 - j * .7)))))
                        pg.draw.circle(screen, color, point, radius)
            for i,p in enumerate(level.board.decode(level.board.goal)):
                x,y = center(p); color=PALETTE[i%len(PALETTE)]
                rad=max(1,int(tile*(.25+.045*sin(now*5+i))))
                glow((x,y),max(1,tile//2),color)
                if not sprite('crystal',max(1,int(tile*.65)),(x,y)):
                    points=[(x,y-rad),(x+rad,y),(x,y+rad),(x-rad,y)]
                    pg.draw.polygon(screen,color,points)
                    pg.draw.line(screen,TEXT,(x,y-rad),(x,y+rad),1)
            alpha=min(1.,max(0.,(now-move_at)/min(.10, 1 / speed) if simulation else (now-move_at)/.10))
            for i,(p,old) in enumerate(zip(level.board.decode(run.state),level.board.decode(old_state))):
                x,y=center(p); px,py=center(old); x=int(px+(x-px)*alpha); y=int(py+(y-py)*alpha)
                color=PALETTE[i%len(PALETTE)]; radius=max(1,int(tile*.33))
                glow((x,y),max(1,tile//2),color)
                if not sprite('robot',max(1,int(tile*.8)),(x,y)):
                    rect=pg.Rect(x-radius,y-radius,radius*2,radius*2)
                    pg.draw.rect(screen,(19,35,52),rect,border_radius=max(0,radius//3)); pg.draw.rect(screen,color,rect,1,border_radius=max(0,radius//3))
                    pg.draw.circle(screen,color,(x-radius//3,y),max(1,radius//5)); pg.draw.circle(screen,color,(x+radius//3,y),max(1,radius//5))
                if run.state[i]==level.board.goal[i]: pg.draw.circle(screen,PALETTE[2],(x,y),max(1,tile//2-1),1)
            synced=sum(a==b for a,b in zip(run.state,level.board.goal))
            label(f'SYNC {synced}/{len(run.state)}   |   LAST TX: '+''.join('DRUL'[d] for d in run.history[-38:]),24,h-80,17,PALETTE[2] if run.solved else TEXT)
            label('SPACE: pause   M: manual (new run)   R: reset   L: records' if simulation else 'WASD / ARROWS: broadcast   R: reset   M: simulation (new run)   L: records',24,h-45,14,MUTED)
            label('H: individual routes [' + ('ON' if hints else 'OFF') + ']',24,h-24,14,CYAN if hints else MUTED)
            if win_at is not None: label('SECTOR SYNCHRONIZED',24,200,20,PALETTE[2])
        pg.display.flip()
        clock.tick(60)
    pg.quit()


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group()
    source.add_argument('--example',action='store_true')
    source.add_argument('--input',type=Path)
    parser.add_argument('--name',default='PLAYER')
    parser.add_argument('--assets',type=Path,default=ROOT/'day_10_assets')
    parser.add_argument('--scores',type=Path,default=ROOT/'day_10_leaderboard.json')
    args=parser.parse_args()
    if args.example: text=solver.EXAMPLE
    elif args.input: text=args.input.read_text(encoding='utf-8')
    else:
        from get_input import GetInput
        text=GetInput().input
    levels,campaign=prepare(text)
    play(levels,campaign,args.name,args.scores,args.assets)

if __name__=='__main__':
    main()
