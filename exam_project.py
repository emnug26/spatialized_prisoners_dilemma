#!/usr/bin/python3

#todo:
#   display a legend
#   implement 2-deep strategies (there are 64 of them) described on page 179
#   make the propagation happen in the diagonal as well. (each cell needs to play its SE and SW neighbors in additino to the current ones)
#   add a pause between games (every 200 rounds) so the output more or less legible.


import sys
from collections import namedtuple
from random import randint

WIDTH = int(sys.argv[1])
HEIGHT = int(sys.argv[2])

Strategy = namedtuple("Strategy", ["initial", "c_response", "d_response"])

class Cell:
    score: int
    strategy: Strategy
    south: 'Cell'
    east: 'Cell'
    north: 'Cell'
    west: 'Cell'
    def __init__(self, initial_strat):
        self.score = 0
        self.strategy = initial_strat

REWARDS = {
    (True, True): (3, 3),
    (True, False): (0, 5),
    (False, True): (5, 0),
    (False, False): (1, 1)
}
STRATEGIES = [
    Strategy(False, False, False),  #allways defect         black
    Strategy(False, False, True),   #suspicious_doormat     blue
    Strategy(False, True, False),   #suspicious_TFT         green
    Strategy(False, True, True),    #suspicious_pacifist    cyan
    Strategy(True, False, False),   #deceptive_defector     red
    Strategy(True, False, True),    #guillible_doormat      magenta
    Strategy(True, True, False),    #regular_TFT            yellow
    Strategy(True, True, True)      #regular_pacifist       white
]
STRATEGY_INDEX = {strategy: i for i, strategy in enumerate(STRATEGIES)}

def determine_new_strategy(player:Cell) -> Strategy:
    neighbors = (player.north, player.south, player.east, player.west)
    best = [player]
    for n in neighbors:
        if n.score > best[0].score:
            best = [n]
        elif n.score == best[0].score:
            best.append(n)
    return best[randint(0, len(best)-1)].strategy

def print_graphic(matrix):
    def color_block(cell: Cell) -> str:
        r = int(cell.strategy.initial) * 200
        g = int(cell.strategy.c_response) * 200
        b = int(cell.strategy.d_response) * 200

        # The next line requires some explanation:
        #    The string is surrounded by by '\033' - which executes an SGR (Select Graphic Rendition)
        #    '[' starts the sequence (it technically starts twice but '0m' just means reset to text mode)
        #    The data itself is a semicolon seperated value
        #    1st is the opcode - it means set the background color
        #    2nd is the mode - 2 means use 24-bit RGB truecolor
        #    and the rest are the color intensities. (0-255)
        #    m signifies the end of the control sequence. (it is required)
        #    the two spaces are necessary for the color to have something to 'paint'
        return f'\033[48;2;{r};{g};{b}m  \033[0m'
    for row in range(HEIGHT):
        line=''
        for col in range(WIDTH):
            colored_cell = color_block(matrix[row][col])
            line += colored_cell
        print(line)

def random_strat() -> Strategy:
    return STRATEGIES[randint(0, len(STRATEGIES)-1)]

def set_neighbors(m: list[list[Cell]]):
    for row in range(HEIGHT):
        for col in range(WIDTH):
            cell = m[row][col]
            cell.south = m[(row + 1) % HEIGHT][col]
            cell.north = m[(row - 1) % HEIGHT][col]
            cell.east = m[row][(col + 1) % WIDTH]
            cell.west = m[row][(col - 1) % WIDTH]

def determine_outcome(s1: Strategy, s2: Strategy, history: list[tuple[bool,bool]]) -> tuple[bool, bool]:
    if len(history) == 0:
        return (s1.initial, s2.initial)
    player_cooperated, opponent_cooperated = history[-1]
    player_c = s1.c_response if opponent_cooperated else s1.d_response
    opponent_c = s2.c_response if player_cooperated else s2.d_response
    return (player_c, opponent_c)

# pre-compute the outcomes as per page 175 in the book:
#all_possible_strat_cells = [Cell(s) for s in STRATEGIES]
score_matrix = [[0 for _ in range(len(STRATEGIES))] for _ in range(len(STRATEGIES))]
for i, player_strat in enumerate(STRATEGIES):
    for j, opponent_strat in enumerate(STRATEGIES):
        history = []
        for round in range(200):
            outcome = determine_outcome(player_strat, opponent_strat, history)
            history.append(outcome)
            score_matrix[i][j] += REWARDS[outcome][0]

matrix = [[Cell(random_strat()) for col in range(WIDTH)] for row in range(HEIGHT)]
generation = 0
# populate the neighbors only after all cells are initalized
# (otherwise we will reference objects which don't exist yet)
set_neighbors(matrix)

for x in range(10):
    # main simulation loop
    for row in range(HEIGHT):
        for cell in matrix[row]:
            #looking up in a dict is faster than calling index: (because index() performs a linear search)
            strat_index = STRATEGY_INDEX[cell.strategy]
            south_strat_index = STRATEGY_INDEX[cell.south.strategy]
            east_strat_index = STRATEGY_INDEX[cell.east.strategy]

            cell.score += score_matrix[strat_index][south_strat_index]
            cell.score += score_matrix[strat_index][east_strat_index]
            cell.south.score += score_matrix[south_strat_index][strat_index]
            cell.east.score += score_matrix[east_strat_index][strat_index]

    print_graphic(matrix)
    generation += 1  # noqa: SIM113
    print(generation)

    new_strategies = [[determine_new_strategy(cell) for cell in row] for row in matrix]
    for row in range(HEIGHT):
        for col in range(WIDTH):
            cell = matrix[row][col]
            cell.strategy = new_strategies[row][col]
            cell.score = 0
