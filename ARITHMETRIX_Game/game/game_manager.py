
import asyncio
import math
import random
import sys
from collections import deque
import pygame

from settings import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    WINDOW_TITLE,
    PLAYER_GENDER,
    PLAYER_MAX_HP,
    MONSTER_MAX_HP,
    QUESTION_TIME,
    COLORS,
)
from .asset_loader import AssetLoader
from .entities import SpriteLibrary, Player, Monster
from .questions import QuestionFactory
from .ai_client import AIQuestionClient, get_or_create_player_id
from .question_history import QuestionHistory
from .systems import TimerManager, ScoreManager, SaveManager, BattleSystem
from .ui import UIAssets, draw_outlined_text, draw_image_button, draw_choice_badge


class FloatingText:
    def __init__(self, text, x, y, color):
        self.text = text
        self.x = float(x)
        self.y = float(y)
        self.color = color
        self.life = 0.9
        self.max_life = 0.9

    def update(self, dt):
        self.y -= 48 * dt
        self.life = max(0.0, self.life - dt)

    def draw(self, surface, font):
        if self.life <= 0:
            return
        alpha = int(255 * (self.life / self.max_life))
        text = font.render(self.text, True, self.color)
        text.set_alpha(alpha)
        outline = font.render(self.text, True, (35, 20, 30))
        outline.set_alpha(alpha)
        rect = text.get_rect(center=(int(self.x), int(self.y)))
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2)]:
            surface.blit(outline, rect.move(dx, dy))
        surface.blit(text, rect)


