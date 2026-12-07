import pygame

class RenderedText:
    def __init__(self, surface, scale):
        self._surface = surface
        self._size = round(surface.get_width() / scale), round(surface.get_height() / scale)

    def getSurface(self):
        return self._surface

    def getWidth(self):
        return self._size[0]

    def getRect(self, **anchor):
        rect = pygame.Rect((0, 0), self._size)
        for name, position in anchor.items():
            setattr(rect, name, position)
        return rect
