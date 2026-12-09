from ui.render.rendered_text import RenderedText
import pygame

class LayoutFont:
    # Font metrics are returned in design units, while glyphs are rasterized at display resolution.
    def __init__(self, size, scale):
        self._scale = scale
        self._font = pygame.font.Font(None, max(1, round(size * scale)))

    def size(self, text):
        width, height = self._font.size(text)
        return round(width / self._scale), round(height / self._scale)

    def getLineSize(self):
        return round(self._font.get_linesize() / self._scale)

    def render(self, text, antialias, color, background=None):
        surface = self._font.render(text, antialias, color, background)
        return RenderedText(surface, self._scale)
