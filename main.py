from logic.clock import Clock
from logic.event_manager import EventManager
from logic.game_controller import GameController
from logic.ai_orchestrator import AIOrchestrator
from ui.game import Game

from dotenv import dotenv_values
from groq import AsyncGroq

# Initialize dimensions of Pygame
width = 1280
height = 720
dimensions = [width, height]
fps = 60

# Initialize AI orchestrator and obtain .ENV variables
config = dotenv_values(".env")
api_key = config.get("GROQ_API_KEY")
model = config.get("GROQ_MODEL")

# Without the key or the model the game still starts: manual maps and JSON files with a
# convoy work, and AIOrchestrator reports the missing configuration when Groq is needed.
if api_key and model:
    client = AsyncGroq(api_key=api_key)
else:
    client = None
    print("GROQ_API_KEY or GROQ_MODEL in .env file are missing: Groq features are disabled.")

ai_orchestrator = AIOrchestrator(client, model)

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
