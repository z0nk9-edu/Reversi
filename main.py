import copy
import math
import random
import sys
import time
import pygame


# ==========================================
# 1. MODEL: Pure Game Logic
# ==========================================
class TicTacToe:
    def __init__(self):
        self.board = [[" " for _ in range(3)] for _ in range(3)]
        self.current_player = "X"

    def get_legal_moves(self) -> list[tuple[int, int]]:
        return [(r, c) for r in range(3) for c in range(3) if self.board[r][c] == " "]

    def make_move(self, row: int, col: int) -> None:
        if self.board[row][col] != " ":
            raise ValueError(f"Illegal move at ({row}, {col})")
        self.board[row][col] = self.current_player
        self.current_player = "O" if self.current_player == "X" else "X"

    def undo_move(self, row: int, col: int) -> None:

        self.board[row][col] = " "
        self.current_player = "O" if self.current_player == "X" else "X"

    def check_winner(self) -> str | None:
        lines = []
        # Rows and Columns
        for i in range(3):
            lines.append(self.board[i])
            lines.append([self.board[0][i], self.board[1][i], self.board[2][i]])
        # Diagonals
        lines.append([self.board[0][0], self.board[1][1], self.board[2][2]])
        lines.append([self.board[0][2], self.board[1][1], self.board[2][0]])

        for line in lines:
            if line[0] != " " and line[0] == line[1] == line[2]:
                return line[0]
        return None

    def is_terminal(self) -> bool:
        return self.check_winner() is not None or len(self.get_legal_moves()) == 0

    def evaluate(self, player: str) -> int:
        winner = self.check_winner()
        if winner is None:
            return 0
        return 100 if winner == player else -100


DIRECTIONS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]

# Positional weights: corners are great, squares next to corners are risky.
WEIGHTS = [
    [100, -20, 10, 5, 5, 10, -20, 100],
    [-20, -50, 2, 2, 2, 2, -50, -20],
    [10, 2, 1, 1, 1, 1, 2, 10],
    [5, 2, 1, 1, 1, 1, 2, 5],
    [5, 2, 1, 1, 1, 1, 2, 5],
    [10, 2, 1, 1, 1, 1, 2, 10],
    [-20, -50, 2, 2, 2, 2, -50, -20],
    [100, -20, 10, 5, 5, 10, -20, 100],
]


