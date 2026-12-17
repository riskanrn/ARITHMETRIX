import asyncio
import textwrap
import traceback

import pygame


SCREEN_SIZE = (1280, 720)
GOLD = (233, 191, 105)
CREAM = (244, 235, 213)
SAGE = (167, 201, 165)
RED = (245, 120, 105)


def apply_web_fullscreen_canvas():
    """Make the actual Pygbag canvas occupy the complete browser viewport."""
    import sys

    if sys.platform != "emscripten":
        return

    try:
        import platform as web_platform

        document = web_platform.document
        window = web_platform.window

        # Remove page margins, flex centering, and any template max-width.
        html_style = document.documentElement.style
        html_style.margin = "0"
        html_style.padding = "0"
        html_style.width = "100%"
        html_style.height = "100%"
        html_style.overflow = "hidden"
        html_style.backgroundColor = "#203B3A"

        body_style = document.body.style
        body_style.margin = "0"
        body_style.padding = "0"
        body_style.width = "100vw"
        body_style.height = "100vh"
        body_style.overflow = "hidden"
        body_style.display = "block"
        body_style.background = "#203B3A"

        canvas = window.canvas
        canvas.style.position = "fixed"
        canvas.style.left = "0"
        canvas.style.top = "0"
        canvas.style.right = "0"
        canvas.style.bottom = "0"
        canvas.style.width = "100vw"
        canvas.style.height = "100vh"
        canvas.style.maxWidth = "none"
        canvas.style.maxHeight = "none"
        canvas.style.margin = "0"
        canvas.style.padding = "0"
        canvas.style.border = "0"
        canvas.style.display = "block"
        canvas.style.backgroundColor = "#203B3A"
        canvas.style.zIndex = "1"

        # Keep the browser from scrolling or showing a page-colored gutter.
        document.body.scroll = "no"
    except Exception as exc:
        print(
            f"[ARITHMETRIX FULLSCREEN] {type(exc).__name__}: {exc}",
            flush=True,
        )



async def draw_startup_error(stage, exc):
    """Show Python startup exceptions on the game canvas instead of a blank page."""
    pygame.display.init()
    pygame.font.init()
    screen = pygame.display.set_mode(SCREEN_SIZE)
    pygame.display.set_caption("ARITHMETRIX - Startup Diagnostic")
    title_font = pygame.font.SysFont("consolas", 30, bold=True)
    body_font = pygame.font.SysFont("consolas", 18)
    small_font = pygame.font.SysFont("consolas", 15)

    full_traceback = traceback.format_exc()
    print("\n[ARITHMETRIX STARTUP ERROR]", flush=True)
    print("Stage:", stage, flush=True)
    print(full_traceback, flush=True)

    lines = [
        f"STAGE: {stage}",
        f"ERROR: {type(exc).__name__}: {exc}",
        "",
        "Please send a screenshot of this screen.",
        "The full traceback is printed in the browser Console.",
        "",
    ]

    for raw_line in full_traceback.strip().splitlines()[-14:]:
        lines.extend(textwrap.wrap(raw_line, width=104) or [""])

    clock = pygame.time.Clock()
    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return

        screen.fill((35, 27, 39))
        pygame.draw.rect(screen, GOLD, (22, 22, 1236, 676), 3, border_radius=12)

        heading = title_font.render("ARITHMETRIX COULD NOT START", True, RED)
        screen.blit(heading, (52, 48))

        y = 112
        for line in lines:
            if y > 660:
                break
            if line.startswith("STAGE:"):
                color, font = GOLD, body_font
            elif line.startswith("ERROR:"):
                color, font = RED, body_font
            elif line.startswith("Please") or line.startswith("The full"):
                color, font = SAGE, small_font
            else:
                color, font = CREAM, small_font
            rendered = font.render(line[:125], True, color)
            screen.blit(rendered, (52, y))
            y += 25 if font is body_font else 21

        pygame.display.flip()
        clock.tick(30)
        await asyncio.sleep(0)


async def main():
    stage = "initializing pygame display"
    try:
        apply_web_fullscreen_canvas()
        pygame.display.init()
        pygame.font.init()

        stage = "importing game.game_manager"
        print("[ARITHMETRIX BOOT] importing game.game_manager", flush=True)
        from game.game_manager import GameManager
        print("[ARITHMETRIX BOOT] import completed", flush=True)

        stage = "creating GameManager (loading images and sprites)"
        print("[ARITHMETRIX BOOT] creating GameManager", flush=True)
        game = GameManager()
        print("[ARITHMETRIX BOOT] GameManager created", flush=True)

        stage = "entering the game loop"
        print("[ARITHMETRIX BOOT] entering game loop", flush=True)
        await game.run()

    except Exception as exc:
        await draw_startup_error(stage, exc)


if __name__ == "__main__":
    asyncio.run(main())
