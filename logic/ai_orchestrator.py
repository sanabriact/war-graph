from logic.persistence import Persistence

# Class that calls the GROQ API key and returns a valid JSON schema.
class AIOrchestrator:
    def __init__(self, client, model):
        self._client = client            # Groq client built by main.py, or None without GROQ_API_KEY/GROQ_MODEL
        self._model = model              # model name
        self._schemaPath = "data/scenario_schema.txt"
        self._schema = None              # text of the schema, read the first time it is needed
        self._response = None            # text of the last valid answer (scenario or convoy)
        self._errorMessage = ""          # why the last request failed, "" if it did not
        
    # Getters and setters
    def getClient(self):
        return self._client

    def setClient(self, client):
        self._client = client

    def getModel(self):
        return self._model

    def setModel(self, model):
        self._model = model

    def getSchemaPath(self):
        return self._schemaPath

    def setSchemaPath(self, schemaPath):
        self._schemaPath = schemaPath

    def getSchema(self):
        return self._schema

    def setSchema(self, schema):
        self._schema = schema

    def getResponse(self):
        return self._response

    def setResponse(self, response):
        self._response = response

    def getErrorMessage(self):
        return self._errorMessage

    def setErrorMessage(self, errorMessage):
        self._errorMessage = errorMessage

    # Principal flow
    async def generateScenario(self):
        self._response = None
        self._errorMessage = ""

        if not self.hasClient():
            return False

        # Prompt construction
        try:
            schema = self.loadSchema()
        except (OSError, UnicodeDecodeError):
            self._errorMessage = "No se pudo leer el esquema del escenario."
            return False

        prompt = self.buildPrompt(schema)

        # Model call. A map of this size is about 5000 tokens of JSON; the limit also counts the
        # reasoning tokens of models such as gpt-oss, so it leaves room for both
        try:
            timeout = getattr(self._client, "timeout", 120)
            self._response = await self.callModel(prompt, timeout=timeout, maxTokens=32000)
        except Exception:
            self._response = None
            self._errorMessage = "No se pudo generar el escenario con IA."
            return False

        # Schema verification
        return self.verifySchema(self._response)

    # Read the scenario JSON schema from schemaPath the first time and keep it
    def loadSchema(self):
        if self._schema is None:
            self._schema = Persistence.readFile(self._schemaPath)

        return self._schema

    # Build and return the user prompt sent to the model.
    # The map area is the one of the manual editor: about 238 x 168 m are visible at 4 px per metre,
    # so coordinates up to 230 x 160 m are drawn at the same scale and the effective ranges (at most
    # 50 m) look and play the same in both modes. The maze is large enough for the convoy to cross
    # several intersections, so the reactive navigation and Dijkstra have routes to choose from.
    def buildPrompt(self, schema):
        return (
            "Genera un escenario completo de WarGraph como un único objeto JSON.\n"
            "\n"
            "Usa exactamente el formato y restricciones de este esquema. Los valores descriptivos "
            "no son texto literal. Incluye todos los campos obligatorios, sin inventar otros.\n"
            "\n"
            "ESQUEMA:\n"
            + schema + "\n"
            "\n"
            "Genera exactamente un grafo MAZE y uno ELEVATED, con sus grupos de aristas. "
            "Usa tipos de vértice permitidos por el esquema.\n"
            "\n"
            "TAMAÑO DEL MAPA, EN METROS:\n"
            "- Todas las coordenadas de ambos grafos van entre 10 y 230 en x y entre 10 y 160 en y. "
            "Es el área del editor manual: no uses valores mayores.\n"
            "\n"
            "LABERINTO (MAZE):\n"
            "- Entre 25 y 40 vértices y entre 35 y 60 corredores, repartidos por toda el área, con al "
            "menos 20 metros entre dos vértices.\n"
            "- IN y OUT van en extremos opuestos del mapa, separados al menos 150 metros en línea recta. "
            "Pueden estar en lados o esquinas opuestas y en cualquier dirección: de izquierda a derecha, "
            "de derecha a izquierda, de arriba abajo o de una esquina a la contraria.\n"
            "- IN y OUT no se conectan directamente. El camino más corto de IN a OUT recorre al menos "
            "8 corredores. Debe haber al menos 3 rutas distintas entre IN y OUT que formen ciclos, y "
            "algunos callejones sin salida.\n"
            "- Cada corredor une vértices cercanos, a menos de 60 metros, y evita cruzarse con otros.\n"
            "- velocity: 8 o 10 en la mayoría de corredores y 6 en unos pocos corredores difíciles.\n"
            "- length: la distancia aproximada entre sus dos vértices; el juego la recalcula con las "
            "coordenadas.\n"
            "\n"
            "GRAFO ELEVADO (ELEVATED):\n"
            "- Entre 15 y 25 vértices repartidos cerca de los corredores del laberinto, a más de 10 metros "
            "de cualquier vértice del laberinto. La BASE va en un extremo del mapa.\n"
            "- Todos los vértices están conectados con la BASE y la mayoría son CANDIDATE. Usa watch_radius "
            "entre 20 y 50 y height entre 0 y 15.\n"
            "- En ambos grafos no puede quedar ningún vértice suelto: todos deben estar conectados.\n"
            "- Cada conexión une vértices cercanos, a menos de 60 metros. Entre 3 y 6 conexiones son "
            "puentes con resistance entre 1 y 4; los caminos omiten resistance. No incluyas tiempos en "
            "las aristas elevadas: se derivan de config_feet_speed y config_motorcycle_speed.\n"
            "\n"
            "PARÁMETROS:\n"
            "- config_beta entre 0.02 y 0.1, config_helicopter_speed entre 10 y 16, config_feet_speed 2.78 "
            "y config_motorcycle_speed 8.33, como en el editor manual. config_score_time 30.\n"
            "- config_evading_damage_time = 300 / (200 * tanks + 100 * trucks + 50 * robots), con tres "
            "decimales.\n"
            "\n"
            "CONVOY:\n"
            "- Cantidades enteras no negativas de tanques, camiones y robots, con un total entre 30 y 120 "
            "máquinas.\n"
            "\n"
            "Devuelve solo JSON, sin explicación, markdown ni texto adicional."
        )

    # Call the model with the AI role. maxTokens limits the length of the answer.
    async def callModel(self, prompt, timeout, maxTokens):
        completion = await self._client.chat.completions.create(
            model=self._model,
            messages=self._messages(prompt),
            response_format={"type": "json_object"},
            max_completion_tokens=maxTokens,
            timeout=timeout,
        )
        return completion.choices[0].message.content

    # Close the HTTP connections of the client when the game window closes.
    async def close(self):
        if self._client is not None:
            await self._client.close()

    # True when main.py injected a client and a model; otherwise False with errorMessage.
    def hasClient(self):
        if self._client is None or not self._model:
            self._errorMessage = "La generación con IA requiere GROQ_API_KEY y GROQ_MODEL configurados."
            return False
        return True

    # System and user messages of a model call.
    def _messages(self, prompt):
        return [
            {
                "role": "system",
                "content": "You generate game scenarios. Answer only with a single valid JSON object "
                           "that follows the schema given by the user, with no extra text and no markdown.",
            },
            {"role": "user", "content": prompt},
        ]

    # Call Persistence to check the JSON schema of the answer.
    def verifySchema(self, content):
        errorMessage = Persistence.validateSchema(content)
        if errorMessage:
            self._errorMessage = errorMessage
            return False
        return True