class Reversi:
    SIZE = 8

    def __init__(self):
        self.board = [[" " for _ in range(8)] for _ in range(8)]
        self.board[3][3] = self.board[4][4] = "W"
        self.board[3][4] = self.board[4][3] = "B"
        self.current_player = "W"
        # Stack of (row, col, flipped_cells, player_who_moved) for undo
        self.history = []

    @staticmethod
    def opponent(player):
        return "B" if player == "W" else "W"

    @staticmethod
    def _in_bounds(r, c):
        return 0 <= r < 8 and 0 <= c < 8

    def _get_flips_in_direction(self, cell, direction, player):
        r, c = cell
        dr, dc = direction
        opp = self.opponent(player)
        flips = []
        r, c = r + dr, c + dc
        while self._in_bounds(r, c) and self.board[r][c] == opp:
            flips.append((r, c))
            r, c = r + dr, c + dc
        if flips and self._in_bounds(r, c) and self.board[r][c] == player:
            return flips
        return []

    def _get_flips(self, cell, player):
        if self.board[cell[0]][cell[1]] != " ":
            return []
        flips = []
        for d in DIRECTIONS:
            flips.extend(self._get_flips_in_direction(cell, d, player))
        return flips

    def _is_legal(self, cell, player):
        if self.board[cell[0]][cell[1]] != " ":
            return False
        return any(self._get_flips_in_direction(cell, d, player) for d in DIRECTIONS)

    def get_legal_moves(self, player=None):
        player = player or self.current_player
        moves = [
            (r, c) for r in range(8) for c in range(8) if self._is_legal((r, c), player)
        ]
        # Best squares first: helps alpha-beta prune more
        moves.sort(key=lambda m: -WEIGHTS[m[0]][m[1]])
        return moves

    def _has_move(self, player):
        return any(self._is_legal((r, c), player) for r in range(8) for c in range(8))

    def make_move(self, row, col):
        player = self.current_player
        flips = self._get_flips((row, col), player)
        if not flips:
            raise ValueError(f"Illegal move at ({row}, {col})")
        self.board[row][col] = player
        for r, c in flips:
            self.board[r][c] = player
        self.history.append((row, col, flips, player))

        # Opponent moves next unless they must pass.
        opp = self.opponent(player)
        if self._has_move(opp) or not self._has_move(player):
            self.current_player = opp
        # else: opponent passes, same player moves again

    def undo_move(self, *_):
        row, col, flips, player = self.history.pop()
        self.board[row][col] = " "
        opp = self.opponent(player)
        for r, c in flips:
            self.board[r][c] = opp
        self.current_player = player

    def count(self):
        flat = [cell for row in self.board for cell in row]
        return {"W": flat.count("W"), "B": flat.count("B")}

    def is_terminal(self):
        return not self._has_move("W") and not self._has_move("B")

    def check_winner(self):
        counts = self.count()
        if counts["W"] > counts["B"]:
            return "W"
        if counts["B"] > counts["W"]:
            return "B"
        return None

    def evaluate(self, player):
        """Score the position from `player`'s point of view."""
        opp = self.opponent(player)
        my_moves = len(self.get_legal_moves(player))
        opp_moves = len(self.get_legal_moves(opp))
        counts = self.count()

        if my_moves == 0 and opp_moves == 0:  # game over
            diff = counts[player] - counts[opp]
            if diff > 0:
                return 10000 + diff
            if diff < 0:
                return -10000 + diff
            return 0

        positional = 0
        for r in range(8):
            for c in range(8):
                if self.board[r][c] == player:
                    positional += WEIGHTS[r][c]
                elif self.board[r][c] == opp:
                    positional -= WEIGHTS[r][c]
        mobility = 5 * (my_moves - opp_moves)
        return positional + mobility


# ==========================================
# 2. AGENTS: Polymorphic Bot Interface
# ==========================================
class RandomBot:
    def __init__(self, name: str = "RandomBot"):
        self.name = name
        self.nodes_visited = 1

    def choose_move(self, game):
        return random.choice(game.get_legal_moves())


class MinimaxBot:
    """Depth-limited minimax with alpha-beta pruning.

    Works with any game exposing get_legal_moves, make_move, undo_move,
    is_terminal, current_player and evaluate(player).
    """

    def __init__(self, name: str = "MinimaxBot", depth: int = 4):
        self.name = name
        self.depth = depth
        self.nodes_visited = 0

    def choose_move(self, game):
        self.nodes_visited = 0
        ai_mark = game.current_player
        best_score = -math.inf
        best_moves = []
        alpha, beta = -math.inf, math.inf

        for move in game.get_legal_moves():
            game.make_move(*move)
            score = self._minimax(game, self.depth - 1, alpha, beta, ai_mark)
            game.undo_move(*move)

            if score > best_score:
                best_score = score
                best_moves = [move]
            elif score == best_score:
                best_moves.append(move)
            alpha = max(alpha, best_score)

        # Break ties randomly so games aren't identical every time
        return random.choice(best_moves)

    def _minimax(self, game, depth, alpha, beta, ai_mark):
        self.nodes_visited += 1
        if depth <= 0 or game.is_terminal():
            return game.evaluate(ai_mark)

        # Turns don't strictly alternate in Reversi (passes), so ask the game.
        if game.current_player == ai_mark:
            best = -math.inf
            for move in game.get_legal_moves():
                game.make_move(*move)
                best = max(best, self._minimax(game, depth - 1, alpha, beta, ai_mark))
                game.undo_move(*move)
                alpha = max(alpha, best)
                if alpha >= beta:
                    break
            return best
        else:
            best = math.inf
            for move in game.get_legal_moves():
                game.make_move(*move)
                best = min(best, self._minimax(game, depth - 1, alpha, beta, ai_mark))
                game.undo_move(*move)
                beta = min(beta, best)
                if alpha >= beta:
                    break
            return best


