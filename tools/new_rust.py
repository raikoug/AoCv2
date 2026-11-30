#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

import get_day


def ensure_workspace_member(rust_root: Path, member_path: str) -> None:
    """
    Assicura che `member_path` (es. "crates/y2024") sia presente
    nella lista `members = [ ... ]` di rust/Cargo.toml.
    Non fa parsing TOML serio: modifica solo la lista members come testo.
    """
    cargo_toml = rust_root / "Cargo.toml"
    if not cargo_toml.exists():
        print(f"[ERRORE] Non trovo {cargo_toml}. Inizializza prima il workspace Rust.", file=sys.stderr)
        sys.exit(1)

    text = cargo_toml.read_text(encoding="utf-8")
    target = f'"{member_path}"'

    if target in text:
        # già presente
        return

    lines = text.splitlines()
    start_idx = None
    for i, line in enumerate(lines):
        if "members" in line and "[" in line:
            start_idx = i
            break

    if start_idx is None:
        print(
            "[WARN] Non ho trovato una sezione 'members = [ ... ]' in rust/Cargo.toml. "
            "Aggiungi il crate al workspace manualmente, se necessario.",
            file=sys.stderr,
        )
        return

    # trova la riga con ']'
    end_idx = start_idx + 1
    while end_idx < len(lines) and "]" not in lines[end_idx]:
        end_idx += 1

    if end_idx >= len(lines):
        print(
            "[WARN] Non sono riuscito a trovare la chiusura ']' per la lista members.",
            file=sys.stderr,
        )
        return

    # Inseriamo il nuovo membro prima della riga con ']'
    indent = "    "
    lines.insert(end_idx, f'{indent}{target},')

    new_text = "\n".join(lines) + "\n"
    cargo_toml.write_text(new_text, encoding="utf-8")
    print(f"[OK] Aggiunto {member_path} a rust/Cargo.toml")


def create_year_crate(rust_root: Path, year: int) -> Path:
    """
    Assicura che esista il crate rust/crates/y{year}/ con un Cargo.toml base.
    Non sovrascrive Cargo.toml se già esiste.
    Restituisce il path del crate.
    """
    crates_dir = rust_root / "crates"
    aoclib_dir = crates_dir / "aoclib"

    if not aoclib_dir.joinpath("Cargo.toml").exists():
        print(
            f"[ERRORE] Non trovo {aoclib_dir}/Cargo.toml. Inizializza prima il crate aoclib.",
            file=sys.stderr,
        )
        sys.exit(1)

    year_crate_dir = crates_dir / f"y{year}"
    year_crate_dir.mkdir(parents=True, exist_ok=True)

    cargo_toml = year_crate_dir / "Cargo.toml"
    if not cargo_toml.exists():
        cargo_content = f"""[package]
name = "y{year}"
version = "0.1.0"
edition = "2021"

[dependencies]
aoclib = {{ path = "../aoclib" }}
"""
        cargo_toml.write_text(cargo_content, encoding="utf-8")
        print(f"[OK] Creato {cargo_toml}")
    else:
        print(f"[INFO] {cargo_toml} esiste già, non lo modifico.")

    # assicuriamo che sia nel workspace
    ensure_workspace_member(rust_root, f"crates/y{year}")

    return year_crate_dir


def create_day_file(year_crate_dir: Path, year: int, day: int) -> None:
    """
    Crea src/bin/day_{NN}.rs per il crate dell'anno, se non esiste.
    """
    bin_dir = year_crate_dir / "src" / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)

    day_file = bin_dir / f"day_{day:02d}.rs"
    if day_file.exists():
        print(f"[ERRORE] Il file {day_file} esiste già, non lo sovrascrivo.", file=sys.stderr)
        sys.exit(1)

    template = f"""use aoclib::read_input_or_exit;

const YEAR: i32 = {year};
const DAY: u8 = {day};

fn part1(_input: &str) -> i64 {{
    // TODO: implementa la logica della parte 1
    0
}}

fn part2(_input: &str) -> i64 {{
    // TODO: implementa la logica della parte 2
    0
}}

fn main() {{
    let input = read_input_or_exit(YEAR, DAY, 1);
    println!("Part 1: {{}}", part1(&input));
    println!("Part 2: {{}}", part2(&input));
}}
"""
    with day_file.open("x", encoding="utf-8") as file:
        file.write(template)
    print(f"[OK] Creato {day_file}")


def main() -> None:
    args = get_day.parse_args("Crea una soluzione Rust per un giorno di Advent of Code.")
    year, day = args.year, args.day
    rust_root = get_day.ROOT / "rust"
    if (rust_root / "crates" / f"y{year}" / "src" / "bin" / f"day_{day:02d}.rs").exists():
        raise SystemExit(f"La soluzione Rust per {year}/{day} esiste già.")
    get_day.ensure_day_data(year, day)
    create_day_file(create_year_crate(rust_root, year), year, day)


if __name__ == "__main__":
    main()
