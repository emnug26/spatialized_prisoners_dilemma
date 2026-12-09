#!/usr/bin/python3

import argparse
from collections import Counter, deque
from itertools import product
from random import Random
from typing import NamedTuple


class Strategy(NamedTuple):
    initial_1: bool
    initial_2: bool
    cc_response: bool
    cd_response: bool
    dc_response: bool
    dd_response: bool

    @staticmethod
    def random() -> 'Strategy':
        return Strategy(*(bool(rng.randint(0, 1)) for _ in range(6))) # unpack the bools in range into the default constructor

    def to_binary(self) -> str:
        return ''.join(str(int(value)) for value in self)

class Cell:
    score: int
    neighbors: list['Cell']
    strategy: Strategy
    def __init__(self):
        self.score = 0
        self.neighbors = []
        self.strategy = Strategy.random()

def color_string(s:str, strategy: Strategy) -> str:
    r, g, b = rgb_colors[strategy_indices[strategy]]
    # The following will return some SGRs (Select Grahpic Rendition):
    #    \033[ starts a control sequence
    #    '[' starts the sequence (it technically starts twice but '0m' just means reset to text mode)
    #    The data itself is a semicolon seperated value
    #    1st is the opcode - it means set the background color
    #    2nd is the mode - 2 means use 24-bit RGB truecolor
    #    and the rest are the RGB color intensities. (0-255)
    #    m signifies the end of the control sequence. (it is required)
    return f'\033[48;2;{r};{g};{b}m{s}\033[0m'

def determine_outcome(player: Strategy, opponent: Strategy, history: deque[tuple[bool,bool]]) -> tuple[bool, bool]:
    def get_response(cell, history):
        index = history[0] * 2 + history[1]
        return (
            cell.dd_response,
            cell.dc_response,
            cell.cd_response,
            cell.cc_response,
        )[index]

    if len(history) == 0:
        return (player.initial_1, opponent.initial_1)
    if len(history) == 1:
        return (player.initial_2, opponent.initial_2)

    player_history = (history[-2][0], history[-1][0])
    opponent_history = (history[-2][1], history[-1][1])
    player_c = get_response(player, opponent_history)
    opponent_c = get_response(opponent, player_history)

    return (player_c, opponent_c)


# use ArgumentParser instead sys.argv becauyse we all args to be optional
# named arguments avoids syntax error when provided an unexpected number of args.
parser = argparse.ArgumentParser()
parser.add_argument('--h', type=int, choices=[100,250,500,750], default=64)
parser.add_argument('--w', type=int, choices=[100,250,500,750], default=64)
parser.add_argument('--seed', type=int, default=None)
args = parser.parse_args()
width = args.w
height = args.h
rng_seed = args.seed if args.seed else Random().randint(1, 2**32 - 1)
rng = Random(rng_seed)


# hardcoded rgb values:
    # ensures optimally distinguishable colors.
    # avoids depedency on Glasbey (see color_palette.py)
rgb_colors = [
    (211, 34, 17), (13, 106, 255), (0, 138, 0), (242, 105, 255), (117, 0, 130), (168, 250, 0), (0, 190, 191), (255, 165, 65),
    (91, 59, 0), (0, 77, 84), (149, 126, 130), (168, 183, 249), (43, 0, 161), (150, 183, 118), (68, 6, 11), (157, 42, 255),
    (255, 128, 138), (202, 1, 141), (159, 116, 0), (12, 255, 183), (0, 43, 3), (94, 88, 130), (75, 129, 111), (255, 196, 225),
    (133, 66, 75), (48, 38, 60), (243, 237, 148), (107, 142, 177), (154, 245, 255), (2, 200, 11), (210, 179, 164), (54, 91, 35),
    (162, 127, 194), (255, 96, 6), (127, 0, 0), (208, 191, 0), (155, 69, 4), (168, 189, 196), (44, 31, 8), (96, 5, 248),
    (60, 188, 255), (147, 76, 148), (115, 94, 70), (201, 129, 90), (2, 107, 151), (0, 176, 121), (187, 93, 116), (188, 230, 199),
    (128, 136, 255), (131, 151, 0), (204, 0, 231), (203, 148, 180), (255, 70, 186), (131, 137, 95), (18, 39, 38), (0, 46, 83),
    (174, 0, 68), (115, 0, 68), (69, 0, 116), (64, 0, 56), (224, 221, 255), (253, 44, 103), (80, 59, 58), (223, 172, 253)
]
rewards = {
    (True, True): (3, 3),
    (True, False): (0, 5),
    (False, True): (5, 0),
    (False, False): (1, 1)
}
# for each product of lenght 6, create a new Strategy and unpack the tuple into it.
strategies = [Strategy(*s) for s in product([False, True], repeat=6)]

