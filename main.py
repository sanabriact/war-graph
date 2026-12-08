from dotenv import dotenv_values
from groq import AsyncGroq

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

# The only place that creates the Groq client: AIOrchestrator receives it already built
config = dotenv_values(".env")
apiKey = config.get("GROQ_API_KEY")
model = config.get("GROQ_MODEL")

# Without the key or the model the game still starts: manual maps and JSON files work, and
# AIOrchestrator reports the missing configuration when AI generation is requested.
# A larger map takes longer to generate than the default wait of 60 s.
client = None
if apiKey and model:
    client = AsyncGroq(api_key=apiKey, timeout=120)
else:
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
