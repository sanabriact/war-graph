import random
from logic.persistence import Persistence

# Class that calls the GROQ API key and returns a valid JSON schema.
class AIOrchestrator:
    def __init__(self, client, model):
        self._client = client            # chat client already built with Groq
        self._model = model              # model name, read from the .env file 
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
        except (FileNotFoundError, PermissionError, UnicodeDecodeError) as error:
            self._errorMessage = "Could not read the JSON schema: " + str(error)
            return False
        
        randomChoice = random.randint(1,2)
        prompt = self.buildPrompt(schema, randomChoice)

        # Model call
        try:
            self._response = await self.callModel(prompt, timeout=self._client.timeout)
        except Exception as error:
            self._errorMessage = "Model call failed: " + str(error)
            return False

        # Schema verification
        return self.verifySchema(self._response)

    # Read the scenario JSON schema from schemaPath the first time and keep it
    def loadSchema(self):
        if self._schema is None:
            with open(self._schemaPath, "r", encoding="utf-8") as file:
                self._schema = file.read()
                
        return self._schema

    # Build and return the user prompt sent to the model.
    def buildPrompt(self, schema, random):
        if random == 1:
            graphsInstruction = (
                "\"graphs\": exactly one graph with \"type\": \"MAZE\". "
                "Do not generate an ELEVATED graph.\n"
            )
            edgesInstruction = (
                "\"edges\": exactly one object with \"graph_type\": \"MAZE\". "
                "Do not generate edges for an ELEVATED graph.\n"
            )
        else:
            graphsInstruction = (
                "\"graphs\": exactly two graphs, one with \"type\": \"MAZE\" "
                "and one with \"type\": \"ELEVATED\".\n"
            )
            edgesInstruction = (
                "\"edges\": exactly two objects, one with \"graph_type\": \"MAZE\" "
                "and one with \"graph_type\": \"ELEVATED\".\n"
            )

        return (
            "Generate a scenario for the WarGraph game as a single JSON object.\n"
            "\n"
            "The JSON must follow exactly the schema below, except for the number "
            "of graphs and edge groups, which is defined in the additional instructions. "
            "In the schema, expressions such as "
            "\"number > 1\" or \"0 <= number <= 360\" are constraints on the value, not literal text, "
            "and \"...\" means that the list can contain more items with the same shape. "
            "Follow every rule listed after the schema.\n"
            "\n"
            "SCHEMA:\n"
            + schema + "\n"
            "\n"
            "Additional instructions:\n"
            "1. \"params\": include every configuration object of the schema, in the same order, "
            "each with its single key and a value that satisfies its constraint.\n"
            "2. " + graphsInstruction +
            "Inside each generated graph, every \"id\" and every \"label\" is unique. "
            "Both layers share the same map. Give every vertex a distinct [x, y] position in metres, "
            "with 4 <= x <= 94 and 4 <= y <= 66. Use the left, centre and right of the map and vary "
            "the y coordinates to occupy the top, middle and bottom as well. Avoid placing vertices "
            "along a single line. Aim for at least 6 metres between vertex centres, including across layers.\n"
            "3. Vertex \"type\" is a single string, never a list.\n"
            "   - MAZE: exactly one \"IN\" (the entry of the maze), exactly one \"OUT\" (the exit of "
            "the maze) and every other vertex is \"NORMAL\".\n"
            "   - MAZE: at least 6 vertexes.\n"
            "   - ELEVATED, only if required: exactly one \"BASE\" and every other vertex is \"NORMAL\". "
            "Do not use \"TOWER\" or \"CANDIDATE\". "
            "Every ELEVATED vertex has \"height\" (number >= 0) and \"watch_radius\" (number > 0), in metres.\n"
            "4. " + edgesInstruction +
            "Each \"edges_list\" is a flat list of edge objects, with no nested lists.\n"
            "   - \"node1\" and \"node2\" are the \"label\" of vertexes of the graph named in \"graph_type\". "
            "Graphs are undirected, so their order does not matter.\n"
            "   - Each generated graph must be strongly connected in the sense of mutual reachability: "
            "every pair of vertices in the same layer must have a path between them using that layer's "
            "edges. Each undirected edge can be traversed both ways; list it only once.\n"
            "   - MAZE edges are corridors with only \"length\" and \"velocity\", both numbers greater than 0. "
            "They never have \"resistance\" or \"times\".\n"
            "   - ELEVATED edges are bridges: \"times\" has exactly two objects in this order: {\"feet\": number} and "
            "{\"motorcycle\": number}, both greater than 0; \"length\" is a number greater than 0 and "
            "\"resistance\" is a whole number greater than 0.\n"
            "5. Omit the optional convoy field. Its composition is requested separately at match start.\n"
            "6. Answer only with the JSON object: no comments, no \"...\", no markdown and no extra text."
        )

    # Build the prompt that asks for the convoy, given how many soldiers defend the towers.
    def buildConvoyPrompt(self, deployedSoldiers):
        return (
            "Choose a varied convoy for a WarGraph match with "
            + str(deployedSoldiers) + " defenders already in towers. "
            "Choose a total of 30 to 250 machines, inclusive, according to the number of defenders. "
            "Distribute that total among tanks, trucks and robots using non-negative integer counts. "
            "Return only a JSON object, for example {\"convoy\":{\"tanks\":15,\"trucks\":25,\"robots\":40}}."
        )

    # Ask the model for the convoy composition at match start.
    # Return True and keep the answer text in response, or False with errorMessage.
    async def generateConvoy(self, deployedSoldiers):
        self._response = None
        self._errorMessage = ""

        if not self.hasClient():
            return False

        prompt = self.buildConvoyPrompt(deployedSoldiers)

        # Same time limit as the scenario call, so the loading screen cannot wait forever
        try:
            content = await self.callModel(prompt, timeout=self._client.timeout)
        except Exception:
            self._errorMessage = "No se pudo obtener el convoy de Groq."
            return False

        errorMessage = Persistence.validateConvoyContent(content)
        if errorMessage:
            self._errorMessage = errorMessage
            return False

        self._response = content
        return True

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

    # main.py passes None when the .env has no GROQ_API_KEY or GROQ_MODEL: the game still
    # starts and only the Groq features fail with this message.
    def hasClient(self):
        if self._client is None:
            self._errorMessage = "Falta configurar GROQ_API_KEY y GROQ_MODEL en el archivo .env."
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
