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


DIRECTIONS = [(-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)]


class Reversi:

    def __init__(self):
        self.board = [[" " for _ in range(8)] for _ in range(8)]
        self.current_player = "W"
        self.moves = 0
        self.last_move = []

    def _in_bounds(self, cell):
        return 0 <= cell[0] <= 8 and 0 <= cell[1] <= 8

    def _get_flips_in_direction(self, cell, direction, player):
        flips = []
        current = tuple(a + b for a, b in zip(cell, direction))
        while self._in_bounds(current) and self.board[current[0]][current[1]] not in (
            " ",
            player,
        ):
            flips.append(current)
            current = tuple(a + b for a, b in zip(current, direction))
        return flips if self.board[current[0]][current[1]] == player else []

    def get_legal_moves(self):
        moves = []
        for i in range(8):
            for j in range(8):
                for dir in DIRECTIONS:
                    if (
                        len(
                            self._get_flips_in_direction(
                                (i, j), dir, self.current_player
                            )
                        )
                        != 0
                    ):
                        moves.append((i, j))


# ==========================================
# 2. AGENTS: Polymorphic Bot Interface
# ==========================================
class RandomBot:
    def __init__(self, name: str = "RandomBot"):
        self.name = name
        self.nodes_visited = 1

    def choose_move(self, game: TicTacToe) -> tuple[int, int]:
        return random.choice(game.get_legal_moves())


class MinimaxBot:
    def __init__(self, name: str = "MinimaxBot"):
        self.name = name
        self.nodes_visited = 0

    def choose_move(self, game: TicTacToe) -> tuple[int, int]:
        self.nodes_visited = 0
        ai_mark = game.current_player
        best_score = -math.inf
        best_move = None

        for move in game.get_legal_moves():
            game.make_move(*move)
            score = self._minimax(game, depth=1, is_maximizing=False, ai_mark=ai_mark)
            game.undo_move(*move)

            if score > best_score:
                best_score = score
                best_move = move

        return best_move

    def _minimax(
        self, game: TicTacToe, depth: int, is_maximizing: bool, ai_mark: str
    ) -> int:
        self.nodes_visited += 1
        winner = game.check_winner()

        if winner is not None:
            return 10 - depth if winner == ai_mark else (depth - 10)
        if len(game.get_legal_moves()) == 0:
            return 0
        if depth > 3:
            return game.heurstic()

        best_score = float("-inf") if is_maximizing else float("inf")
        for move in game.get_legal_moves():
            game.make_move(*move)
            score = self._minimax(game, depth + 1, not is_maximizing, ai_mark)
            game.undo_move(*move)
            if is_maximizing:
                best_score = max(best_score, score)
            else:
                best_score = min(best_score, score)
        return best_score


# ==========================================
# 3. VIEW & CONTROLLER: Pygame GUI
# ==========================================
WIDTH, HEIGHT = 600, 600
CELL_SIZE = 75
BG_COLOR = (28, 170, 156)
LINE_COLOR = (23, 145, 135)
X_COLOR = (84, 84, 84)
O_COLOR = (242, 235, 211)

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
        self.last_status = "Your Turn (W) - Press R to Reset"

    def draw_board(self):
        # Implementation for drawing the Reversi board goes here
        self.screen.fill(BG_COLOR)
        for i in range (1,8):
            pygame.draw.line(
                self.screen, LINE_COLOR, (0, i * CELL_SIZE), (WIDTH, i * CELL_SIZE), 10
            )
            pygame.draw.line(
                self.screen, LINE_COLOR, (i * CELL_SIZE, 0), (i * CELL_SIZE, HEIGHT), 10
            )

        for i in range (8):
            for j in range (8):
                mark = self.game.board[i][j]
                center_x = j * CELL_SIZE + CELL_SIZE // 2
                center_y = i * CELL_SIZE + CELL_SIZE // 2

                if mark == "W":
                    pygame.draw.circle(
                        self.screen, O_COLOR, (center_x, center_y), 65, 12
                    )
                elif mark == "B":
                    pygame.draw.circle(
                        self.screen, O_COLOR, (center_x, center_y), 65, 12
                    )
                    
    def run(self):
        # Implementation for running the Reversi game loop goes here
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
                
                if active_agent is not None and not self.game.is_terminal():
                    self.draw_board()
                    pygame.display.flip()
                    start_time = time.perf_counter()
                    move = active_agent.choose_move(self.game)
                    elapsed_ms = (time.perf_counter() - start_time) * 1000
                    self.game.make_move(*move)
                    self.last_status = f"The AI visited {active_agent.nodes_visited} nodes in {elapsed_ms} ms"
                    pygame.time.wait(500)
                
                if self.game.is_terminal():
                    winner = self.game.check_winner()
                    result = f"Winner: {winner}!" if winner else "Draw!"
                    pygame.display.set_caption(f"GAME OVER - {result} | Press R to Restart")
                else:
                    pygame.display.set_caption(self.last_status)
                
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

    # Mode B: Watch AI (X) vs. RandomBot (O)
    app = PygameReversi(player_w=MinimaxBot(), player_b=MinimaxBot())

    app.run()
