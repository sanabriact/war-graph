import asyncio
from math import dist, isfinite
from sys import float_info

from logic.persistence import Persistence
from logic.convoy_manager import ConvoyManager
from logic.deployment_manager import DeploymentManager
from logic.event_manager import EventManager
from logic.resource_manager import ResourceManager
from logic.settings import Settings
from logic.tower_planner import TowerPlanner
from models.convoy.convoy import Convoy
from models.convoy.robot_soldier import RobotSoldier
from models.convoy.tank import Tank
from models.convoy.truck import Truck
from models.transport.by_foot import ByFoot
from models.transport.helicopter import Helicopter
from models.transport.motorcycle import Motorcycle
from models.soldier.artilery import Artillery
from models.soldier.infantry import Infantry
from models.soldier.sniper import Sniper
from models.tower.tower import Tower
from structures.edge import Edge
from structures.graph import Graph
from structures.vertex import Vertex

# Class that manages the game logic (Orquestator)
class GameController:
    def __init__(self, clock, eventManager, resourceManager, graph, towers, convoy, aiOrchestrator):
        self._clock = clock                      # logical simulation clock (logic.clock.Clock)
        self._eventManager = eventManager        # simulation events (logic.event_manager.EventManager)
        self._resourceManager = resourceManager
        self._graph = graph
        self._towers = towers
        self._convoy = convoy                    # enemy convoy of the match, None until it is ready
        self._convoyRequest = None               # asyncio task that prepares the convoy while "loading"
        self._scenarioRequest = None
        self._aiOrchestrator = aiOrchestrator    # "Generar con IA" flow (logic.ai_orchestrator.AIOrchestrator)
        self._scenario = None                    # dictionary of the last valid scenario (AI or JSON)
        self._scenarioSource = "manual"
        self._manualConvoy = {"tanks": 20, "trucks": 20, "robots": 20}
        self._editorEdges = set()                # edges whose weights the editor derived from geometry
        self._editMode = "select"
        self._phase = "edit"                     # edit -> deploy -> loading -> playing -> finished
        self._towerPlanner = None                # result of the tower planning (logic.tower_planner.TowerPlanner)
        self._deploymentManager = None            # ground trips and bridge events during deployment
        self._errorMessage = ""                  # why the last scenario or settings failed, "" if they did not
        self._matchStartTime = None               # logical clock time when the match starts
        self._convoyManager = None               # movement of the convoy during the match
        self._matchResult = ""                   # set when elimination, escape or the time limit ends the match
        self._matchEndTime = None                # logical time when the match ended
        # Configurable values of the game, starting with the default ones
        self._settings = Settings(
            k=5, do=60, hn=3, alpha=10, tp=30,
            budget=3000, beta=0.1, helicopterCost=200, helicopterSpeed=10,
            towerHeight=10, watchRadius=10, corridorVelocity=5,
            footSpeed=5 * 1000 / 3600, motorcycleSpeed=5 * 1000 / 3600 * 3,
        )

    # Getters and setters
    def getClock(self):
        return self._clock

    def setClock(self, clock):
        self._clock = clock

    def getEventManager(self):
        return self._eventManager

    def setEventManager(self, eventManager):
        self._eventManager = eventManager

    def getResourceManager(self):
        return self._resourceManager

    def setResourceManager(self, resourceManager):
        self._resourceManager = resourceManager

    def getGraph(self):
        return self._graph

    def setGraph(self, graph):
        self._graph = graph

    def getEditMode(self):
        return self._editMode

    def setEditMode(self, editMode):
        self._editMode = editMode

    def getPhase(self):
        return self._phase

    def setPhase(self, phase):
        self._phase = phase

    def getTowerPlanner(self):
        return self._towerPlanner

    def setTowerPlanner(self, towerPlanner):
        self._towerPlanner = towerPlanner

    def getDeploymentManager(self):
        return self._deploymentManager

    def setDeploymentManager(self, deploymentManager):
        self._deploymentManager = deploymentManager

    def getTowers(self):
        return self._towers

    def setTowers(self, towers):
        self._towers = towers

    def getConvoy(self):
        return self._convoy

    def setConvoy(self, convoy):
        self._convoy = convoy

    def getConvoyRequest(self):
        return self._convoyRequest

    def setConvoyRequest(self, convoyRequest):
        self._convoyRequest = convoyRequest

    def getAiOrchestrator(self):
        return self._aiOrchestrator

    def setAiOrchestrator(self, aiOrchestrator):
        self._aiOrchestrator = aiOrchestrator

    def getScenario(self):
        return self._scenario

    def getScenarioSource(self):
        return self._scenarioSource

    def getErrorMessage(self):
        return self._errorMessage

    def setErrorMessage(self, errorMessage):
        self._errorMessage = errorMessage

    def getSettings(self):
        return self._settings

    def setSettings(self, settings):
        self._settings = settings

    def getMatchStartTime(self):
        return self._matchStartTime

    def setMatchStartTime(self, matchStartTime):
        self._matchStartTime = matchStartTime

    def getConvoyManager(self):
        return self._convoyManager

    def setConvoyManager(self, convoyManager):
        self._convoyManager = convoyManager

    def getMatchResult(self):
        return self._matchResult

    def setMatchResult(self, matchResult):
        self._matchResult = matchResult

    def getMatchEndTime(self):
        return self._matchEndTime

    def setMatchEndTime(self, matchEndTime):
        self._matchEndTime = matchEndTime

    # Seconds of match: until now, or until the end once the match is over.
    def getElapsedMatchTime(self):
        if self._matchStartTime is None:
            return 0
        if self._matchEndTime is not None:
            return round(self._matchEndTime - self._matchStartTime, 10)
        return self._clock.getCurrentTime() - self._matchStartTime

    # Turn real time into fixed logical ticks and process the due simulation events.
    def update(self, realDelta):
        if self._scenarioRequest is not None and self._scenarioRequest.done():
            try:
                success = self._scenarioRequest.result()
            except Exception:
                success = False
            self._scenarioRequest = None
            if not success:
                self._errorMessage = "Error generando con IA. Intente nuevamente."

        # The convoy is prepared in the background while the "loading" screen is shown
        if self._convoyRequest is not None and self._convoyRequest.done():
            self._receiveConvoy()

        # When the match is over the updates stop (section 11)
        if self._phase == "finished":
            return

        accumulator = self._clock.getAccumulator() + realDelta * self._clock.getScale()
        fixedStep = self._clock.getFixedStep()
        while accumulator >= fixedStep and self._phase != "finished":
            accumulator = round(accumulator - fixedStep, 10)
            # Round fixed-step time so floating-point drift does not delay due events.
            nextTime = round(self._clock.getCurrentTime() + fixedStep, 10)
            self._clock.setCurrentTime(nextTime)
            if self._phase == "playing":
                # Same time: troop arrivals (1), attacks (2), convoy arrival (3), time limit (4).
                self._eventManager.schedule(time=nextTime, priority=2, eventType="combatUpdate", data=None)

            # Due events one at a time, in (time, priority, sequence) order: the ones a handler
            # schedules for this tick are processed in their place. Each manager handles its own types
            event = self._eventManager.popNextDue(self._clock.getCurrentTime())
            while event is not None and self._phase != "finished":
                if self._deploymentManager is not None:
                    self._deploymentManager.handleEvent(event)
                if self._convoyManager is not None:
                    self._handleMatchEvent(event)

                if self._phase != "finished":
                    event = self._eventManager.popNextDue(self._clock.getCurrentTime())

        if self._phase != "finished":
            self._clock.setAccumulator(accumulator)

    # Events of the match: combat updates (attacks and rewards), the 300 s limit and the convoy movement.
    def _handleMatchEvent(self, event):
        eventTime = event.getTime()
        if event.getEventType() == "combatUpdate":
            reward = self._convoyManager.resolveAttacks(eventTime)
            if reward > 0:
                self._resourceManager.addReward(reward)
            if self._convoy.getAliveCount() == 0:
                self._finishMatch("elimination", eventTime)
        elif event.getEventType() == "matchTimeLimit":
            self._finishMatch("survival", eventTime)
        elif event.getEventType() == "autoReassign":
            self._autoReassign(eventTime)
            if self._phase == "playing":
                self._eventManager.schedule(time=round(eventTime + 1, 10), priority=1,
                                            eventType="autoReassign", data=None)
        else:
            self._convoyManager.handleEvent(event)
            if self._convoyManager.getExitReached():
                self._finishMatch("defeat", self._convoyManager.getExitTime())

    # End the match with result at the logical time endTime.
    def _finishMatch(self, result, endTime):
        self._phase = "finished"
        self._matchResult = result
        self._matchEndTime = endTime
        self._clock.setCurrentTime(endTime)
        self._clock.setAccumulator(0)

    
    # --------- Commands called by the UI from the "newGame" screen ----------
    def isLoading(self):
        return self._scenarioRequest is not None or self._phase == "loading"

    def _scheduleLoading(self, operation):
        return asyncio.create_task(operation)

    def startScenarioGeneration(self):
        if not self.isLoading():
            self._errorMessage = ""
            self._scenarioRequest = self._scheduleLoading(self.createWithAI())

    # Build a new game whose map is generated with AI.
    # Return True if the scenario is valid (kept in scenario); otherwise False with errorMessage.
    async def createWithAI(self):
        if not await self._aiOrchestrator.generateScenario():
            self._errorMessage = self._aiOrchestrator.getErrorMessage()
            return False
        
        content = self._aiOrchestrator.getResponse()
        if Persistence.validateSchema(content):
            self._errorMessage = "El escenario generado no cumple el formato requerido."
            return False
        return self._loadScenario(content, source="ai")

    # Build a new game whose map is loaded from the JSON file the user selected (path).
    # Return True if the scenario is valid (kept in scenario); otherwise False with errorMessage.
    def loadFromJSON(self, path):
        # 2. Validate the imported JSON
        try:
            content = Persistence.readFile(path)
        except (OSError, UnicodeDecodeError):
            self._errorMessage = "No se pudo leer el archivo seleccionado."
            return False
        
        errorMessage = Persistence.validateSchema(content)

        # 3. Verification: invalid JSON goes back to the initial state with the error message
        if errorMessage:
            self._errorMessage = errorMessage
            return False

        # 4. Valid JSON schema
        return self._loadScenario(content, source="json")

    def _loadScenario(self, content, source="json"):
        errorMessage = Persistence.validateSchema(content)
        if errorMessage:
            self._errorMessage = errorMessage
            return False
        scenario = Persistence.parseScenario(content)
        values = {}
        for param in scenario["params"]:
            values.update(param)
        graphs = {"MAZE": Graph("MAZE"), "ELEVATED": Graph("ELEVATED")}
        for layer in scenario["graphs"]:
            graph = graphs[layer["type"]]
            for node in layer["vertexes"]:
                height = 0
                watchRadius = 0
                if layer["type"] == "ELEVATED":
                    height = node["height"]
                    watchRadius = node["watch_radius"]
                graph.insertVertex(Vertex(node["id"], node["label"], node["coordinates"][:], node["type"],
                                          height=height, watchRadius=watchRadius))
        for group in scenario["edges"]:
            graph = graphs[group["graph_type"]]
            for link in group["edges_list"]:
                resistance = None
                velocity = 0
                edgeType = "path"
                length = link["length"]
                times = {}
                if group["graph_type"] == "MAZE":
                    edgeType = "corridor"
                    velocity = link["velocity"]
                else:
                    times = self._groundTimes(length, values["config_feet_speed"],
                                              values["config_motorcycle_speed"])
                    if "resistance" in link:
                        edgeType = "bridge"
                        resistance = link["resistance"]
                graph.insertEdge(Edge((link["node1"], link["node2"]), resistance, times,
                                      length, velocity=velocity, edgeType=edgeType))
        self._scenario = scenario
        self._scenarioSource = source
        self._applySettings(values)
        self._errorMessage = ""
        self._prepareMap(graphs=graphs)
        return True

    # Build a new game whose map is created manually by the player.
    # It starts with the settings screen, so there is no scenario and no error yet.
    def createManually(self):
        self._scenario = None
        self._scenarioSource = "manual"
        self._errorMessage = ""

        return self.readSettings()

    # --------- Commands called by the UI from the "settings" screen ----------
    # Current settings as simple data for the UI, keyed by the "params" names of the JSON schema.
    def readSettings(self):
        values = {
            "config_towers": self._settings.getK(),
            "config_score_time": self._settings.getDo(),
            "config_helicopter_uses": self._settings.getHn(),
            "config_evading_damage_time": self._settings.getAlpha(),
            "config_bridges_reconstruction_time": self._settings.getTp(),
            "config_budget": self._settings.getBudget(),
            "config_beta": self._settings.getBeta(),
            "config_helicopter_cost": self._settings.getHelicopterCost(),
            "config_helicopter_speed": self._settings.getHelicopterSpeed(),
            "config_feet_speed": self._settings.getFootSpeed(),
            "config_motorcycle_speed": self._settings.getMotorcycleSpeed(),
            "convoy_tanks": self._manualConvoy["tanks"],
            "convoy_trucks": self._manualConvoy["trucks"],
            "convoy_robots": self._manualConvoy["robots"],
        }
        if self._scenario is not None and "convoy" in self._scenario:
            values["convoy_tanks"] = self._scenario["convoy"]["tanks"]
            values["convoy_trucks"] = self._scenario["convoy"]["trucks"]
            values["convoy_robots"] = self._scenario["convoy"]["robots"]
        return values

    # Save the values the player typed (same keys as readSettings) into Settings.
    # Return True if they are valid; otherwise False with errorMessage and Settings unchanged.
    def saveSettings(self, values):
        errorMessage = Persistence.validateManualSetup(values)
        if errorMessage:
            self._errorMessage = errorMessage
            return False

        self._errorMessage = ""
        settings = {}
        for key in ("config_towers", "config_score_time", "config_helicopter_uses",
                    "config_evading_damage_time", "config_bridges_reconstruction_time",
                    "config_budget", "config_beta", "config_helicopter_cost", "config_helicopter_speed",
                    "config_feet_speed", "config_motorcycle_speed"):
            settings[key] = values[key]
        self._applySettings(settings)
        self._manualConvoy = {"tanks": values["convoy_tanks"], "trucks": values["convoy_trucks"],
                              "robots": values["convoy_robots"]}
        self._prepareMap()
        return True

    def _applySettings(self, values):
        self._settings.setK(values["config_towers"])
        self._settings.setDo(values["config_score_time"])
        self._settings.setHn(values["config_helicopter_uses"])
        self._settings.setAlpha(values["config_evading_damage_time"])
        self._settings.setTp(values["config_bridges_reconstruction_time"])
        self._settings.setBudget(values["config_budget"])
        self._settings.setBeta(values["config_beta"])
        self._settings.setHelicopterCost(values["config_helicopter_cost"])
        self._settings.setHelicopterSpeed(values["config_helicopter_speed"])
        self._settings.setFootSpeed(values["config_feet_speed"])
        self._settings.setMotorcycleSpeed(values["config_motorcycle_speed"])

    def _groundTimes(self, length, footSpeed, motorcycleSpeed):
        return {"feet": length / footSpeed, "motorcycle": length / motorcycleSpeed}

    def _prepareMap(self, graphs=None):
        self._editMode = "select"
        self._editorEdges.clear()
        self._phase = "edit"
        self._matchStartTime = None
        self._matchEndTime = None
        self._matchResult = ""
        self._convoyManager = None
        # Events of a previous game (flights, bridges, convoy) must not reach the new managers
        self._eventManager = EventManager()
        if self._convoyRequest is not None:
            self._convoyRequest.cancel()
            self._convoyRequest = None
        self._convoy = None
        self._towerPlanner = None
        self._deploymentManager = None
        self._towers = []
        self._resourceManager = None
        self._graph = {"MAZE": Graph("MAZE"), "ELEVATED": Graph("ELEVATED")}

        if graphs is not None:
            self._graph = graphs
            return

        if self._scenario is None:
            return

        for layer in self._scenario["graphs"]:
            graph = self._graph[layer["type"]]
            for node in layer["vertexes"]:
                # Only elevated vertexes use z and RV; without them in the JSON, the defaults of Settings
                height = 0
                watchRadius = 0
                if layer["type"] == "ELEVATED":
                    height = node["height"]
                    watchRadius = node["watch_radius"]

                vertex = Vertex(node["id"], node["label"], node["coordinates"][:], node["type"],
                                height=height, watchRadius=watchRadius)
                graph.insertVertex(vertex)
                
        for group in self._scenario["edges"]:
            graph = self._graph[group["graph_type"]]
            for link in group["edges_list"]:
                labels = (link["node1"], link["node2"])

                # Maze corridor: length and velocity only
                if group["graph_type"] == "MAZE":
                    corridor = Edge(labels, resistance=None, times={}, length=link["length"], velocity=link["velocity"])
                    graph.insertEdge(corridor)
                else:
                    resistance = link.get("resistance")
                    edgeType = "path"
                    if resistance is not None:
                        edgeType = "bridge"
                    times = self._groundTimes(link["length"], self._settings.getFootSpeed(),
                                              self._settings.getMotorcycleSpeed())

                    graph.insertEdge(Edge(
                        labels,
                        resistance,
                        times,
                        link["length"],
                        edgeType=edgeType,
                    ))

    # The UI supplies drawing functions; all graphics objects stay in ui/.
    # drawGraph(graph, highlighted) also receives the edges to highlight: the watched
    # corridors of the maze and the minimum spanning tree TE of the elevated graph.
    def renderMap(self, drawTerrain, drawGraph):
        coveredCorridors = set()
        supplyTree = []
        if self._towerPlanner is not None:
            coveredCorridors = self._towerPlanner.getCoveredCorridors()
            supplyTree = self._towerPlanner.getSupplyTree()

        drawTerrain()
        drawGraph(self._graph["MAZE"], coveredCorridors)
        drawGraph(self._graph["ELEVATED"], supplyTree)

    def canEdit(self, layer):
        return (self._phase == "edit" and self._editMode != "finished" and
                (layer == "ELEVATED" or (layer == "MAZE" and self._scenarioSource in ("manual", "ai"))))

    def selectLayer(self, layer):
        if not self.canEdit(layer):
            return False
        
        self._editMode = layer
        self._errorMessage = ""
        return True

    def addMapVertex(self, coordinates):
        if not self.canEdit(self._editMode):
            return
        
        graph = self._graph[self._editMode]
        nodes = graph.getVertexes()
        usedIds = set()
        for node in nodes.values():
            usedIds.add(node.getId())

        index = len(nodes) + 1
        prefix = "M"
        role = "NORMAL"
        height = 0
        watchRadius = 0
        if self._editMode == "ELEVATED":
            prefix = "E"
            height = self._settings.getTowerHeight()
            watchRadius = self._settings.getWatchRadius()
            if not nodes:
                role = "BASE"

        while index in usedIds or prefix + str(index) in nodes:
            index += 1

        vertex = Vertex(index, prefix + str(index), list(coordinates), role,
                        height=height, watchRadius=watchRadius)
        graph.insertVertex(vertex)
        self._errorMessage = ""

    def setElevatedVertexType(self, label, vertexType):
        allowedTypes = ("BASE", "CANDIDATE", "TRANSIT", "HELIPORT", "NORMAL")
        if not self.canEdit("ELEVATED") or vertexType not in allowedTypes:
            return False
        nodes = self._graph["ELEVATED"].getVertexes()
        if label not in nodes:
            return False
        if vertexType == "BASE":
            for base in self._graph["ELEVATED"].getVertexesByType("BASE"):
                base.setType("NORMAL")
        nodes[label].setType(vertexType)
        self._errorMessage = ""
        return True

    def moveMapVertex(self, label, coordinates):
        if not self.canEdit(self._editMode):
            return False
        nodes = self._graph[self._editMode].getVertexes()
        if label not in nodes:
            return False
        if not isinstance(coordinates, (list, tuple)) or len(coordinates) != 2:
            return False
        for value in coordinates:
            if type(value) not in (int, float) or not 0 < value <= float_info.max:
                self._errorMessage = "El nodo debe quedar dentro del mapa, con coordenadas positivas y finitas."
                return False

        vertex = nodes[label]
        updates = []
        for edge in vertex.getEdges():
            otherLabel = edge.getOtherLabel(label)
            if otherLabel != label:
                length = dist(coordinates, nodes[otherLabel].getCoordinates())
                if not isfinite(length) or length <= 0:
                    self._errorMessage = "Dos nodos conectados deben tener una distancia positiva y finita."
                    return False
                if edge in self._editorEdges:
                    updates.append((edge, length))

        # Commit only after every incident edge has been checked.
        vertex.setCoordinates(list(coordinates))
        for edge, length in updates:
            edge.setLength(length)
        self._errorMessage = ""
        return True

    # Delete an editable vertex and its incident edges from the current layer.
    def removeMapVertex(self, label):
        if not self.canEdit(self._editMode):
            return False
        removed = self._graph[self._editMode].removeVertex(label)
        if removed is None:
            return False
        for edge in removed.getEdges():
            self._editorEdges.discard(edge)
        self._errorMessage = ""
        return True

    def markMazeVertex(self, label, role):
        if self._editMode != "MAZE" or not self.canEdit("MAZE") or role not in ("IN", "OUT"):
            return
        
        nodes = self._graph["MAZE"].getVertexes()
        if label not in nodes:
            return

        # The new IN cannot be a direct neighbour of the OUT, and vice versa
        oppositeRole = "OUT"
        if role == "OUT":
            oppositeRole = "IN"

        for edge in nodes[label].getEdges():
            for neighbourLabel in edge.getLabels():
                if neighbourLabel != label and nodes[neighbourLabel].getType() == oppositeRole:
                    self._errorMessage = "La entrada (IN) y la salida (OUT) no pueden estar unidas por una arista."
                    return

        for node in self._graph["MAZE"].getVertexesByType(role):
            node.setType("NORMAL")
        nodes[label].setType(role)
        self._errorMessage = ""

    def getMapEdge(self, origin, destination):
        if not self.canEdit(self._editMode):
            return None

        edges = self._graph[self._editMode].getEdgesBetween(origin, destination)
        if not edges:
            return None
        return edges[0]

    # Create or update the edge between origin and destination in the layer being edited.
    # value is the resistance of an elevated bridge. A maze corridor ignores it and always uses
    # the default velocity of Settings (the manual editor does not ask for it).
    # Return True, or False with errorMessage and nothing changed.
    def saveMapEdge(self, origin, destination, value=None, edgeType="bridge"):
        if not self.canEdit(self._editMode):
            return False

        graph = self._graph[self._editMode]
        nodes = graph.getVertexes()
        if origin == destination or origin not in nodes or destination not in nodes:
            self._errorMessage = "Arrastra entre dos nodos distintos de la misma capa."
            return False

        # The entry and the exit of the maze cannot be joined directly
        endpointTypes = {nodes[origin].getType(), nodes[destination].getType()}
        if self._editMode == "MAZE" and endpointTypes == {"IN", "OUT"}:
            self._errorMessage = "No se puede unir directamente la entrada (IN) con la salida (OUT)."
            return False

        # Maze corridors use the default velocity; elevated paths and bridges have distinct properties.
        if self._editMode == "MAZE":
            value = self._settings.getCorridorVelocity()
        elif edgeType not in ("path", "bridge"):
            self._errorMessage = "Selecciona camino o puente para la conexión elevada."
            return False
        elif edgeType == "bridge" and (type(value) is not int or value <= 0):
            self._errorMessage = "Ingresa una resistencia entera mayor que cero."
            return False

        # Coordinates are metres; edge weights are simulated seconds (one per clock tick).
        length = dist(nodes[origin].getCoordinates(), nodes[destination].getCoordinates())
        if not isfinite(length) or length <= 0:
            self._errorMessage = "La distancia entre los nodos debe ser positiva y finita."
            return False

        edge = self.getMapEdge(origin, destination)

        # Maze corridor: length and velocity only, t(e) = length / velocity
        if self._editMode == "MAZE":
            if edge is None:
                edge = Edge(labels=(origin, destination), resistance=None, times={}, length=length, velocity=value)
                graph.insertEdge(edge)
            else:
                edge.setLength(length)
                edge.setVelocity(value)

            self._editorEdges.add(edge)
            self._errorMessage = ""
            return True

        resistance = value
        if edgeType == "path":
            resistance = None
        times = self._groundTimes(length, self._settings.getFootSpeed(), self._settings.getMotorcycleSpeed())

        if edge is None:
            edge = Edge(labels=(origin, destination), resistance=resistance, times=times, length=length,
                        edgeType=edgeType)
            graph.insertEdge(edge)
        else:
            # The rebuilt bridge goes back to the resistance typed here
            edge.setResistance(resistance)
            edge.setMaxResistance(resistance)
            edge.setLength(length)
            edge.setTimes(times)
            edge.setType(edgeType)
            edge.setAvailable(True)

        self._editorEdges.add(edge)
        self._errorMessage = ""
        return True

    def _buildManualScenario(self):
        params = []
        settings = self.readSettings()
        for key in ("config_towers", "config_score_time", "config_helicopter_uses",
                    "config_evading_damage_time", "config_bridges_reconstruction_time",
                    "config_budget", "config_beta", "config_helicopter_cost", "config_helicopter_speed",
                    "config_feet_speed", "config_motorcycle_speed"):
            params.append({key: settings[key]})
        graphData = []
        edgeData = []
        for graphType in ("MAZE", "ELEVATED"):
            graph = self._graph[graphType]
            vertexData = []
            for vertex in graph.getVertexes().values():
                node = {"id": vertex.getId(), "label": vertex.getLabel(),
                        "coordinates": vertex.getCoordinates()[:], "type": vertex.getType()}
                if graphType == "ELEVATED":
                    node["height"] = vertex.getHeight()
                    node["watch_radius"] = vertex.getWatchRadius()
                vertexData.append(node)
            graphData.append({"type": graphType, "vertexes": vertexData})
            links = []
            for edge in graph.getEdges():
                firstLabel, secondLabel = edge.getLabels()
                link = {"node1": firstLabel, "node2": secondLabel, "length": edge.getLength()}
                if graphType == "MAZE":
                    link["velocity"] = edge.getVelocity()
                else:
                    if edge.getType() == "bridge":
                        link["resistance"] = edge.getResistance()
                links.append(link)
            edgeData.append({"graph_type": graphType, "edges_list": links})
        return {"params": params, "convoy": self._manualConvoy, "graphs": graphData, "edges": edgeData}

    # Close the map editor and plan the towers (TE, S(p) rounds).
    # Return True and go to the "deploy" phase, or False with errorMessage and nothing changed.
    def finishMap(self):
        if self._phase != "edit":
            return False

        entries = self._graph["MAZE"].getVertexesByType("IN")
        exits = self._graph["MAZE"].getVertexesByType("OUT")
        if len(entries) != 1 or len(exits) != 1:
            self._errorMessage = "Marca un nodo IN y otro OUT en el laberinto antes de finalizar."
            return False

        bases = self._graph["ELEVATED"].getVertexesByType("BASE")
        if len(bases) != 1:
            self._errorMessage = "El grafo elevado debe tener exactamente una base (BASE)."
            return False

        _, path = self._graph["MAZE"].dijkstra(entries[0].getLabel(), exits[0].getLabel(), weightKey="length")
        if not path:
            self._errorMessage = "Debe existir un camino entre la entrada (IN) y la salida (OUT)."
            return False

        if self._scenarioSource == "manual":
            scenario = self._buildManualScenario()
            errorMessage = Persistence.validateScenario(scenario)
            if errorMessage:
                self._errorMessage = errorMessage
                return False
            self._scenario = scenario

        planner = TowerPlanner(
            elevatedGraph=self._graph["ELEVATED"],
            mazeGraph=self._graph["MAZE"],
            scoreTime=self._settings.getDo(),
            maxTowers=self._settings.getK(),
        )
        errorMessage = planner.plan()
        if errorMessage:
            self._errorMessage = errorMessage
            return False

        # Without towers nothing can be bought or deployed, so the map stays in the editor
        if not planner.getTowerLabels():
            self._errorMessage = ("Ningún nodo elevado vigila un corredor: acerca los nodos de Ge "
                                  "al laberinto o aumenta su radio de vigilancia RV.")
            return False

        self._towerPlanner = planner
        self._towers = self._buildTowers()
        self._resourceManager = ResourceManager(self._settings.getBudget(), self._buildCosts())
        baseLabel = self._towerPlanner.getBaseLabel()
        transports = self._groundTransports()
        self._deploymentManager = DeploymentManager(
            elevatedGraph=self._graph["ELEVATED"],
            towers=self._towers,
            resourceManager=self._resourceManager,
            eventManager=self._eventManager,
            clock=self._clock,
            settings=self._settings,
            baseLabel=baseLabel,
            helicopter=Helicopter(
                velocity=self._settings.getHelicopterSpeed(),
                cost=self._settings.getHelicopterCost(),
                remainingUses=self._settings.getHn(),
            ),
            byFoot=transports["feet"],
            motorcycle=transports["motorcycle"],
        )
        self._editMode = "finished"
        self._phase = "deploy"
        self._errorMessage = ""
        return True

    # Ground transports of section 7: on foot one soldier at 5 km/h, by motorcycle one or two
    # soldiers three times faster. Their velocities give the bridge times of the manual editor.
    def _groundTransports(self):
        return {
            "feet": ByFoot(velocity=self._settings.getFootSpeed()),
            "motorcycle": Motorcycle(velocity=self._settings.getMotorcycleSpeed()),
        }

    # One Tower per chosen position; its vertex changes to "TOWER".
    def _buildTowers(self):
        towers = []
        vertexes = self._graph["ELEVATED"].getVertexes()
        for label in self._towerPlanner.getTowerLabels():
            vertex = vertexes[label]
            vertex.setType("TOWER")
            towers.append(Tower(label, vertex.getHeight()))
        return towers

    # Soldier class of each kind the player can buy. A new kind only needs a new entry.
    def _soldierClasses(self):
        return {"infantry": Infantry, "sniper": Sniper, "artillery": Artillery}

    # Price of each soldier kind (taken from its class) and of one helicopter flight.
    def _buildCosts(self):
        costs = {}
        for kind, soldierClass in self._soldierClasses().items():
            costs[kind] = soldierClass().getCost()

        costs["helicopterFlight"] = self._settings.getHelicopterCost()
        return costs

    # Places still free in the towers, counting occupants, reservations and the soldiers
    # already bought that wait in the inventory (every one of them must reach a tower).
    def _freeTowerSlots(self):
        freeSlots = 0
        for tower in self._towers:
            freeSlots += tower.getFreeSlots()

        return freeSlots - len(self._resourceManager.getInventory())

    # --------- Commands called by the UI during deployment and play ----------
    # Buy a soldier of kind ("infantry", "sniper" or "artillery"); it appears at the base.
    # Return True, or False with errorMessage and nothing changed.
    def buySoldier(self, kind):
        if self._phase not in ("deploy", "playing"):
            self._errorMessage = "Solo puedes comprar soldados durante el despliegue o la partida."
            return False

        if self._resourceManager is None:
            self._errorMessage = "No hay recursos disponibles para comprar soldados."
            return False

        soldierClasses = self._soldierClasses()
        if kind not in soldierClasses:
            self._errorMessage = "Tipo de soldado desconocido."
            return False

        if not self._towers:
            self._errorMessage = "No hay torres: no se pueden comprar soldados."
            return False

        if self._freeTowerSlots() <= 0:
            self._errorMessage = "Las torres no tienen cupo para más soldados (3 por torre)."
            return False

        soldier = soldierClasses[kind]()

        if not self._resourceManager.purchase(soldier):
            self._errorMessage = self._resourceManager.getErrorMessage()
            return False

        self._errorMessage = ""
        return True

    # Sell soldiers still waiting in the base inventory.
    # ResourceManager validates the selection and applies the full refund atomically.
    def sellSoldier(self, inventoryIndexes):
        if self._phase not in ("deploy", "playing"):
            self._errorMessage = "Solo puedes vender soldados durante el despliegue o la partida."
            return False

        if self._resourceManager is None:
            self._errorMessage = "No hay un inventario disponible para vender soldados."
            return False

        result = self._resourceManager.sell(inventoryIndexes)
        self._errorMessage = self._resourceManager.getErrorMessage()
        return result

    # Send the soldiers at inventoryIndexes to towerLabel with transport ("feet", "motorcycle"
    # or "helicopter"). Return True, or False with errorMessage and nothing changed.
    def orderTransport(self, inventoryIndexes, towerLabel, transport):
        if self._phase not in ("deploy", "playing") or self._deploymentManager is None:
            self._errorMessage = "Los traslados solo se pueden ordenar durante el despliegue o la partida."
            return False

        result = self._deploymentManager.orderTransport(inventoryIndexes, towerLabel, transport)
        self._errorMessage = self._deploymentManager.getErrorMessage()
        return result

    # Move occupied soldiers between fixed towers during deployment or play.
    def moveTowerSoldiers(self, soldiers, originLabel, destinationLabel, transport):
        if self._phase not in ("deploy", "playing") or self._deploymentManager is None:
            self._errorMessage = "Los traslados entre torres solo se permiten durante la partida."
            return False

        result = self._deploymentManager.moveSoldiers(soldiers, originLabel, destinationLabel, transport)
        self._errorMessage = self._deploymentManager.getErrorMessage()
        return result

    # Begin the match once at least one soldier is defending a tower.
    def startMatch(self):
        if self._phase != "deploy":
            self._errorMessage = "La partida solo se puede iniciar durante el despliegue."
            return False

        soldiersInTowers = 0
        for tower in self._towers:
            soldiersInTowers += len(tower.getSoldiers())
        if soldiersInTowers == 0:
            self._errorMessage = "Despliega al menos un soldado antes de iniciar."
            return False

        entries = self._graph["MAZE"].getVertexesByType("IN")
        if not entries:
            self._errorMessage = "Falta la entrada del laberinto para colocar el convoy."
            return False
        entry = entries[0]

        counts = self._manualConvoy
        if self._scenario is not None:
            counts = self._scenario["convoy"]

        # The match time starts in _receiveConvoy, when the convoy is ready
        self._convoyRequest = self._scheduleLoading(self._prepareConvoy(counts, soldiersInTowers, entry))
        self._phase = "loading"
        self._errorMessage = ""
        return True

    # Background task of startMatch: build the convoy from already validated scenario counts.
    async def _prepareConvoy(self, counts, deployedSoldiers, entry):
        # Ids follow the order tanks, trucks, robots: attack ties are broken by id
        machines = []
        for kind, machineClass in (("tanks", Tank), ("trucks", Truck), ("robots", RobotSoldier)):
            for _ in range(counts[kind]):
                machines.append(machineClass(len(machines) + 1))

        return counts, Convoy(machines, entry)

    # Release active requests before closing their shared client.
    async def close(self):
        for request in (self._scenarioRequest, self._convoyRequest):
            if request is not None:
                request.cancel()
                await asyncio.gather(request, return_exceptions=True)
        self._scenarioRequest = None
        self._convoyRequest = None
        await self._aiOrchestrator.close()

    # Called by update when the convoy task ends: start the match, or go back to "deploy".
    def _receiveConvoy(self):
        request = self._convoyRequest
        self._convoyRequest = None

        # A failed task returns None; unexpected exceptions receive a safe local message.
        try:
            result = request.result()
            message = ""
            if result is None:
                message = self._aiOrchestrator.getErrorMessage()
        except Exception:
            result = None
            message = "No se pudo preparar el convoy."

        if result is None:
            self._phase = "deploy"
            self._errorMessage = message + " Pulsa Iniciar partida para reintentar."
            return

        counts, convoy = result
        self._convoy = convoy
        if self._scenario is not None:
            self._scenario["convoy"] = counts

        exitLabel = None
        exits = self._graph["MAZE"].getVertexesByType("OUT")
        if exits:
            exitLabel = exits[0].getLabel()

        self._convoyManager = ConvoyManager(
            mazeGraph=self._graph["MAZE"],
            elevatedGraph=self._graph["ELEVATED"],
            towers=self._towers,
            convoy=convoy,
            eventManager=self._eventManager,
            settings=self._settings,
            exitLabel=exitLabel,
        )

        # The 300 s limit counts from here, not from the click: the wait for Groq is not match time
        self._phase = "playing"
        self._matchStartTime = self._clock.getCurrentTime()
        self._convoyManager.start(self._matchStartTime)
        self._eventManager.schedule(time=round(self._matchStartTime + 1, 10), priority=1,
                                    eventType="autoReassign", data=None)
        self._eventManager.schedule(time=round(self._matchStartTime + 300, 10), priority=4,
                                    eventType="matchTimeLimit", data=None)

    # Reassign one soldier when the current corridor is covered by a different planned tower.
    def _autoReassign(self, eventTime):
        if self._phase != "playing" or self._towerPlanner is None or self._deploymentManager is None:
            return

        currentCorridor = self._convoy.getCurrentCorridor()
        if currentCorridor is None:
            return

        watchedCorridors = self._towerPlanner.getWatchedCorridors()
        towerUtilities = self._towerPlanner.getTowerUtilities()
        destinationLabel = None
        destinationUtility = None
        for label in self._towerPlanner.getTowerLabels():
            if currentCorridor in watchedCorridors.get(label, []):
                destination = self._deploymentManager.findTower(label)
                utility = towerUtilities.get(label, 0)
                if (destination is not None and destination.getFreeSlots() > 0 and
                        (destinationLabel is None or utility > destinationUtility)):
                    destinationLabel = label
                    destinationUtility = utility

        if destinationLabel is None:
            return

        for origin in self._towers:
            originLabel = origin.getVertexLabel()
            originUtility = towerUtilities.get(originLabel, 0)
            if (originLabel != destinationLabel and
                    currentCorridor not in watchedCorridors.get(originLabel, []) and
                    destinationUtility > originUtility):
                for soldier in origin.getSoldiers():
                    if not self._deploymentManager.isSoldierTravelling(soldier):
                        moved = self._deploymentManager.moveSoldiers(
                            [soldier], originLabel, destinationLabel, transport="automatic")
                        if moved:
                            self._errorMessage = ""
                            return

    # A tower is full when occupants and reserved places reach its capacity.
    # Towers exist only after finishMap, together with the DeploymentManager.
    def isTowerFull(self, towerLabel):
        if self._deploymentManager is None:
            return False

        tower = self._deploymentManager.findTower(towerLabel)
        if tower is None:
            return False
        return tower.getFreeSlots() <= 0

    # Logical time to draw now: the clock plus the real time not yet turned into ticks.
    def _getRenderTime(self):
        return self._clock.getCurrentTime() + self._clock.getAccumulator()

    # Convoy position and remaining route for drawing, or None before the match.
    def getConvoyPosition(self):
        if self._convoyManager is None:
            return None
        return self._convoyManager.getConvoyPosition(self._getRenderTime())

    def getConvoyRouteCoordinates(self):
        if self._convoyManager is None:
            return []
        return self._convoyManager.getRouteCoordinates(self._getRenderTime())

    # Live machines of each kind, resistance and direction of the convoy, or None before the match.
    def getConvoyFormation(self):
        if self._convoyManager is None:
            return None
        return self._convoyManager.getFormation()

    # Why the convoy chose its last corridor, "" before the match.
    def getConvoyDecision(self):
        if self._convoyManager is None:
            return ""
        return self._convoyManager.getLastDecision()

    # What the last combat update did, for the panel, or "" before the first attack.
    def getLastAttack(self):
        if self._convoyManager is None:
            return ""
        return self._convoyManager.getLastAttack()

    # Attacks of the last seconds with their age, for the animations, or [] before the match.
    # extraRealTime: real seconds the UI keeps showing the map after the end of the match; the
    # clock is stopped then, so they are added here to let the last animations finish.
    def getRecentShots(self, extraRealTime=0):
        if self._convoyManager is None:
            return []

        renderTime = self._getRenderTime() + extraRealTime * self._clock.getScale()
        return self._convoyManager.getRecentShots(renderTime)

    def getTravellers(self):
        if self._deploymentManager is None:
            return []
        return self._deploymentManager.getTravellers(self._getRenderTime())