# pre-compute indices for faster search (list.index() is linear)
strategy_indices = {strategy: i for i, strategy in enumerate(strategies)}

# pre-compute strategy matchup outcomes as per page 175 in the book:
score_matrix = [[0 for _ in range(len(strategies))] for _ in range(len(strategies))]
for i, player_strat in enumerate(strategies):
    for j, opponent_strat_index in enumerate(strategies):
        history = deque(maxlen=2)
        for round in range(200):
            outcome = determine_outcome(player_strat, opponent_strat_index, history)
            history.append(outcome)
            score_matrix[i][j] += rewards[outcome][0]

matrix = [[Cell() for _ in range(width)] for _ in range(height)]
generation = 0

# populate the neighbors only after all cells are initalized
# (otherwise we will reference objects which don't exist yet)
for row in range(height):
    for col in range(width):
        cell = matrix[row][col]
        # order is necessary for the simulation loop - here we elect to use clockwise
        cell.neighbors.append(matrix[(row - 1) % height][col])
        cell.neighbors.append(matrix[(row - 1) % height][(col + 1) % width])
        cell.neighbors.append(matrix[row][(col + 1) % width])
        cell.neighbors.append(matrix[(row + 1) % height][(col + 1) % width])
        cell.neighbors.append(matrix[(row + 1) % height][col])
        cell.neighbors.append(matrix[(row + 1) % height][(col - 1) % width])
        cell.neighbors.append(matrix[row][(col - 1) % width])
        cell.neighbors.append(matrix[(row - 1) % height][(col - 1) % width])

ip = ''
while(ip != 'q'):
    # main simulation loop
    for i, row in enumerate(matrix):
        for j, cell in enumerate(row):
            strat_index = strategy_indices[cell.strategy]
            for o, opponent in enumerate (cell.neighbors[0:len(cell.neighbors) // 2]): # this trick works only for ordered neighbors

                match o:    # check all boundaries of the grid - if we come up against one, ignore and continue.
                    case 0 if j == width-1:
                        continue
                    case 1 if j == width-1 or i == height-1:
                        continue
                    case 2 if i == height-1:
                        continue
                    case 4 if j == 0 or i == height-1:
                        continue
                opponent_strat_index = strategy_indices[opponent.strategy]
                cell.score += score_matrix[strat_index][opponent_strat_index]
                opponent.score += score_matrix[opponent_strat_index][strat_index]

    for i, row in enumerate(matrix):
        for j, cell in enumerate(row):
            print(color_string('  ', cell.strategy), end='')
        print()
    generation += 1

    alive_strategies = [ cell.strategy for row in matrix for cell in row ]
    top5 = Counter(alive_strategies).most_common(5)
    top5_formatted = { color_string(key.to_binary(), key):value for key, value in top5}

    print(f'generation: {generation}   top5: {', '.join(top5_formatted)}    seed: {rng_seed}')

    new_strategies = [[]]
    for i, row in enumerate(matrix):
        new_strategies.append([])
        for j, cell in enumerate(row):
            best = [cell]
            for o, n in enumerate(cell.neighbors):
                match o:    # check all boundaries of the grid - if we come up against one, ignore and continue.
                    case 0 if j == width-1:
                        continue
                    case 1 if j == width-1 or i == height-1:
                        continue
                    case 2 if i == height-1:
                        continue
                    case 4 if j == 0 or i == height-1:
                        continue
                if n.score > best[0].score:
                    best = [n]
                elif n.score == best[0].score:
                    best.append(n)
            new_strategies[i].append( best[rng.randint(0, len(best)-1)].strategy)

    for row in range(height):
        for col in range(width):
            cell = matrix[row][col]
            cell.strategy = new_strategies[row][col]
            cell.score = 0
    ip = input()
