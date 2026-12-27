// levels.js — Gearworks level data (static layout + par + three hint lines per level).
// Legend: # wall · . floor · @ player start · G crate · * cog · E exit · > < ^ v conveyor
//         1 2 3 pressure plates (colors) · A B C gates (colors; open iff every plate of that color holds a crate)
//         a b paired portals (teleport the player only)
export const LEVELS = [
  {
    id: 1,
    name: 'First Gear',
    par: 8,
    rows: [
      '#########',
      '#...#...#',
      '#.@.#.E.#',
      '#.G.A...#',
      '#.1.#*..#',
      '#########',
    ],
    hints: [
      '把齿轮箱推到数字踏板上，闸门就会打开。',
      '收集全部小齿轮后才能从出口离开。',
      '按 Z 可以撤销，按 R 重来。',
    ],
  },
  {
    id: 2,
    name: 'Conveyor',
    par: 11,
    rows: [
      '###########',
      '#.....#...#',
      '#.@...A>E.#',
      '#.G...#...#',
      '#.1...#...#',
      '#..*..#...#',
      '###########',
    ],
    hints: [
      '踏板需要齿轮箱压住，推动它之前先想好退路。',
      '传送带会把你向箭头方向多送一格。',
      '先拿小齿轮，再走出口。',
    ],
  },
  {
    id: 3,
    name: 'Twin Colors',
    par: 26,
    rows: [
      '###########',
      '#..*...#.E#',
      '#.@..G.#..#',
      '#......#B##',
      '#.G..2.#A##',
      '#..1.*...##',
      '###########',
    ],
    hints: [
      '同色踏板全部压住，同色闸门才会打开。',
      '两个箱子分别对应 1 号与 2 号踏板（1→A，2→B）。',
      '先想好站位：箱子推进死角就按 Z 撤销。',
    ],
  },
  {
    id: 4,
    name: 'Portal Loop',
    par: 27,
    rows: [
      '############',
      '#....*###.E#',
      '#.@...###A##',
      '#..G..###B##',
      '#.1.2.##>.##',
      '#...G.##.*##',
      '#a....#b..##',
      '############',
    ],
    hints: [
      '箱子不能穿过传送门，只有你能。',
      '先压好左侧两个踏板打开 A、B 闸门。',
      '踩上左侧的 a 会出现在右侧的 b；右侧传送带会把你送进竖井。',
    ],
  },
  {
    id: 5,
    name: 'Clocktower Core',
    par: 26,
    rows: [
      '#############',
      '#...#..##E###',
      '#.@.#.*##A###',
      '#..G...##B###',
      '#.##.2.#...##',
      '#.1.G..#>.*##',
      '#a...#.#b.###',
      '#############',
    ],
    hints: [
      '左侧两个箱子要分别压住 1 号与 2 号踏板。',
      '右侧竖井：从传送门 b 出来向上踩传送带，再穿过 B、A 两道闸门。',
      '别忘了右上角与右侧的小齿轮，全部收集后出口才会开启。',
    ],
  },
];
