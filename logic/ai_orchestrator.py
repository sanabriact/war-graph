from logic.persistence import Persistence

# Class that calls the GROQ API key and returns a valid JSON schema.
class AIOrchestrator:
    def __init__(self, client, model):
        self._client = client            # optional injected chat client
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

        # Model call
        try:
            timeout = getattr(self._client, "timeout", 60)
            self._response = await self.callModel(prompt, timeout=timeout)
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
            "GM debe tener un camino entre IN y OUT, y no debe conectarlos directamente; puede haber "
            "otros vértices aislados. GE también puede tener componentes desconectadas.\n"
            "Usa tipos de vértice permitidos por el esquema. Toda posición ELEVATED debe incluir "
            "height y watch_radius. Los caminos elevados omiten resistance; los puentes incluyen "
            "resistance. No incluyas tiempos en las aristas elevadas: se derivan de config_feet_speed "
            "y config_motorcycle_speed globales.\n"
            "Incluye convoy con cantidades enteras no negativas de tanques, camiones y robots, "
            "con un total de 1 a 3000. Devuelve solo JSON, sin explicación, markdown ni texto adicional."
        )

    # Call the model with the AI role.
    async def callModel(self, prompt, timeout):
        completion = await self._client.chat.completions.create(
            model=self._model,
            messages=self._messages(prompt),
            response_format={"type": "json_object"},
            timeout=timeout,
        )
        return completion.choices[0].message.content

    # Close the HTTP connections of the client when the game window closes.
    async def close(self):
        if self._client is not None:
            await self._client.close()

    # Load the Groq client only when AI generation is requested.
    def hasClient(self):
        if self._client is None:
            try:
                from dotenv import dotenv_values
                from groq import AsyncGroq
                config = dotenv_values(".env")
                apiKey = config.get("GROQ_API_KEY")
                model = config.get("GROQ_MODEL")
                if apiKey and model:
                    self._client = AsyncGroq(api_key=apiKey)
                    self._model = model
            except Exception:
                self._client = None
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
