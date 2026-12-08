from logic.clock import Clock
from logic.event_manager import EventManager
from logic.game_controller import GameController
from logic.ai_orchestrator import AIOrchestrator
from ui.game import Game


# Initialize dimensions of Pygame
width = 1280
height = 720
dimensions = [width, height]
fps = 60

# AIOrchestrator loads Groq lazily, only after the user selects AI generation.
ai_orchestrator = AIOrchestrator(None, None)

# Initialize orchestrator
clock = Clock(0.1)
eventManager = EventManager()   # simulation events of the whole game
resourceManager = None
graph = None
towers = []
convoy = None
orchestrator = GameController(clock, eventManager, resourceManager, graph, towers, convoy, ai_orchestrator)

# Initialize game
game = Game(dimensions, fps, orchestrator)
game.run()
