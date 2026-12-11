# python/get_input.py
from __future__ import annotations

import inspect
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional


CHECKOUT_ROOT = Path(__file__).resolve().parents[1]


class GetInput:
    """
    Helper per caricare l'input di Advent of Code.

    Convenzione attesa per il file chiamante:
        ./python/aoc_solutions/{year}/day_{NN}.py

    Convenzione per i dati:
        ./data/{year}/day_{NN}/input_{part}.txt
    """
    input: str
    input_list: list[str]

    def __init__(
        self,
        *,
        part: int = 1,
        year: Optional[int] = None,
        day: Optional[int] = None,
        root: Optional[Path] = None,
    ) -> None:
        # Chi mi ha chiamato? (file day_XX.py)
        stack = inspect.stack()
        # 0 = questo __init__
        # 1 = punto dove è stato fatto GetInput()
        caller_frame = stack[1]
        caller_file = Path(caller_frame.filename).resolve()
        self.caller_file = caller_file

        # Se year non è passato, provo a inferirlo dalla cartella
        if year is None:
            parent_name = caller_file.parent.name  # es. "2024"
            try:
                year = int(parent_name)
            except ValueError as exc:
                raise ValueError(
                    f"Impossibile inferire l'anno dalla cartella '{parent_name}'. "
                    "Passa 'year=' esplicitamente a GetInput(...)."
                ) from exc

        # Se day non è passato, provo a inferirlo dal nome file
        if day is None:
            stem = caller_file.stem  # es. "day_01"
            prefix = "day_"
            suffixes: list[str] = ["_not_mine", "_tui", "_astar",
                                   "_game"]
            if stem.startswith(prefix):
                num_str = stem[len(prefix) :]
                for suffix in suffixes:
                    num_str = num_str.replace(suffix, "")
                try:
                    day = int(num_str)
                except ValueError as exc:
                    raise ValueError(
                        f"Impossibile inferire il giorno dal nome file '{stem}'. "
                        "Atteso qualcosa tipo 'day_01.py'."
                    ) from exc
            else:
                raise ValueError(
                    f"Impossibile inferire il giorno dal nome file '{stem}'. "
                    "Atteso qualcosa tipo 'day_01.py'."
                )

        self.year: int = year
        self.day: int = day
        self.part: int = part

        if root is None:
            configured_root = os.getenv("AOC_ROOT")
            root = Path(configured_root) if configured_root else CHECKOUT_ROOT
        self.root: Path = root

        # Path dell'input
        self.path: Path = (
            self.root
            / "data"
            / str(self.year)
            / f"day_{self.day:02d}"
            / f"input_{self.part}.txt"
        )

        try:
            self.input = self.path.read_text(encoding="utf-8")
        except FileNotFoundError:
            if self.part != 1:
                raise
            self._download_input()
            self.input = self.path.read_text(encoding="utf-8")

        self.input_list = self.input.splitlines()

    def _download_input(self) -> None:
        if not os.getenv("AOC_SESSION"):
            raise FileNotFoundError(
                f"File di input non trovato: {self.path}\n"
                "Imposta AOC_SESSION nell'ambiente del processo per il download automatico."
            ) from None

        command = [
            sys.executable, str(CHECKOUT_ROOT / "tools" / "get_day.py"),
            "--input-only", "-y", str(self.year), "-d", str(self.day),
        ]
        try:
            subprocess.run(command, env={**os.environ, "AOC_ROOT": str(self.root)}, check=True)
        except (OSError, subprocess.CalledProcessError) as error:
            raise FileNotFoundError(
                f"File di input non trovato: {self.path}\nDownload fallito: {error}"
            ) from None

