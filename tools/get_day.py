from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as md


ROOT = Path(__file__).resolve().parents[1]


def parse_args(description: str, *, download_options: bool = False) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=description
    )
    parser.add_argument(
        "-y", "--year",
        type=int,
        help="Anno (es. 2024)"
    )
    parser.add_argument(
        "-d", "--day",
        type=int,
        help="Giorno (1-25)"
    )

    if download_options:
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument(
            "--refresh-instructions", action="store_true",
            help="Aggiorna il testo del problema dopo aver sbloccato la parte 2.",
        )
        mode.add_argument(
            "--input-only", action="store_true",
            help="Scarica solo input_1.txt se manca.",
        )

    args = parser.parse_args()

    # Se uno solo dei due è presente → errore
    if (args.year is None) ^ (args.day is None):  # XOR
        parser.error("Devi specificare *entrambi* -y/--year e -d/--day, oppure nessuno.")

    # Nessun argomento → usa oggi
    if args.year is None and args.day is None:
        today = date.today()
        if today.month != 12:
            parser.error("Fuori dicembre, specifica anno e giorno con -y e -d.")
        args.year = today.year
        args.day = today.day

    if args.year < 2015 or not 1 <= args.day <= 25:
        parser.error("Specifica un anno dal 2015 in poi e un giorno da 1 a 25.")
    return args


def get_session_token() -> str:
    token = os.getenv("AOC_SESSION")
    if not token:
        print(
            "Errore: variabile d'ambiente AOC_SESSION non impostata.\n"
            "AOC_SESSION=il_tuo_cookie_di_sessione_di_adventofcode",
            file=sys.stderr,
        )
        sys.exit(1)
    return token


def write_cached_text(path: Path, content: str) -> None:
    with NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as file:
        temporary_path = Path(file.name)
        try:
            file.write(content)
            file.close()
            temporary_path.replace(path)
        finally:
            temporary_path.unlink(missing_ok=True)


def download_instructions(
    session: requests.Session, year: int, day: int, day_dir: Path, *, refresh: bool = False
) -> None:
    instr_path = day_dir / "instructions.md"
    if instr_path.is_file() and not refresh:
        print(f"[SKIP] {instr_path} esiste già.")
        return

    url = f"https://adventofcode.com/{year}/day/{day}"
    print(f"[GET] {url}")
    resp = session.get(url, timeout=30)
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    articles = soup.find_all("article", class_="day-desc")
    if not articles:
        raise SystemExit(f"Nessun testo del problema trovato in {url}.")

    parts = [md(a.decode_contents()) for a in articles]
    content = "\n\n".join(parts)

    write_cached_text(instr_path, content)
    print(f"[OK] Scritto {instr_path}")


def download_input(session: requests.Session, year: int, day: int, day_dir: Path) -> None:
    input_path = day_dir / "input_1.txt"
    if input_path.is_file():
        print(f"[SKIP] {input_path} esiste già.")
        return

    url = f"https://adventofcode.com/{year}/day/{day}/input"
    print(f"[GET] {url}")
    resp = session.get(url, timeout=30)
    resp.raise_for_status()

    if resp.headers.get("Content-Type", "").partition(";")[0] != "text/plain":
        raise SystemExit(f"Risposta inattesa per {url}. Verifica AOC_SESSION.")

    # Mantengo una newline finale
    text = resp.text
    if not text.endswith("\n"):
        text += "\n"

    write_cached_text(input_path, text)
    print(f"[OK] Scritto {input_path}")


def ensure_day_data(
    year: int, day: int, *, refresh_instructions: bool = False, input_only: bool = False
) -> None:
    data_root = Path(os.getenv("AOC_ROOT") or ROOT)
    day_dir = data_root / "data" / str(year) / f"day_{day:02d}"
    if (day_dir / "input_1.txt").is_file() and (
        input_only or (not refresh_instructions and (day_dir / "instructions.md").is_file())
    ):
        print(f"[SKIP] Dati già presenti in {day_dir}")
        return

    token = get_session_token()
    day_dir.mkdir(parents=True, exist_ok=True)
    try:
        with requests.Session() as session:
            session.cookies.set("session", token, domain="adventofcode.com", path="/")
            session.headers["User-Agent"] = os.getenv(
                "AOC_USER_AGENT", "AoCv2 helper script (personal use)"
            )
            if not input_only:
                download_instructions(session, year, day, day_dir, refresh=refresh_instructions)
            download_input(session, year, day, day_dir)
    except requests.RequestException as exc:
        raise SystemExit(f"Download AoC fallito: {exc}") from None


def main() -> None:
    args = parse_args("Scarica input e testo di un giorno di Advent of Code.", download_options=True)
    ensure_day_data(
        args.year, args.day, refresh_instructions=args.refresh_instructions, input_only=args.input_only
    )


if __name__ == "__main__":
    main()