class GameManager:
    """Owns the application flow and coordinates all game systems."""

    def __init__(self):
        # Initialize only the modules this game actually uses. Avoid opening
        # the browser audio device because ARITHMETRIX currently has no audio.
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_caption(WINDOW_TITLE)

        # The browser canvas uses the full viewport. The game itself is drawn
        # to a stable 1280x720 virtual surface, then composed proportionally
        # over a full-screen forest background. Desktop remains 1280x720.
        self.display_size = self._get_display_size()
        self.display_screen = pygame.display.set_mode(self.display_size)
        self.screen = pygame.Surface(
            (SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA
        )
        self.view_scale = 1.0
        self.view_offset = (0, 0)
        self._viewport_check_frames = 0
        self._update_view_transform()
        self.clock = pygame.time.Clock()
        self.running = True

        self.ui = UIAssets()
        self.sprite_library = SpriteLibrary(PLAYER_GENDER)
        self.timer = TimerManager(QUESTION_TIME)
        self.score = ScoreManager()
        self.save_manager = SaveManager()
        self.battle_system = BattleSystem()
        self.ai_client = AIQuestionClient()
        self.ai_session_id = get_or_create_player_id()
        self.question_history = QuestionHistory(player_id=self.ai_session_id)
        self.ai_queue = deque(maxlen=2)
        self.ai_prefetch_task = None
        self.initial_ai_wait = 0.0
        self.initial_ai_wait_limit = 12.0
        self.ai_status = "LOCAL QUESTIONS" if not self.ai_client.enabled else "AI CONNECTING"

        self.state = "MENU"
        self.difficulty = "Easy"
        self.player = None
        self.monster = None
        self.question_data = None
        self.question_count = 0

        self.feedback = None
        self.feedback_timer = 0.0
        self.selected_index = None
        self.correct_index = None
        self.floating_text = None
        self.result = None
        self.high_score = self.save_manager.high_score

        self.font_cache = {}
        self.scale_cache = {}
        self.mouse_pos = (0, 0)

        self.menu_start_rect = pygame.Rect(460, 420, 360, 142)
        self.menu_exit_rect = pygame.Rect(520, 575, 240, 95)

        # Difficulty buttons align in one row with consistent breathing room.
        self.difficulty_rects = [
            pygame.Rect(245, 345, 210, 83),
            pygame.Rect(535, 345, 210, 83),
            pygame.Rect(825, 345, 210, 83),
        ]
        self.difficulty_back_rect = pygame.Rect(520, 585, 240, 95)

        # Four evenly sized answer buttons with room for a letter marker and
        # a clearly centered answer value.
        self.answer_rects = [
            pygame.Rect(320, 480, 215, 85),
            pygame.Rect(745, 480, 215, 85),
            pygame.Rect(320, 570, 215, 85),
            pygame.Rect(745, 570, 215, 85),
        ]

        self.result_rects = [
            pygame.Rect(105, 585, 260, 103),
            pygame.Rect(510, 585, 260, 103),
            pygame.Rect(915, 585, 260, 103),
        ]

    @staticmethod
    def _get_display_size():
        """Return browser viewport dimensions, or the normal desktop size."""
        if sys.platform == "emscripten":
            try:
                import platform as web_platform
                width = int(web_platform.window.innerWidth)
                height = int(web_platform.window.innerHeight)
                return max(320, width), max(240, height)
            except Exception:
                pass
        return SCREEN_WIDTH, SCREEN_HEIGHT

    def _update_view_transform(self):
        """Fit the 16:9 game composition proportionally inside the viewport."""
        display_width, display_height = self.display_screen.get_size()
        self.view_scale = min(
            display_width / SCREEN_WIDTH,
            display_height / SCREEN_HEIGHT,
        )
        content_width = int(SCREEN_WIDTH * self.view_scale)
        content_height = int(SCREEN_HEIGHT * self.view_scale)
        self.view_offset = (
            (display_width - content_width) // 2,
            (display_height - content_height) // 2,
        )
        return content_width, content_height

    def _refresh_browser_viewport(self):
        """Recreate the display if the browser viewport changes size."""
        if sys.platform != "emscripten":
            return
        self._viewport_check_frames += 1
        if self._viewport_check_frames < 30:
            return
        self._viewport_check_frames = 0
        new_size = self._get_display_size()
        if new_size != self.display_screen.get_size():
            self.display_screen = pygame.display.set_mode(new_size)
            self._update_view_transform()

    def _to_game_position(self, position):
        """Convert browser/display mouse coordinates to 1280x720 game space."""
        offset_x, offset_y = self.view_offset
        scale = max(self.view_scale, 0.0001)
        return (
            int((position[0] - offset_x) / scale),
            int((position[1] - offset_y) / scale),
        )

    def font(self, size):
        if size not in self.font_cache:
            self.font_cache[size] = pygame.font.SysFont("consolas", size, bold=True)
        return self.font_cache[size]

    def scaled(self, image, size):
        key = (id(image), int(size[0]), int(size[1]))
        if key not in self.scale_cache:
            self.scale_cache[key] = pygame.transform.scale(
                image, (max(1, int(size[0])), max(1, int(size[1])))
            )
        return self.scale_cache[key]

    def draw_text(self, text, size, color, center, outline=(35, 24, 35), thickness=2):
        draw_outlined_text(
            self.screen,
            text,
            self.font(size),
            color,
            center,
            outline=outline,
            thickness=thickness,
        )

    def draw_wrapped_text(
        self, text, size, color, center, max_width,
        outline=(35, 24, 35), thickness=2, line_spacing=3,
    ):
        """Draw centered text that wraps before it can spill outside a UI panel."""
        font = self.font(size)
        words = str(text).split()
        if not words:
            return

        lines = []
        current = words[0]
        for word in words[1:]:
            candidate = f"{current} {word}"
            if font.size(candidate)[0] <= max_width:
                current = candidate
            else:
                lines.append(current)
                current = word
        lines.append(current)

        line_height = font.get_linesize() + line_spacing
        first_y = center[1] - ((len(lines) - 1) * line_height) // 2
        for index, line in enumerate(lines):
            self.draw_text(
                line, size, color,
                (center[0], first_y + index * line_height),
                outline=outline, thickness=thickness,
            )

    def draw_background(self, darkness=0):
        """Draw a true edge-to-edge background on the browser display surface.

        The UI and characters remain on the 1280x720 virtual surface, while
        the forest image covers the entire viewport. This removes the central
        canvas frame, blurred side gutters, and gray page margins.
        """
        display_width, display_height = self.display_screen.get_size()
        source_width, source_height = self.ui.background.get_size()
        cover_scale = max(
            display_width / source_width,
            display_height / source_height,
        )
        background_size = (
            max(1, int(source_width * cover_scale)),
            max(1, int(source_height * cover_scale)),
        )
        background = pygame.transform.smoothscale(
            self.ui.background, background_size
        )
        background_x = (display_width - background_size[0]) // 2
        background_y = (display_height - background_size[1]) // 2

        self.display_screen.fill(COLORS["deep_forest"])
        self.display_screen.blit(background, (background_x, background_y))

        if darkness > 0:
            overlay = pygame.Surface(
                (display_width, display_height), pygame.SRCALPHA
            )
            overlay.fill((8, 22, 24, int(darkness)))
            self.display_screen.blit(overlay, (0, 0))

    def start_game(self, difficulty):
        if self.ai_prefetch_task and not self.ai_prefetch_task.done():
            self.ai_prefetch_task.cancel()
        self.ai_prefetch_task = None
        self.ai_queue.clear()
        # Reload this player's saved history so new games also avoid old questions.
        self.question_history = QuestionHistory(player_id=self.ai_session_id)

        self.difficulty = difficulty
        self.player = Player(self.sprite_library.player_animations)
        self.monster = Monster(self.sprite_library.monster_animations)
        self.score.reset()
        self.question_count = 0
        self.feedback = None
        self.feedback_timer = 0.0
        self.selected_index = None
        self.correct_index = None
        self.floating_text = None
        self.result = None
        self.question_data = None
        self.initial_ai_wait = 0.0
        self.state = "BATTLE"

        if self.ai_client.enabled:
            # Give the local AI model time to cold-start so the first visible question
            # can also be AI-generated. If it is slow/offline, use local fallback.
            self.ai_status = "AI GENERATING"
            self.timer.stop()
            self._schedule_ai_prefetch()
        else:
            self.ai_status = "LOCAL QUESTIONS"
            self.next_question()

    def _activate_question(self, candidate):
        self.question_data = candidate
        self.question_history.remember(self.question_data)
        self.question_count += 1
        self.selected_index = None
        self.correct_index = self.question_data.options.index(
            self.question_data.answer
        )
        self.feedback = None
        self.feedback_timer = 0.0
        self.timer.start(QUESTION_TIME)
        self._schedule_ai_prefetch()

    def _create_offline_question(self):
        for _ in range(40):
            candidate = QuestionFactory.create_question(self.difficulty)
            if not self.question_history.has_seen(candidate):
                return candidate
        return QuestionFactory.create_question(self.difficulty)

    def next_question(self):
        # Prefer a validated AI question already prefetched in the background.
        candidate = None
        while self.ai_queue:
            possible = self.ai_queue.popleft()
            if not self.question_history.has_seen(possible):
                candidate = possible
                break

        # Offline fallback keeps the game playable if AI is unavailable or slow.
        if candidate is None:
            candidate = self._create_offline_question()
            if self.ai_client.enabled:
                if self.ai_prefetch_task and not self.ai_prefetch_task.done():
                    self.ai_status = "AI GENERATING"
                else:
                    self.ai_status = "OFFLINE FALLBACK"
            else:
                self.ai_status = "LOCAL QUESTIONS"

        self._activate_question(candidate)

    def _schedule_ai_prefetch(self):
        if not self.ai_client.enabled or self.state != "BATTLE":
            return
        if self.ai_prefetch_task and not self.ai_prefetch_task.done():
            return
        if len(self.ai_queue) >= 1:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        self.ai_prefetch_task = loop.create_task(self._prefetch_ai_question())

    async def _prefetch_ai_question(self):
        current_task = asyncio.current_task()
        category = random.choice(["arithmetic", "fraction", "geometry"])
        try:
            self.ai_status = "AI GENERATING"
            question = await self.ai_client.generate_question(
                difficulty=self.difficulty,
                category=category,
                session_id=self.ai_session_id,
                recent_fingerprints=self.question_history.recent(),
                recent_prompts=self.question_history.recent_prompts(),
            )
            if question and not self.question_history.has_seen(question):
                self.ai_queue.append(question)
                self.ai_status = "AI READY"
        except asyncio.CancelledError:
            raise
        except Exception:
            # Keep the game responsive and use the built-in Python generator.
            self.ai_status = "OFFLINE FALLBACK"
        finally:
            if self.ai_prefetch_task is current_task:
                self.ai_prefetch_task = None

    def handle_answer(self, index):
        if self.state != "BATTLE" or self.question_data is None or self.feedback is not None:
            return
        if index < 0 or index >= len(self.question_data.options):
            return

        chosen = self.question_data.options[index]
        is_correct = chosen == self.question_data.answer
        self.selected_index = index
        self.correct_index = self.question_data.options.index(
            self.question_data.answer
        )
        self.timer.stop()

        if is_correct:
            self.score.add_correct_answer()
            self.feedback, damage = self.battle_system.resolve_answer(
                self.player, self.monster, True
            )
            self.floating_text = FloatingText(
                f"-{damage}", 1080, 300, (255, 104, 73)
            )
        else:
            self.feedback, damage = self.battle_system.resolve_answer(
                self.player, self.monster, False
            )
            self.floating_text = FloatingText(
                f"-{damage}", 190, 285, (255, 104, 73)
            )

        self.feedback_timer = 1.05

    def handle_timeout(self):
        if self.state != "BATTLE" or self.question_data is None or self.feedback is not None:
            return
        self.timer.stop()
        self.feedback = "timeout"
        self.correct_index = self.question_data.options.index(
            self.question_data.answer
        )
        damage = self.battle_system.resolve_timeout(self.player, self.monster)
        self.floating_text = FloatingText(
            f"-{damage}", 190, 285, (255, 104, 73)
        )
        self.feedback_timer = 1.15

    def finish_game(self):
        self.timer.stop()
        if self.ai_prefetch_task and not self.ai_prefetch_task.done():
            self.ai_prefetch_task.cancel()
        self.ai_queue.clear()
        self.result = "VICTORY" if self.monster and not self.monster.alive else "GAME_OVER"
        self.high_score = self.save_manager.save_high_score(self.score.score)
        self.state = "RESULT"

    def update(self, dt):
        if self.state == "BATTLE":
            self.player.update(dt)
            self.monster.update(dt)

            if self.question_data is None:
                self.initial_ai_wait += dt
                if self.ai_queue:
                    candidate = self.ai_queue.popleft()
                    if self.question_history.has_seen(candidate):
                        candidate = None
                    if candidate is not None:
                        self.ai_status = "AI READY"
                        self._activate_question(candidate)
                elif self.ai_prefetch_task is None or self.initial_ai_wait >= self.initial_ai_wait_limit:
                    self.ai_status = "OFFLINE FALLBACK" if self.ai_client.enabled else "LOCAL QUESTIONS"
                    self._activate_question(self._create_offline_question())

                if self.floating_text:
                    self.floating_text.update(dt)
                    if self.floating_text.life <= 0:
                        self.floating_text = None
                return

            if self.feedback is None:
                self.timer.update(dt)
                if self.timer.expired:
                    self.handle_timeout()
            else:
                self.feedback_timer -= dt
                if self.feedback_timer <= 0:
                    if not self.player.alive or not self.monster.alive:
                        self.finish_game()
                    else:
                        self.next_question()

            if self.floating_text:
                self.floating_text.update(dt)
                if self.floating_text.life <= 0:
                    self.floating_text = None

    def handle_click(self, position):
        if self.state == "MENU":
            if self.menu_start_rect.collidepoint(position):
                self.state = "DIFFICULTY"
            elif self.menu_exit_rect.collidepoint(position):
                self.running = False

        elif self.state == "DIFFICULTY":
            for index, rect in enumerate(self.difficulty_rects):
                if rect.collidepoint(position):
                    self.start_game(["Easy", "Medium", "Hard"][index])
                    return
            if self.difficulty_back_rect.collidepoint(position):
                self.state = "MENU"

        elif self.state == "BATTLE":
            for index, rect in enumerate(self.answer_rects):
                if rect.collidepoint(position):
                    self.handle_answer(index)
                    return

        elif self.state == "RESULT":
            if self.result_rects[0].collidepoint(position):
                self.start_game(self.difficulty)
            elif self.result_rects[1].collidepoint(position):
                self.state = "MENU"
            elif self.result_rects[2].collidepoint(position):
                self.running = False

    def handle_events(self):
        self.mouse_pos = self._to_game_position(pygame.mouse.get_pos())
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                self.handle_click(self._to_game_position(event.pos))

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state in ("DIFFICULTY", "BATTLE", "RESULT"):
                        self.state = "MENU"
                        self.feedback = None
                        self.timer.stop()

                elif self.state == "DIFFICULTY":
                    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                        index = event.key - pygame.K_1
                        self.start_game(["Easy", "Medium", "Hard"][index])

                elif self.state == "BATTLE":
                    if event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                        self.handle_answer(event.key - pygame.K_1)
                    elif event.key in (pygame.K_a, pygame.K_b, pygame.K_c, pygame.K_d):
                        letter_keys = (pygame.K_a, pygame.K_b, pygame.K_c, pygame.K_d)
                        self.handle_answer(letter_keys.index(event.key))

    def draw_menu(self):
        self.draw_background(75)
        logo_rect = pygame.Rect(285, 65, 710, 252)
        self.screen.blit(self.scaled(self.ui.logo, logo_rect.size), logo_rect)

        self.draw_text(
            "MATH QUESTION  •  TURN-BASED MONSTER BATTLE",
            20,
            COLORS["cream"],
            (640, 355),
            thickness=2,
        )
        self.draw_text(
            f"QUESTION MODE: {self.ai_status}",
            14,
            COLORS["gold"] if self.ai_client.enabled else COLORS["sage"],
            (640, 365),
            thickness=1,
        )

        draw_image_button(
            self.screen, self.ui.button_start,
            self.menu_start_rect, self.mouse_pos
        )
        draw_image_button(
            self.screen, self.ui.button_exit,
            self.menu_exit_rect, self.mouse_pos
        )

        self.draw_text(
            f"HIGH SCORE  {self.high_score}",
            18,
            COLORS["gold"],
            (640, 690),
            thickness=1,
        )

    def draw_difficulty(self):
        self.draw_background(95)

        # The panel is slightly taller to create clean spacing below its gem.
        panel_rect = pygame.Rect(180, 150, 920, 360)
        self.screen.blit(
            self.scaled(self.ui.question_panel, panel_rect.size),
            panel_rect,
        )

        self.draw_text(
            "SELECT DIFFICULTY",
            34,
            COLORS["deep_forest"],
            (640, 278),
            outline=COLORS["gold"],
            thickness=2,
        )
        self.draw_text(
            "Choose how challenging your math battle will be",
            16,
            COLORS["deep_forest"],
            (640, 322),
            outline=COLORS["cream"],
            thickness=1,
        )

        labels = [
            ("EASY", "Basic calculations"),
            ("MEDIUM", "More complex operations"),
            ("HARD", "Higher-level challenges"),
        ]
        for index, rect in enumerate(self.difficulty_rects):
            hovered = rect.collidepoint(self.mouse_pos)
            image = self.ui.answer_hover if hovered else self.ui.answer_normal
            self.screen.blit(self.scaled(image, rect.size), rect)

            label_color = COLORS["midnight"] if hovered else COLORS["cream"]
            label_outline = COLORS["cream"] if hovered else COLORS["deep_forest"]
            self.draw_text(
                labels[index][0],
                25,
                label_color,
                (rect.centerx, rect.centery + 2),
                outline=label_outline,
                thickness=2,
            )
            self.draw_text(
                labels[index][1],
                16,
                COLORS["deep_forest"],
                (rect.centerx, 445),
                outline=COLORS["cream"],
                thickness=1,
            )

        draw_image_button(
            self.screen,
            self.ui.button_main_menu,
            self.difficulty_back_rect,
            self.mouse_pos,
        )

    def draw_hp_bar(self, frame, fill, rect, hp, max_hp):
        """Draw a compact HP bar with a correctly clipped fill and readable value."""
        self.screen.blit(self.scaled(frame, rect.size), rect)

        ratio = 0 if max_hp <= 0 else max(0.0, min(1.0, hp / max_hp))
        bar_x = rect.x + int(rect.w * 0.275)
        bar_y = rect.y + int(rect.h * 0.43)
        bar_w = int(rect.w * 0.65)
        bar_h = max(9, int(rect.h * 0.30))
        fill_w = int(bar_w * ratio)

        if fill_w > 0:
            fill_rect = pygame.Rect(bar_x, bar_y, fill_w, bar_h)
            self.screen.blit(self.scaled(fill, fill_rect.size), fill_rect)

        self.draw_text(
            f"{hp}/{max_hp}",
            17,
            COLORS["white"],
            (rect.right - 57, rect.centery + 1),
            thickness=2,
        )

    def draw_top_panels(self):
        """Align all four HUD elements along one clean visual centerline."""
        player_rect = pygame.Rect(20, 28, 405, 56)
        monster_rect = pygame.Rect(855, 28, 405, 56)

        self.draw_hp_bar(
            self.ui.hp_player_frame,
            self.ui.hp_player_fill,
            player_rect,
            self.player.hp,
            self.player.max_hp,
        )
        self.draw_hp_bar(
            self.ui.hp_monster_frame,
            self.ui.hp_monster_fill,
            monster_rect,
            self.monster.hp,
            self.monster.max_hp,
        )

        timer_rect = pygame.Rect(468, 8, 160, 98)
        score_rect = pygame.Rect(652, 8, 160, 98)
        self.screen.blit(self.scaled(self.ui.timer_panel, timer_rect.size), timer_rect)
        self.screen.blit(self.scaled(self.ui.score_panel, score_rect.size), score_rect)

        seconds = max(0, math.ceil(self.timer.remaining_time))
        self.draw_text(
            f"{seconds:02d}",
            30,
            COLORS["midnight"],
            (timer_rect.centerx + 13, timer_rect.y + 72),
            thickness=1,
        )
        score_text = str(self.score.score)
        score_size = 30 if len(score_text) <= 3 else 26 if len(score_text) <= 5 else 22
        self.draw_text(
            score_text,
            score_size,
            COLORS["midnight"],
            (score_rect.centerx + 13, score_rect.y + 72),
            thickness=1,
        )

    def draw_time_up_badge(self):
        badge = pygame.Rect(465, 245, 350, 90)
        pygame.draw.rect(self.screen, (49, 31, 65), badge, border_radius=16)
        pygame.draw.rect(self.screen, COLORS["gold"], badge, 5, border_radius=16)
        pygame.draw.rect(
            self.screen,
            (22, 18, 34),
            badge.inflate(-12, -12),
            2,
            border_radius=11,
        )
        self.draw_text(
            "TIME'S UP!",
            34,
            COLORS["cream"],
            badge.center,
            outline=(25, 15, 35),
            thickness=3,
        )

    def draw_battle(self):
        self.draw_background(12)
        self.draw_top_panels()

        # The question panel sits below the fighters and uses the same visual
        # centerline as the answer grid.
        panel_rect = pygame.Rect(210, 345, 860, 317)
        self.screen.blit(
            self.scaled(self.ui.question_panel, panel_rect.size),
            panel_rect,
        )

        # Keep both fighters outside the question panel. Their scales are tuned
        # so the hero and rabbit have more balanced on-screen silhouettes.
        self.player.draw(self.screen, 120, 470)
        self.monster.draw(self.screen, 1160, 470)

        self.draw_text(
            "HERO",
            17,
            COLORS["cream"],
            (120, 208),
            outline=COLORS["deep_forest"],
            thickness=2,
        )
        self.draw_text(
            "FOREST RABBIT",
            17,
            COLORS["cream"],
            (1160, 208),
            outline=COLORS["deep_forest"],
            thickness=2,
        )

        if self.question_data is None:
            self.draw_text(
                "GENERATING YOUR FIRST QUESTION...",
                24,
                COLORS["midnight"],
                (640, 445),
                outline=COLORS["cream"],
                thickness=2,
            )
            self.draw_text(
                "PLEASE WAIT A MOMENT",
                15,
                COLORS["deep_forest"],
                (640, 495),
                outline=COLORS["cream"],
                thickness=1,
            )

        if self.question_data:
            source = str(self.question_data.source).upper()
            meta_color = COLORS["gold"] if source == "AI" else COLORS["cream"]
            meta_text = (
                f"{self.question_data.category}  •  "
                f"QUESTION {self.question_count:02d}  •  {source}"
            )
            meta_surface = self.font(14).render(meta_text, True, meta_color)
            meta_rect = meta_surface.get_rect(center=(640, 315))
            meta_pill = meta_rect.inflate(22, 10)
            pygame.draw.rect(
                self.screen,
                (24, 53, 50),
                meta_pill,
                border_radius=9,
            )
            pygame.draw.rect(
                self.screen,
                COLORS["gold"],
                meta_pill,
                width=2,
                border_radius=9,
            )
            self.screen.blit(meta_surface, meta_rect)

            prompt_length = len(self.question_data.prompt)
            prompt_size = 32 if prompt_length <= 28 else 29 if prompt_length <= 48 else 26
            self.draw_wrapped_text(
                self.question_data.prompt,
                prompt_size,
                COLORS["midnight"],
                (640, 440),
                720,
                outline=COLORS["cream"],
                thickness=1,
                line_spacing=4,
            )

            answer_letters = ("A", "B", "C", "D")
            for index, rect in enumerate(self.answer_rects):
                hovered = rect.collidepoint(self.mouse_pos) and self.feedback is None
                if self.feedback is not None and index == self.selected_index:
                    image = (
                        self.ui.answer_correct
                        if self.feedback == "correct"
                        else self.ui.answer_wrong
                    )
                    text_color = (
                        COLORS["midnight"]
                        if self.feedback == "correct"
                        else COLORS["cream"]
                    )
                elif self.feedback is not None and index == self.correct_index:
                    image = self.ui.answer_correct
                    text_color = COLORS["midnight"]
                elif hovered:
                    # Keep the normal teal fill on hover. A gold outline below
                    # communicates focus without resembling the green correct state.
                    image = self.ui.answer_normal
                    text_color = COLORS["cream"]
                else:
                    image = self.ui.answer_normal
                    text_color = COLORS["cream"]

                self.screen.blit(self.scaled(image, rect.size), rect)
                draw_choice_badge(
                    self.screen,
                    rect,
                    answer_letters[index],
                    self.font(16),
                )

                option = str(self.question_data.options[index])
                option_size = 27 if len(option) <= 5 else 24 if len(option) <= 10 else 21
                self.draw_wrapped_text(
                    option,
                    option_size,
                    text_color,
                    (rect.centerx + 17, rect.centery + 4),
                    rect.w - 72,
                    outline=(
                        COLORS["cream"]
                        if text_color == COLORS["midnight"]
                        else COLORS["deep_forest"]
                    ),
                    thickness=2,
                    line_spacing=1,
                )

                if hovered:
                    hover_rect = rect.inflate(8, 8)
                    pygame.draw.rect(
                        self.screen,
                        (255, 224, 145),
                        hover_rect,
                        width=3,
                        border_radius=13,
                    )

        if self.feedback == "correct":
            rect = pygame.Rect(480, 185, 320, 114)
            self.screen.blit(self.scaled(self.ui.feedback_correct, rect.size), rect)
        elif self.feedback == "wrong":
            rect = pygame.Rect(480, 185, 320, 114)
            self.screen.blit(self.scaled(self.ui.feedback_wrong, rect.size), rect)
        elif self.feedback == "timeout":
            self.draw_time_up_badge()

        if self.floating_text:
            self.floating_text.draw(self.screen, self.font(34))

    def draw_result(self):
        self.draw_background(145)
        panel = self.ui.panel_victory if self.result == "VICTORY" else self.ui.panel_game_over

        # Match the supplied result-panel artwork's natural aspect ratio.
        panel_rect = pygame.Rect(390, 30, 500, 477)
        self.screen.blit(self.scaled(panel, panel_rect.size), panel_rect)

        self.draw_text(
            f"SCORE  {self.score.score}",
            32,
            COLORS["midnight"],
            (640, 315),
            outline=COLORS["cream"],
            thickness=1,
        )
        pygame.draw.line(
            self.screen, COLORS["gold"], (555, 340), (725, 340), 2
        )
        self.draw_text(
            f"HIGH SCORE  {self.high_score}",
            25,
            COLORS["deep_forest"],
            (640, 365),
            outline=COLORS["cream"],
            thickness=1,
        )
        pygame.draw.line(
            self.screen, COLORS["gold"], (555, 390), (725, 390), 2
        )
        self.draw_text(
            f"DIFFICULTY  {self.difficulty.upper()}",
            20,
            COLORS["midnight"],
            (640, 415),
            outline=COLORS["cream"],
            thickness=1,
        )

        draw_image_button(
            self.screen, self.ui.button_play_again,
            self.result_rects[0], self.mouse_pos
        )
        draw_image_button(
            self.screen, self.ui.button_main_menu,
            self.result_rects[1], self.mouse_pos
        )
        draw_image_button(
            self.screen, self.ui.button_exit,
            self.result_rects[2], self.mouse_pos
        )

    def draw(self):
        # The virtual surface contains only game UI/characters. The full-screen
        # forest background is drawn directly to display_screen by each state.
        self.screen.fill((0, 0, 0, 0))

        if self.state == "MENU":
            self.draw_menu()
        elif self.state == "DIFFICULTY":
            self.draw_difficulty()
        elif self.state == "BATTLE":
            self.draw_battle()
        elif self.state == "RESULT":
            self.draw_result()

        content_width, content_height = self._update_view_transform()
        if self.screen.get_size() != (content_width, content_height):
            composed = pygame.transform.smoothscale(
                self.screen, (content_width, content_height)
            )
        else:
            composed = self.screen

        self.display_screen.blit(composed, self.view_offset)
        pygame.display.flip()

    async def run(self):
        while self.running:
            self._refresh_browser_viewport()
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.handle_events()
            self.update(dt)
            self.draw()

            # Required by Pygbag so the browser can process rendering and input.
            await asyncio.sleep(0)

        pygame.quit()
