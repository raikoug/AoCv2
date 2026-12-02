use aoclib::read_input_or_exit;
use std::cmp::Reverse;

const YEAR: i32 = 2026;
const DAY: u8 = 2;

fn color_value(color: char) -> i64 {
    match color {
        'r' => 6,
        'v' => 5,
        'b' => 4,
        'g' => 3,
        'y' => 2,
        'o' => 1,
        _ => panic!("Invalid color: {color}"),
    }
}

fn find_cost(start: char, end: char) -> i64 {
    
    (color_value(end) - color_value(start) - 1).rem_euclid(6) + 1
    
}

fn part1(_input: &str) -> i64 {
    let mut res: i64 = 0;
    let mut start: char = 'r';

    _input.trim().chars().for_each(|end: char| {
        res += find_cost(start, end);
        start = end;
    });
    res
}

fn part2(_input: &str) -> i64 {
    let mut path: Vec<char> = _input.trim().chars().collect();
    let mut res: i64 = 0;
    let mut start: char = 'r';

    path.sort_by_key(|&c| Reverse(color_value(c)));


    path.into_iter().for_each(|end: char| {
        res += find_cost(start, end);
        start = end;
    });
    res
}

fn main() {
    let input = read_input_or_exit(YEAR, DAY, 1);
    println!("Part 1: {}", part1(&input));
    println!("Part 2: {}", part2(&input));
}
