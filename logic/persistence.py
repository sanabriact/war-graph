import json
from math import dist, isfinite
from sys import float_info

from structures.edge import Edge
from structures.graph import Graph
from structures.vertex import Vertex

# Reads scenario JSON files and checks that they follow data/scenario_schema.txt.
# Every method is static: Persistence keeps no state. It is used by the
# "Cargar desde JSON" flow (GameController), the "Generar con IA" flow (AIOrchestrator)
# and the settings screen of "Crear Manualmente" (GameController).
# Error messages are in Spanish because Game shows them on screen.
class Persistence:

    # Read a text file and return its content.
    # Raises OSError / UnicodeDecodeError if it cannot be read; the caller handles them.
    @staticmethod
    def readFile(path):
        with open(path, "r", encoding="utf-8") as file:
            return file.read()

    # Return "" if content is a valid scenario, otherwise the error message.
    # Each validator checks one section; a new rule only needs a new validator in the tuple.
    @staticmethod
    def validateSchema(content):
        try:
            data = json.loads(content)
        except (TypeError, ValueError, RecursionError):
            return "El contenido no es un JSON válido."

        return Persistence.validateScenario(data)

    # Return "" if data is a complete, valid scenario, otherwise a Spanish error message.
    @staticmethod
    def validateScenario(data):
        if not isinstance(data, dict):
            return "El JSON debe ser un objeto con \"params\", \"graphs\" y \"edges\"."

        requiredKeys = {"params", "convoy", "graphs", "edges"}
        if not requiredKeys.issubset(data):
            missingKeys = requiredKeys.difference(data)
            return "Falta el campo obligatorio \"" + sorted(missingKeys)[0] + "\"."
        if data.keys() != requiredKeys:
            return "El escenario solo puede contener params, convoy, graphs y edges."

        # The order matters: _validateEdges uses the labels of the graphs already validated
        for validator in (Persistence._validateParams, Persistence._validateGraphs, Persistence._validateEdges):
            errorMessage = validator(data)
            if errorMessage:
                return errorMessage
        if "convoy" not in data:
            return "Falta el campo obligatorio \"convoy\"."

        return Persistence.validateConvoy(data["convoy"])

    # Return "" if counts is a valid convoy composition, otherwise the error message.
    @staticmethod
    def validateConvoy(counts):
        # 300 machines are already a long match; the AI prompt asks for 30 to 120
        maxMachines = 300

        if not isinstance(counts, dict) or counts.keys() != {"tanks", "trucks", "robots"}:
            return "El convoy debe incluir las cantidades \"tanks\", \"trucks\" y \"robots\"."

        totalMachines = 0
        for count in counts.values():
            # type() and not isinstance(): True and False are also int in Python
            if type(count) is not int or count < 0:
                return "Las cantidades del convoy deben ser enteros mayores o iguales a cero."
            totalMachines += count

        if totalMachines == 0:
            return "El convoy debe tener al menos una máquina."
        if totalMachines > maxMachines:
            return "El convoy puede tener como máximo " + str(maxMachines) + " máquinas."
        return ""

    # Return "" if the values typed on the settings screen are valid, otherwise the error message.
    # values: dictionary "params" key -> number, or None when the field is not a number.
    @staticmethod
    def validateSettings(values):
        rules = Persistence._settingsRules()
        if not isinstance(values, dict) or values.keys() != rules.keys():
            return "La configuración debe incluir los " + str(len(rules)) + " parámetros del escenario."

        for key, (check, description) in rules.items():
            value = values[key]
            if not Persistence._isFiniteNumber(value):
                return f'"{key}" debe ser un número finito.'
            if not check(value):
                return f'"{key}" debe ser un número {description}.'

        return ""

    # Validate the manual settings form and its locally configured convoy together.
    @staticmethod
    def validateManualSetup(values):
        expectedKeys = set(Persistence._settingsRules())
        expectedKeys.update(("convoy_tanks", "convoy_trucks", "convoy_robots"))
        if not isinstance(values, dict) or values.keys() != expectedKeys:
            return "Completa los parámetros y las tres cantidades del convoy."

        settings = {}
        for key in Persistence._settingsRules():
            settings[key] = values[key]

        errorMessage = Persistence.validateSettings(settings)
        if errorMessage:
            return errorMessage

        counts = {
            "tanks": values["convoy_tanks"],
            "trucks": values["convoy_trucks"],
            "robots": values["convoy_robots"],
        }
        return Persistence.validateConvoy(counts)

    # Turn a content already validated with validateSchema into a dictionary.
    @staticmethod
    def parseScenario(content):
        return json.loads(content)

    # True for int and float, False for bool (in Python, True is also an int).
    @staticmethod
    def _isNumber(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    @staticmethod
    def _isFiniteNumber(value):
        if not Persistence._isNumber(value):
            return False
        if isinstance(value, int):
            return -float_info.max <= value <= float_info.max
        return isfinite(value)

    # Shared value rules in the order specified by data/scenario_schema.txt. Every value has an upper
    # limit that keeps the game playable on a map of about 230 x 160 m and a match of 300 s.
    @staticmethod
    def _settingsRules():
        return {
            # K and hn count towers and flights, so they must be whole numbers (K = 2.5 allowed 3 towers).
            # 10 towers are 30 places, more than a map of this size can use
            "config_towers": (lambda value: isinstance(value, int) and 1 <= value <= 10, "entero entre 1 y 10"),
            # D0 is a reference time of the planning: at most the 300 s of a match
            "config_score_time": (lambda value: 0 < value <= 300, "mayor que 0 y menor o igual a 300"),
            "config_helicopter_uses": (lambda value: isinstance(value, int) and 0 <= value <= 10, "entero entre 0 y 10"),
            # alpha = 300 / total HP of the convoy: at most 300 / 50, a convoy of a single robot
            "config_evading_damage_time": (lambda value: 0 <= value <= 6, "entre 0 y 6"),
            # A bridge rebuilt after the 300 s of a match would never come back
            "config_bridges_reconstruction_time": (lambda value: 0 < value <= 300, "mayor que 0 y menor o igual a 300"),
            # 10000 coins buy 20 artillery soldiers, more than the places of 10 towers need
            "config_budget": (lambda value: 0 <= value <= 10000, "entre 0 y 10000"),
            # With z <= 15 m, Ref = Rbase * (1 + beta * z) stays at most 2.5 * Rbase
            "config_beta": (lambda value: 0 <= value <= 0.1, "entre 0 y 0.1"),
            # A flight costs at most two artillery soldiers
            "config_helicopter_cost": (lambda value: 0 <= value <= 1000, "entre 0 y 1000"),
            # Capped near twice the default motorcycle speed, so flights do not cross the map in seconds
            "config_helicopter_speed": (lambda value: 0 < value <= 16, "mayor que 0 y menor o igual a 16"),
            # On foot at most about 14 km/h; the motorcycle never faster than the helicopter cap
            "config_feet_speed": (lambda value: 0 < value <= 4, "mayor que 0 y menor o igual a 4"),
            "config_motorcycle_speed": (lambda value: 0 < value <= 16, "mayor que 0 y menor o igual a 16"),
        }

    @staticmethod
    def _validateParams(data):
        expectedParams = Persistence._settingsRules()
        params = data.get("params")
        if not isinstance(params, list) or len(params) != len(expectedParams):
            return "\"params\" debe ser una lista con los " + str(len(expectedParams)) + " parámetros de configuración."

        values = {}
        for position, key in enumerate(expectedParams):
            param = params[position]
            if not isinstance(param, dict) or list(param.keys()) != [key]:
                return "El parámetro " + str(position + 1) + " de \"params\" debe ser {\"" + key + "\": número}."
            values[key] = param[key]

        return Persistence.validateSettings(values)

    # Exactly one graph of each type is required.
    @staticmethod
    def _validateGraphs(data):
        graphs = data.get("graphs")
        if not isinstance(graphs, list):
            return "\"graphs\" debe ser una lista de grafos."

        graphTypes = []
        for graph in graphs:
            if not isinstance(graph, dict) or graph.get("type") not in ("MAZE", "ELEVATED"):
                return "Cada grafo debe ser de tipo MAZE o ELEVATED."
            graphTypes.append(graph["type"])
        if graphTypes.count("MAZE") != 1 or graphTypes.count("ELEVATED") != 1:
            return "\"graphs\" debe contener exactamente un grafo MAZE y uno ELEVATED."

        for graph in graphs:
            if graph.keys() != {"type", "vertexes"}:
                return "Cada grafo debe contener únicamente type y vertexes."
            errorMessage = Persistence._validateVertexes(graph)
            if errorMessage:
                return errorMessage
        return ""

    # Vertexes of one graph: unique id and label, positive coordinates and the type rules.
    @staticmethod
    def _validateVertexes(graph):
        graphType = graph["type"]
        vertexes = graph.get("vertexes")
        if not isinstance(vertexes, list) or not vertexes:
            return graphType + ": \"vertexes\" debe ser una lista con al menos un vértice."

        ids = set()
        labels = set()
        typeCount = {}   # vertex type -> how many vertexes have it
        for position, vertex in enumerate(vertexes, start=1):
            if not isinstance(vertex, dict):
                return graphType + ": cada vértice debe ser un objeto."

            allowedKeys = {"id", "label", "coordinates", "type"}
            if graphType == "ELEVATED":
                allowedKeys.update(("height", "watch_radius"))
            if not set(vertex).issubset(allowedKeys):
                return graphType + ": el vértice contiene campos no permitidos."

            vertexId = vertex.get("id")
            if not Persistence._isFiniteNumber(vertexId) or vertexId < 0:
                return f'{graphType}: el "id" del vértice {position} debe ser un número finito mayor o igual a 0.'
            if vertexId in ids:
                return graphType + ": el id " + str(vertexId) + " está repetido."
            ids.add(vertexId)

            label = vertex.get("label")
            if not isinstance(label, str) or not label:
                return graphType + ": el vértice " + str(vertexId) + " debe tener un \"label\" de texto."
            if label in labels:
                return graphType + ": el label \"" + label + "\" está repetido."
            labels.add(label)

            coordinates = vertex.get("coordinates")
            if not isinstance(coordinates, list) or len(coordinates) != 2:
                return f'{graphType}: las coordenadas de "{label}" deben ser dos números finitos mayores que 0.'
            for axis, value in zip(("x", "y"), coordinates):
                # Geometry uses floats, even when the JSON supplies integer coordinates.
                if not Persistence._isFiniteNumber(value) or not 0 < value <= float_info.max:
                    return f'{graphType}: la coordenada {axis} de "{label}" debe ser un número finito mayor que 0.'

            vertexType = vertex.get("type")
            if not isinstance(vertexType, str):
                return graphType + ": el \"type\" de \"" + label + "\" debe ser un solo texto, no una lista."
            typeCount[vertexType] = typeCount.get(vertexType, 0) + 1

            # ELEVATED positions store their height and watch radius explicitly. Their limits keep the
            # ranges proportional to the map: with beta <= 0.1 and z <= 15 m the longest effective
            # range is the sniper one, 20 * (1 + 0.1 * 15) = 50 m, and a position does not watch
            # corridors farther than that, which no soldier could reach.
            if graphType == "ELEVATED":
                height = vertex.get("height")
                if not Persistence._isFiniteNumber(height) or not 0 <= height <= 15:
                    return (graphType + ": el \"height\" de \"" + label +
                            "\" debe ser un número mayor o igual a 0 y menor o igual a 15.")

                watchRadius = vertex.get("watch_radius")
                if not Persistence._isFiniteNumber(watchRadius) or not 0 < watchRadius <= 50:
                    return (graphType + ": el \"watch_radius\" de \"" + label +
                            "\" debe ser un número mayor que 0 y menor o igual a 50.")

        # MAZE: one IN and one OUT. ELEVATED: one BASE and typed positions.
        if graphType == "MAZE":
            allowedTypes = ["IN", "OUT", "NORMAL"]
            uniqueTypes = ["IN", "OUT"]
        else:
            allowedTypes = ["BASE", "NORMAL", "CANDIDATE", "TRANSIT", "HELIPORT"]
            uniqueTypes = ["BASE"]

        for vertexType in typeCount:
            if vertexType not in allowedTypes:
                return graphType + ": el tipo de vértice \"" + vertexType + "\" no está permitido."
        for vertexType in uniqueTypes:
            if typeCount.get(vertexType, 0) != 1:
                return graphType + ": debe haber exactamente un vértice de tipo \"" + vertexType + "\"."
        return ""

    # Each graph present in the scenario has exactly one corresponding edge group.
    @staticmethod
    def _validateEdges(data):
        edges = data.get("edges")
        if not isinstance(edges, list):
            return "\"edges\" debe ser una lista de grupos de aristas."

        graphTypes = []
        for edgeGroup in edges:
            if not isinstance(edgeGroup, dict) or not isinstance(edgeGroup.get("graph_type"), str):
                return "Cada grupo de aristas debe indicar su graph_type."
            if edgeGroup.keys() != {"graph_type", "edges_list"}:
                return "Cada grupo de aristas debe contener únicamente graph_type y edges_list."
            graphTypes.append(edgeGroup["graph_type"])
        # Coordinates of each graph by label; node1 and node2 must be one of its labels.
        # In MAZE, also remember the labels of the entry (IN) and the exit (OUT).
        coordinatesByGraph = {}
        entryLabel = ""
        exitLabel = ""
        for graph in data["graphs"]:
            coordinates = {}
            for vertex in graph["vertexes"]:
                coordinates[vertex["label"]] = vertex["coordinates"]

                if graph["type"] == "MAZE" and vertex["type"] == "IN":
                    entryLabel = vertex["label"]
                elif graph["type"] == "MAZE" and vertex["type"] == "OUT":
                    exitLabel = vertex["label"]
            coordinatesByGraph[graph["type"]] = coordinates

        if sorted(graphTypes) != sorted(coordinatesByGraph):
            return "\"edges\" debe contener un grupo por cada grafo presente en \"graphs\"."

        for edgeGroup in edges:
            graphType = edgeGroup["graph_type"]
            edgesList = edgeGroup.get("edges_list")
            if not isinstance(edgesList, list):
                return graphType + ": \"edges_list\" debe ser una lista de aristas."
            for edge in edgesList:
                errorMessage = Persistence._validateEdge(edge, graphType, coordinatesByGraph[graphType])
                if errorMessage:
                    return errorMessage

                # The entry and the exit of the maze cannot be joined directly
                if graphType == "MAZE" and {edge["node1"], edge["node2"]} == {entryLabel, exitLabel}:
                    return "MAZE: no puede haber una arista directa entre la entrada (IN) y la salida (OUT)."

            if graphType == "MAZE" and entryLabel == exitLabel:
                return "MAZE: IN y OUT deben ser vértices diferentes."

            # A match cannot start with loose vertexes; in MAZE this also gives the IN-to-OUT path
            if not Persistence._isConnected(coordinatesByGraph[graphType], edgesList):
                return graphType + ": todos los vértices deben estar conectados por aristas."
        return ""

    # Build a temporary graph with labels and edgesList and reuse Graph.isConnected (breadth-first search).
    @staticmethod
    def _isConnected(labels, edgesList):
        graph = Graph("check")
        vertexId = 0
        for label in labels:
            graph.insertVertex(Vertex(id=vertexId, label=label, coordinates=[1, 1], type="NORMAL"))
            vertexId += 1

        for edge in edgesList:
            graph.insertEdge(Edge(
                labels=(edge["node1"], edge["node2"]),
                resistance=None,
                times={},
                length=1,
                edgeType="path",
            ))

        return graph.isConnected()

    # One edge: both nodes are labels of its graph (keys of coordinates). The graph is undirected.
    # The game derives the length from the coordinates of both nodes, as the manual editor does.
    # MAZE corridor: length and velocity. ELEVATED times come from the global settings.
    @staticmethod
    def _validateEdge(edge, graphType, coordinates):
        if not isinstance(edge, dict) or "node1" not in edge or "node2" not in edge:
            return graphType + ": cada arista debe ser un objeto con \"node1\" y \"node2\", sin listas anidadas."

        allowedKeys = {"node1", "node2", "length"}
        if graphType == "MAZE":
            allowedKeys.add("velocity")
        else:
            allowedKeys.add("resistance")
        if not set(edge).issubset(allowedKeys):
            return graphType + ": la arista contiene propiedades que no corresponden a su tipo."

        for key in ("node1", "node2"):
            node = edge.get(key)
            if not isinstance(node, str) or node not in coordinates:
                return graphType + ": \"" + key + "\" = " + str(node) + " no es el label de un vértice de " + graphType + "."
        edgeName = graphType + ": en la arista " + edge["node1"] + " - " + edge["node2"]
        if edge["node1"] == edge["node2"]:
            return edgeName + ", una arista no puede conectar un vértice consigo mismo."

        distance = dist(coordinates[edge["node1"]], coordinates[edge["node2"]])
        if not isfinite(distance) or distance <= 0:
            return edgeName + ", la distancia entre sus vértices debe ser positiva y finita."

        if graphType == "MAZE":
            for key in ("resistance", "times", "edge_type"):
                if key in edge:
                    return edgeName + ", los corredores del laberinto no tienen \"" + key + "\"."

            for key in ("length", "velocity"):
                value = edge.get(key)
                if not Persistence._isFiniteNumber(value) or value <= 0:
                    return edgeName + ", \"" + key + "\" debe ser un número mayor que 0."

            # Similar velocities keep the pace of the convoy consistent between corridors
            if not 6 <= edge["velocity"] <= 12:
                return edgeName + ", \"velocity\" debe estar entre 6 y 12 m/s."
            return ""

        length = edge.get("length")
        if not Persistence._isFiniteNumber(length) or length <= 0:
            return edgeName + ", \"length\" debe ser un número mayor que 0."

        if "velocity" in edge:
            return edgeName + ", los caminos y puentes elevados no tienen \"velocity\"."

        # A resistance identifies a bridge; without it the connection is an elevated path.
        if "resistance" in edge:
            resistance = edge["resistance"]
            if type(resistance) is not int or resistance <= 0:
                return edgeName + ", \"resistance\" debe ser un entero mayor que 0."
        return ""
