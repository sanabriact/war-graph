import json
from math import isfinite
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
        except (TypeError, ValueError):   # TypeError if content is None, ValueError if it is not JSON
            return "El contenido no es un JSON válido."
        
        if not isinstance(data, dict):
            return "El JSON debe ser un objeto con \"params\", \"graphs\" y \"edges\"."

        # The order matters: _validateEdges uses the labels of the graphs already validated
        for validator in (Persistence._validateParams, Persistence._validateGraphs, Persistence._validateEdges):
            errorMessage = validator(data)
            if errorMessage:
                return errorMessage
        # The convoy is optional: when it is missing, Groq chooses it at match start
        if "convoy" in data:
            return Persistence.validateConvoy(data["convoy"])
        return ""

    # Return "" if counts is a valid convoy composition, otherwise the error message.
    # The same rules apply to a JSON file and to the answer of Groq.
    @staticmethod
    def validateConvoy(counts):
        maxMachines = 256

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

    # Return "" if content (answer of Groq) is a JSON object with only "convoy", otherwise the error message.
    @staticmethod
    def validateConvoyContent(content):
        try:
            data = json.loads(content)
        except (TypeError, ValueError, RecursionError):
            return "Groq devolvió una composición de convoy inválida."

        if not isinstance(data, dict) or data.keys() != {"convoy"}:
            return "Groq devolvió una composición de convoy inválida."

        return Persistence.validateConvoy(data["convoy"])

    # Return "" if the values typed on the settings screen are valid, otherwise the error message.
    # values: dictionary "params" key -> number, or None when the field is not a number.
    @staticmethod
    def validateSettings(values):
        rules = Persistence._settingsRules()
        if not isinstance(values, dict) or values.keys() != rules.keys():
            return "La configuración debe incluir los " + str(len(rules)) + " parámetros del escenario."

        for key, (check, description) in rules.items():
            value = values[key]
            if not Persistence._isNumber(value) or (isinstance(value, float) and not isfinite(value)):
                return f'"{key}" debe ser un número finito.'
            if not check(value):
                return f'"{key}" debe ser un número {description}.'

        return ""

    # Turn a content already validated with validateSchema into a dictionary.
    @staticmethod
    def parseScenario(content):
        return json.loads(content)

    # True for int and float, False for bool (in Python, True is also an int).
    @staticmethod
    def _isNumber(value):
        return isinstance(value, (int, float)) and not isinstance(value, bool)

    # Shared value rules in the order specified by data/scenario_schema.txt.
    @staticmethod
    def _settingsRules():
        return {
            # K and hn count towers and flights, so they must be whole numbers (K = 2.5 allowed 3 towers)
            "config_towers": (lambda value: isinstance(value, int) and value >= 1, "entero mayor o igual a 1"),
            "config_score_time": (lambda value: value > 0, "mayor que 0"),
            "config_angle": (lambda value: 0 <= value <= 360, "entre 0 y 360"),
            "config_helicopter_uses": (lambda value: isinstance(value, int) and value >= 0, "entero mayor o igual a 0"),
            "config_evading_damage_time": (lambda value: value >= 0, "mayor o igual a 0"),
            "config_bridges_reconstruction_time": (lambda value: value > 0, "mayor que 0"),
            "config_budget": (lambda value: value >= 0, "mayor o igual a 0"),
            "config_beta": (lambda value: value >= 0, "mayor o igual a 0"),
            "config_helicopter_cost": (lambda value: value >= 0, "mayor o igual a 0"),
            "config_helicopter_speed": (lambda value: value > 0, "mayor que 0"),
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

    # MAZE is required; ELEVATED is optional. Each type may appear only once.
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
        if graphTypes.count("MAZE") != 1 or graphTypes.count("ELEVATED") > 1:
            return "\"graphs\" debe tener un único MAZE y, opcionalmente, un único ELEVATED."

        for graph in graphs:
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

            vertexId = vertex.get("id")
            if (not Persistence._isNumber(vertexId) or vertexId < 0
                    or (isinstance(vertexId, float) and not isfinite(vertexId))):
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
                if not Persistence._isNumber(value) or not 0 < value <= float_info.max:
                    return f'{graphType}: la coordenada {axis} de "{label}" debe ser un número finito mayor que 0.'

            vertexType = vertex.get("type")
            if not isinstance(vertexType, str):
                return graphType + ": el \"type\" de \"" + label + "\" debe ser un solo texto, no una lista."
            typeCount[vertexType] = typeCount.get(vertexType, 0) + 1

            # ELEVATED: optional tower height z (>= 0) and watch radius RV (> 0), in metres
            if graphType == "ELEVATED":
                height = vertex.get("height", 0)
                if not Persistence._isNumber(height) or not isfinite(height) or height < 0:
                    return graphType + ": el \"height\" de \"" + label + "\" debe ser un número mayor o igual a 0."

                watchRadius = vertex.get("watch_radius", 1)
                if not Persistence._isNumber(watchRadius) or not isfinite(watchRadius) or watchRadius <= 0:
                    return graphType + ": el \"watch_radius\" de \"" + label + "\" debe ser un número mayor que 0."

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
            graphTypes.append(edgeGroup["graph_type"])
        # Labels of each graph; node1 and node2 must be one of them.
        # In MAZE, also remember the labels of the entry (IN) and the exit (OUT).
        labelsByGraph = {}
        entryLabel = ""
        exitLabel = ""
        for graph in data["graphs"]:
            labels = set()
            for vertex in graph["vertexes"]:
                labels.add(vertex["label"])

                if graph["type"] == "MAZE" and vertex["type"] == "IN":
                    entryLabel = vertex["label"]
                elif graph["type"] == "MAZE" and vertex["type"] == "OUT":
                    exitLabel = vertex["label"]
            labelsByGraph[graph["type"]] = labels

        if sorted(graphTypes) != sorted(labelsByGraph):
            return "\"edges\" debe contener un grupo por cada grafo presente en \"graphs\"."

        for edgeGroup in edges:
            graphType = edgeGroup["graph_type"]
            edgesList = edgeGroup.get("edges_list")
            if not isinstance(edgesList, list):
                return graphType + ": \"edges_list\" debe ser una lista de aristas."
            for edge in edgesList:
                errorMessage = Persistence._validateEdge(edge, graphType, labelsByGraph[graphType])
                if errorMessage:
                    return errorMessage

                # The entry and the exit of the maze cannot be joined directly
                if graphType == "MAZE" and {edge["node1"], edge["node2"]} == {entryLabel, exitLabel}:
                    return "MAZE: no puede haber una arista directa entre la entrada (IN) y la salida (OUT)."

            # MAZE retains full connectivity; ELEVATED may contain isolated components.
            if graphType == "MAZE" and not Persistence._isConnected(labelsByGraph[graphType], edgesList):
                return graphType + ": el laberinto debe ser conexo y conservar una ruta entre IN y OUT."
        return ""

    # Build a temporary unweighted Graph and check its connectivity.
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

    # One edge: both nodes are labels of its graph. The graph is undirected.
    # MAZE corridor: length and velocity. ELEVATED: path or bridge with optional ground times.
    @staticmethod
    def _validateEdge(edge, graphType, labels):
        if not isinstance(edge, dict) or "node1" not in edge or "node2" not in edge:
            return graphType + ": cada arista debe ser un objeto con \"node1\" y \"node2\", sin listas anidadas."

        for key in ("node1", "node2"):
            node = edge.get(key)
            if not isinstance(node, str) or node not in labels:
                return graphType + ": \"" + key + "\" = " + str(node) + " no es el label de un vértice de " + graphType + "."
        edgeName = graphType + ": en la arista " + edge["node1"] + " - " + edge["node2"]

        if graphType == "MAZE":
            for key in ("resistance", "times", "edge_type"):
                if key in edge:
                    return edgeName + ", los corredores del laberinto no tienen \"" + key + "\"."

            for key in ("length", "velocity"):
                value = edge.get(key)
                if not Persistence._isNumber(value) or not isfinite(value) or value <= 0:
                    return edgeName + ", \"" + key + "\" debe ser un número mayor que 0."
            return ""

        length = edge.get("length")
        if not Persistence._isNumber(length) or not isfinite(length) or length <= 0:
            return edgeName + ", \"length\" debe ser un número mayor que 0."

        times = edge.get("times", [])
        if not isinstance(times, list):
            return edgeName + ", \"times\" debe ser una lista de medios terrestres permitidos."

        seenTransports = set()
        for item in times:
            if not isinstance(item, dict) or len(item) != 1:
                return edgeName + ", cada tiempo debe indicar un único medio terrestre."
            transport = next(iter(item))
            if transport not in ("feet", "motorcycle") or transport in seenTransports:
                return edgeName + ", \"times\" solo puede incluir una vez \"feet\" o \"motorcycle\"."
            seenTransports.add(transport)
            value = item[transport]
            if not Persistence._isNumber(value) or not isfinite(value) or value <= 0:
                return edgeName + ", el tiempo \"" + transport + "\" debe ser un número mayor que 0."

        if "velocity" in edge:
            return edgeName + ", los caminos y puentes elevados no tienen \"velocity\"."

        # A resistance identifies a bridge; without it the connection is an elevated path.
        if "resistance" in edge:
            resistance = edge["resistance"]
            if type(resistance) is not int or resistance <= 0:
                return edgeName + ", \"resistance\" debe ser un entero mayor que 0."
        return ""
