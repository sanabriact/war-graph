from math import ceil, floor
from ui.render.layout_font import LayoutFont
from ui.render.rendered_text import RenderedText

import pygame

class PixelTraductor:
    # Layout and hit testing use design units. Drawing targets the actual display pixels.
    def __init__(self, display, designSize):
        self._display = display
        self._designSize = tuple(designSize)
        self._windowSize = None
        self._scale = 1.0
        self._bounds = pygame.Rect((0, 0), designSize)
        self._clip = None
        self._bitmaps = {}
        self.resize()

    def resize(self):
        width, height = self._display.get_size()
        if (width, height) == self._windowSize or min(width, height) <= 0:
            return False
        self._windowSize = (width, height)
        self._scale = min(width / self._designSize[0], height / self._designSize[1])
        self._bounds.size = ceil(width / self._scale), ceil(height / self._scale)
        self._bitmaps.clear()
        self.setClip(None)
        return True

    def getRect(self):
        return self._bounds.copy()

    def toLayout(self, position):
        return floor(position[0] / self._scale), floor(position[1] / self._scale)

    def _point(self, position):
        return round(position[0] * self._scale), round(position[1] * self._scale)

    def _pixels(self, length):
        if length <= 0:
            return 0
        return max(1, round(length * self._scale))

    def _rectangle(self, rect):
        rect = pygame.Rect(rect)
        left, top = self._point(rect.topleft)
        right, bottom = self._point(rect.bottomright)
        return pygame.Rect(left, top, right - left, bottom - top)

    def getClip(self):
        return self._clip

    def setClip(self, rect):
        self._clip = rect
        if rect is not None:
            rect = self._rectangle(rect)
        self._display.set_clip(rect)

    def fill(self, color, rect=None):
        if rect is not None:
            rect = self._rectangle(rect)
        self._display.fill(color, rect)

    def rect(self, color, rect, width=0, border_radius=0):
        pygame.draw.rect(self._display, color, self._rectangle(rect),
                         self._pixels(width), border_radius=self._pixels(border_radius))

    def circle(self, color, center, radius, width=0):
        pygame.draw.circle(self._display, color, self._point(center), self._pixels(radius), self._pixels(width))

    def line(self, color, start, end, width=1):
        pygame.draw.line(self._display, color, self._point(start), self._point(end), self._pixels(width))

    def lines(self, color, closed, points, width):
        pygame.draw.lines(self._display, color, closed, self._points(points), self._pixels(width))

    def polygon(self, color, points):
        pygame.draw.polygon(self._display, color, self._points(points))

    # Every point of points converted to display pixels.
    def _points(self, points):
        pixelPoints = []
        for position in points:
            pixelPoints.append(self._point(position))
        return pixelPoints

    def blit(self, image, position, cache=False):
        if isinstance(position, pygame.Rect):
            position = position.topleft
        if isinstance(image, RenderedText):
            bitmap = image.getSurface()
        elif self._scale == 1:
            bitmap = image
        elif cache and image in self._bitmaps:
            bitmap = self._bitmaps[image]
        else:
            size = self._pixels(image.get_width()), self._pixels(image.get_height())
            bitmap = pygame.transform.scale(image, size)
            if cache:
                self._bitmaps[image] = bitmap
        self._display.blit(bitmap, self._point(position))

    def font(self, size):
        return LayoutFont(size, self._scale)