# ==========================================
# 3. VIEW & CONTROLLER: Pygame GUI
# ==========================================
WIDTH, HEIGHT = 600, 600
CELL_SIZE = 75
BG_COLOR = (28, 170, 156)
LINE_COLOR = (23, 145, 135)
X_COLOR = (84, 84, 84)
O_COLOR = (242, 235, 211)

BLACK_DISC = (20, 20, 20)
WHITE_DISC = (245, 245, 245)
HINT_COLOR = (23, 120, 110)


class PygameReversi:
    def __init__(self, player_w=None, player_b=None):
        """
        Pass None for a Human player, or pass a Bot instance (RandomBot / MinimaxBot).
        Example 1 (Human vs AI): PygameReversi(player_w=None, player_b=MinimaxBot())
        Example 2 (Bot vs Bot):  PygameReversi(player_w=MinimaxBot(), player_b=RandomBot())
        """
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.game = Reversi()
        self.players = {"W": player_w, "B": player_b}
        self.last_status = "Press R to Reset"

    def draw_board(self):
        self.screen.fill(BG_COLOR)
        for i in range(1, 8):
            pygame.draw.line(
                self.screen, LINE_COLOR, (0, i * CELL_SIZE), (WIDTH, i * CELL_SIZE), 3
            )
            pygame.draw.line(
                self.screen, LINE_COLOR, (i * CELL_SIZE, 0), (i * CELL_SIZE, HEIGHT), 3
            )

        radius = CELL_SIZE // 2 - 6
        for r in range(8):
            for c in range(8):
                mark = self.game.board[r][c]
                center = (
                    c * CELL_SIZE + CELL_SIZE // 2,
                    r * CELL_SIZE + CELL_SIZE // 2,
                )
                if mark == "W":
                    pygame.draw.circle(self.screen, WHITE_DISC, center, radius)
                elif mark == "B":
                    pygame.draw.circle(self.screen, BLACK_DISC, center, radius)

        # Show legal moves when it's a human's turn
        if (
            self.players[self.game.current_player] is None
            and not self.game.is_terminal()
        ):
            for r, c in self.game.get_legal_moves():
                center = (
                    c * CELL_SIZE + CELL_SIZE // 2,
                    r * CELL_SIZE + CELL_SIZE // 2,
                )
                pygame.draw.circle(self.screen, HINT_COLOR, center, 8)

    def update_caption(self):
        counts = self.game.count()
        score = f"W {counts['W']} - B {counts['B']}"
        if self.game.is_terminal():
            winner = self.game.check_winner()
            result = f"Winner: {winner}!" if winner else "Draw!"
            pygame.display.set_caption(f"GAME OVER - {result} ({score}) | R to Restart")
        else:
            turn = self.game.current_player
            pygame.display.set_caption(f"{score} | {turn} to move | {self.last_status}")

    def run(self):
        while True:
            active_agent = self.players[self.game.current_player]

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    self.game = Reversi()
                    self.last_status = "Game Reset! Press R anytime."

                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and active_agent is None
                    and not self.game.is_terminal()
                ):
                    move = (event.pos[1] // CELL_SIZE, event.pos[0] // CELL_SIZE)
                    if move in self.game.get_legal_moves():
                        self.game.make_move(*move)

            active_agent = self.players[self.game.current_player]
            if active_agent is not None and not self.game.is_terminal():
                self.draw_board()
                self.update_caption()
                pygame.display.flip()
                pygame.time.wait(300)
                start_time = time.perf_counter()
                move = active_agent.choose_move(self.game)
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                self.game.make_move(*move)
                self.last_status = (
                    f"{active_agent.name}: {active_agent.nodes_visited} nodes "
                    f"in {elapsed_ms:.0f} ms"
                )

            self.update_caption()
            self.draw_board()
            pygame.display.flip()
            self.clock.tick(60)


class PygameTicTacToe:
    def __init__(self, player_x=None, player_o=None):
        """
        Pass None for a Human player, or pass a Bot instance (RandomBot / MinimaxBot).
        Example 1 (Human vs AI): PygameTicTacToe(player_x=None, player_o=MinimaxBot())
        Example 2 (Bot vs Bot):  PygameTicTacToe(player_x=MinimaxBot(), player_o=RandomBot())
        """
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.clock = pygame.time.Clock()
        self.game = TicTacToe()
        self.players = {"X": player_x, "O": player_o}
        self.last_status = "Your Turn (X) - Press R to Reset"

    def draw_board(self):
        self.screen.fill(BG_COLOR)
        # Grid lines
        for i in range(1, 3):
            pygame.draw.line(
                self.screen, LINE_COLOR, (0, i * CELL_SIZE), (WIDTH, i * CELL_SIZE), 10
            )
            pygame.draw.line(
                self.screen, LINE_COLOR, (i * CELL_SIZE, 0), (i * CELL_SIZE, HEIGHT), 10
            )

        # Draw X's and O's
        for r in range(3):
            for c in range(3):
                mark = self.game.board[r][c]
                center_x = c * CELL_SIZE + CELL_SIZE // 2
                center_y = r * CELL_SIZE + CELL_SIZE // 2

                if mark == "X":
                    offset = 55
                    pygame.draw.line(
                        self.screen,
                        X_COLOR,
                        (center_x - offset, center_y - offset),
                        (center_x + offset, center_y + offset),
                        15,
                    )
                    pygame.draw.line(
                        self.screen,
                        X_COLOR,
                        (center_x + offset, center_y - offset),
                        (center_x - offset, center_y + offset),
                        15,
                    )
                elif mark == "O":
                    pygame.draw.circle(
                        self.screen, O_COLOR, (center_x, center_y), 65, 12
                    )

    def run(self):
        while True:
            active_agent = self.players[self.game.current_player]

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                    self.game = TicTacToe()
                    self.last_status = "Game Reset! Press R anytime."

                if (
                    event.type == pygame.MOUSEBUTTONDOWN
                    and active_agent is None
                    and not self.game.is_terminal()
                ):
                    move = (event.pos[1] // CELL_SIZE, event.pos[0] // CELL_SIZE)
                    if move in self.game.get_legal_moves():
                        self.game.make_move(*move)

            if active_agent is not None and not self.game.is_terminal():
                self.draw_board()
                pygame.display.flip()
                start_time = time.perf_counter()
                move = active_agent.choose_move(self.game)
                elapsed_ms = (time.perf_counter() - start_time) * 1000
                self.game.make_move(*move)
                self.last_status = f"The AI visited {active_agent.nodes_visited} nodes in {elapsed_ms} ms"
                pygame.time.wait(500)

            # Update Window Caption
            if self.game.is_terminal():
                winner = self.game.check_winner()
                result = f"Winner: {winner}!" if winner else "Draw!"
                pygame.display.set_caption(f"GAME OVER - {result} | Press R to Restart")
            else:
                pygame.display.set_caption(self.last_status)

            self.draw_board()
            pygame.display.flip()
            self.clock.tick(60)


if __name__ == "__main__":
    # Mode A: Human (X) vs. Unbeatable AI (O)
    # app = PygameTicTacToe(player_o=None, player_x=MinimaxBot())

    # Reversi: Human (W) vs. Minimax AI (B)
    app = PygameReversi(player_w=None, player_b=MinimaxBot(depth=4))

    # Reversi: watch Minimax (W) vs. RandomBot (B)
    # app = PygameReversi(player_w=MinimaxBot(depth=4), player_b=RandomBot())

    app.run()
