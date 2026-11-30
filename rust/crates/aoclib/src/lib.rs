use std::env;
use std::fs;
use std::io;
use std::path::{Path, PathBuf};
use std::process::{self, Command};

fn checkout_root() -> io::Result<&'static Path> {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .ancestors()
        .nth(3)
        .ok_or_else(|| io::Error::other("Impossibile trovare la root di AoCv2"))
}

/// Usa AOC_ROOT oppure la root del repository che contiene questo crate.
pub fn repo_root() -> io::Result<PathBuf> {
    if let Some(root) = env::var_os("AOC_ROOT").filter(|root| !root.is_empty()) {
        return Ok(PathBuf::from(root));
    }

    checkout_root().map(Path::to_path_buf)
}

/// Costruisce il path dell'input:
///   ./data/{year}/day_{day}/input_{part}.txt
pub fn input_path(year: i32, day: u8, part: u8) -> io::Result<PathBuf> {
    let root = repo_root()?;
    let path = root
        .join("data")
        .join(year.to_string())
        .join(format!("day_{:02}", day))
        .join(format!("input_{}.txt", part));

    Ok(path)
}

/// Legge l'input come String.
pub fn read_input(year: i32, day: u8, part: u8) -> io::Result<String> {
    let path = input_path(year, day, part)?;
    fs::read_to_string(&path)
        .map_err(|error| io::Error::new(error.kind(), format!("{}: {error}", path.display())))
}

fn download_input(year: i32, day: u8) -> io::Result<()> {
    if env::var_os("AOC_SESSION").is_none_or(|token| token.is_empty()) {
        return Err(io::Error::other(
            "AOC_SESSION manca nell'ambiente del processo Rust. Impostala per il download automatico.",
        ));
    }

    let checkout = checkout_root()?;
    let (venv_path, fallback) = if cfg!(windows) {
        (".venv/Scripts/python.exe", "python")
    } else {
        (".venv/bin/python", "python3")
    };
    let venv_python = checkout.join(venv_path);
    let python = if venv_python.is_file() {
        venv_python
    } else {
        PathBuf::from(fallback)
    };
    let status = Command::new(&python)
        .arg(checkout.join("tools/get_day.py"))
        .args([
            "--input-only",
            "-y",
            &year.to_string(),
            "-d",
            &day.to_string(),
        ])
        .status()
        .map_err(|error| {
            io::Error::other(format!("Impossibile avviare {}: {error}", python.display()))
        })?;
    if !status.success() {
        return Err(io::Error::other(format!(
            "Il downloader ha restituito {status}."
        )));
    }
    Ok(())
}

/// Legge l'input e prova a scaricare input_1.txt se manca.
pub fn read_input_or_exit(year: i32, day: u8, part: u8) -> String {
    let input = read_input(year, day, part).or_else(|error| {
        if error.kind() != io::ErrorKind::NotFound || part != 1 {
            return Err(error);
        }
        download_input(year, day)
            .map_err(|download_error| io::Error::other(format!("{error}\n{download_error}")))?;
        read_input(year, day, part)
    });

    match input {
        Ok(input) => input,
        Err(error) => {
            eprintln!("Impossibile leggere l'input AoC: {error}");
            process::exit(1);
        }
    }
}
