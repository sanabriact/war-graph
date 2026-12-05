import pygame

# Class button for managing different buttons through the game.
class Button:
    # Id, name: string
    # rect: pygame.Rect()
    def __init__(self, id, name, rect):
        self.id = id
        self.name = name
        self.rect = pygame.Rect(rect)
        
    def wasClicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )