import curses
import sys
import os
import traceback

# Import from other units (assumed to exist in the same package)
try:
    from core_gameplay import Game, Direction
    from ui_system import render_hud, render_game_over
    from design_subagent import PALETTE, FONT_STYLE
except ImportError as e:
    print(f"Missing module dependency: {e}", file=sys.stderr)
    sys.exit(1)


def run(stdscr):
    """Main game loop using curses."""
    # Validate terminal size
    if curses.LINES < 20 or curses.COLS < 40:
        stdscr.addstr(0, 0, "Terminal too small (min 40x20). Please resize.")
        stdscr.refresh()
        stdscr.getch()
        return

    # Initialize colors
    curses.start_color()
    curses.use_default_colors()
    for idx, (r, g, b) in enumerate(PALETTE.values(), start=1):
        curses.init_color(idx, r, g, b)
    curses.init_pair(1, PALETTE["snake"], PALETTE["background"])
    curses.init_pair(2, PALETTE["food"], PALETTE["background"])
    curses.init_pair(3, PALETTE["text"], PALETTE["background"])
    curses.init_pair(4, PALETTE["game_over"], PALETTE["background"])

    # Hide cursor
    curses.curs_set(0)
    stdscr.nodelay(True)  # non-blocking input

    # Create game instance (grid size from terminal)
    game = Game(rows=curses.LINES - 5, cols=curses.COLS - 2)

    # Game loop
    while True:
        stdscr.erase()
        # Handle input
        key = stdscr.getch()
        if key == ord('q') or key == ord('Q'):
            break
        if key in (curses.KEY_UP, ord('w'), ord('W')):
            game.change_direction(Direction.UP)
        elif key in (curses.KEY_DOWN, ord('s'), ord('S')):
            game.change_direction(Direction.DOWN)
        elif key in (curses.KEY_LEFT, ord('a'), ord('A')):
            game.change_direction(Direction.LEFT)
        elif key in (curses.KEY_RIGHT, ord('d'), ord('D')):
            game.change_direction(Direction.RIGHT)

        # Update game state
        status = game.tick()

        # Render HUD
        render_hud(stdscr, game.score, game.high_score, FONT_STYLE)

        # Render board
        for row in range(game.rows):
            for col in range(game.cols):
                cell = game.board[row][col]
                if cell == 'S':
                    stdscr.addch(row + 2, col + 1, '#', curses.color_pair(1))
                elif cell == 'F':
                    stdscr.addch(row + 2, col + 1, '*', curses.color_pair(2))
                else:
                    stdscr.addch(row + 2, col + 1, ' ')

        # Check game over
        if status == "game_over":
            render_game_over(stdscr, game.score, game.high_score, FONT_STYLE)
            stdscr.refresh()
            stdscr.nodelay(False)
            stdscr.getch()
            break

        stdscr.refresh()
        curses.napms(100)  # 10 FPS


def main():
    """Entry point."""
    try:
        curses.wrapper(run)
    except KeyboardInterrupt:
        print("\nGame terminated by user.", file=sys.stderr)
        sys.exit(0)
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()