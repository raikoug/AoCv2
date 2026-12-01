use aoclib::read_input_or_exit;

const YEAR: i32 = 2026;
const DAY: u8 = 1;

fn part1(_input: &str) -> i64 {
    let mut first: (i32, i32) = (0,0);
    let mut second: (i32, i32) = (0,0);
    let mut third: (i32, i32) = (0,0);
    let mut seen: Vec<i32> = Vec::new();
    let input_int: Vec<i32> = _input.lines().map(|line: &str| line.parse::<i32>().unwrap() ).collect() ;
    
    input_int.iter().copied().for_each( |val_int: i32| {
        if seen.contains(&val_int) {
            
        }
        else {
            seen.push(val_int);
            let tmp: i32 = input_int.iter().filter(|x| **x == val_int).count().try_into().unwrap();
            if tmp > first.1 {
                third = second;
                second = first;
                first = (val_int,tmp);
            }
            else if  tmp > second.1 {
                third = second;
                second = (val_int,tmp);
            }
            else if tmp > third.1 {
                third = (val_int,tmp);
            }
        } 
    }
        
    );
    let res: i64 = i64::from(first.0)
    * i64::from(second.0)
    * i64::from(third.0);
    res
}

fn part2(_input: &str) -> i64 {
    let max_len: i32 = _input.lines().count().try_into().unwrap();
    let mut first: (i32, i32) = (0,max_len);
    let mut second: (i32, i32) = (0,max_len);
    let mut third: (i32, i32) = (0,max_len);
    let mut seen: Vec<i32> = Vec::new();
    let input_int: Vec<i32> = _input.lines().map(|line: &str| line.parse::<i32>().unwrap() ).collect() ;
    
    input_int.iter().copied().for_each( |val_int: i32| {
        if seen.contains(&val_int) {
            
        }
        else {
            seen.push(val_int);
            let tmp: i32 = input_int.iter().filter(|x| **x == val_int).count().try_into().unwrap();
            if tmp < first.1 {
                third = second;
                second = first;
                first = (val_int,tmp);
            }
            else if  tmp < second.1 {
                third = second;
                second = (val_int,tmp);
            }
            else if tmp < third.1 {
                third = (val_int,tmp);
            }
        } 
    }
        
    );
    let res: i64 = i64::from(first.0)
    * i64::from(second.0)
    * i64::from(third.0);
    res
}

fn main() {
    let input = read_input_or_exit(YEAR, DAY, 1);
    println!("Part 1: {}", part1(&input));
    println!("Part 2: {}", part2(&input));
}
