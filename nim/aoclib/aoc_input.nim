import std/[os, strformat]

const RepoRoot = currentSourcePath().parentDir().parentDir().parentDir()

proc readInput*(year: int; day: int; part: int = 1): string =
  ## Legge l'input dalla root del progetto o dalla root indicata da AOC_ROOT.
  let overrideRoot = getEnv("AOC_ROOT")
  let root = if overrideRoot.len == 0: RepoRoot else: overrideRoot
  let path = root / "data" / $year / &"day_{day:02}" / &"input_{part}.txt"
  readFile(path)

proc readLines*(year: int; day: int; part: int = 1): string =
  ## Alias di readInput mantenuto per compatibilità.
  readInput(year, day, part)
