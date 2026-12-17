import pygame
from .asset_loader import AssetLoader

class UIAssets:
    def __init__(self):
        self.background = AssetLoader.image("backgrounds/battle_background.png")
        self.logo = AssetLoader.image("ui/logo.png")
        self.question_panel = AssetLoader.image("ui/question_panel.png")

        self.answer_normal = AssetLoader.image("ui/answer_normal.png")
        self.answer_hover = AssetLoader.image("ui/answer_hover.png")
        self.answer_correct = AssetLoader.image("ui/answer_correct.png")
        self.answer_wrong = AssetLoader.image("ui/answer_wrong.png")

        self.hp_player_frame = AssetLoader.image("ui/hp_player_frame.png")
        self.hp_monster_frame = AssetLoader.image("ui/hp_monster_frame.png")
        self.hp_player_fill = AssetLoader.image("ui/hp_player_fill.png")
        self.hp_monster_fill = AssetLoader.image("ui/hp_monster_fill.png")

        self.timer_panel = AssetLoader.image("ui/timer_panel.png")
        self.score_panel = AssetLoader.image("ui/score_panel.png")

        self.button_start = AssetLoader.image("ui/button_start.png")
        self.button_play_again = AssetLoader.image("ui/button_play_again.png")
        self.button_main_menu = AssetLoader.image("ui/button_main_menu.png")
        self.button_exit = AssetLoader.image("ui/button_exit.png")

        self.panel_victory = AssetLoader.image("ui/panel_victory.png")
        self.panel_game_over = AssetLoader.image("ui/panel_game_over.png")

        self.feedback_correct = AssetLoader.image("ui/feedback_correct.png")
        self.feedback_wrong = AssetLoader.image("ui/feedback_wrong.png")

def draw_outlined_text(surface, text, font, color, center, outline=(35, 24, 35), thickness=2):
    main = font.render(str(text), True, color)
    x, y = center
    if thickness > 0:
        border = font.render(str(text), True, outline)
        for dx in range(-thickness, thickness + 1):
            for dy in range(-thickness, thickness + 1):
                if dx or dy:
                    surface.blit(border, border.get_rect(center=(x + dx, y + dy)))
    surface.blit(main, main.get_rect(center=(x, y)))

def draw_image_button(surface, image, rect, mouse_pos=None):
    scaled = pygame.transform.scale(image, rect.size)
    surface.blit(scaled, rect)
    if mouse_pos is not None and rect.collidepoint(mouse_pos):
        pygame.draw.rect(surface, (255, 230, 150), rect, 3, border_radius=10)

def draw_choice_badge(surface, rect, label, font):
    """Draw a compact A/B/C/D marker inside an answer button."""
    badge = pygame.Rect(rect.x + 20, rect.centery - 15, 30, 30)
    pygame.draw.rect(surface, (28, 55, 52), badge, border_radius=5)
    pygame.draw.rect(surface, (233, 191, 105), badge, 2, border_radius=5)
    draw_outlined_text(
        surface,
        label,
        font,
        (255, 244, 220),
        badge.center,
        outline=(20, 31, 34),
        thickness=1,
    )
