from math import isfinite

from structures.queue import Queue

# Undirected weighted graph (MAZE or ELEVATED). Vertexes are kept by label and
# each edge is shared by its two endpoints. Only available edges are used by the algorithms.
class Graph:
    def __init__(self, id):
        self._id = id            # name of the graph, e.g. "MAZE" or "ELEVATED"
        self._vertexes = {}      # label -> Vertex

    def getId(self):
        return self._id

    def setId(self, id):
        self._id = id

    def getVertexes(self):
        return self._vertexes

    def setVertexes(self, vertexes):
        self._vertexes = vertexes

    # Add a vertex. Its label must be unique inside the graph.
    def insertVertex(self, vertex):
        label = vertex.getLabel()
        vertexId = vertex.getId()
        coordinates = vertex.getCoordinates()
        vertexType = vertex.getType()

        if not isinstance(label, str) or not label:
            raise ValueError("A vertex label must be a non-empty string")
        if (not isinstance(vertexId, (int, float)) or isinstance(vertexId, bool)
                or not isfinite(vertexId) or vertexId < 0):
            raise ValueError("A vertex id must be a non-negative finite number")
        if label in self._vertexes and self._vertexes[label] is not vertex:
            raise ValueError("A vertex with this label already exists")

        for existing in self._vertexes.values():
            if existing is not vertex and existing.getId() == vertexId:
                raise ValueError("A vertex with this id already exists in the graph")

        if not isinstance(coordinates, (list, tuple)) or len(coordinates) != 2:
            raise ValueError("A vertex must have two positive finite coordinates")
        for coordinate in coordinates:
            if (not isinstance(coordinate, (int, float)) or isinstance(coordinate, bool)
                    or not isfinite(coordinate) or coordinate <= 0):
                raise ValueError("A vertex must have two positive finite coordinates")

        allowedTypes = None
        if self._id == "MAZE":
            allowedTypes = ("IN", "OUT", "NORMAL")
        elif self._id == "ELEVATED":
            allowedTypes = ("BASE", "NORMAL", "CANDIDATE", "TRANSIT", "HELIPORT", "TOWER")
        if allowedTypes is not None and vertexType not in allowedTypes:
            raise ValueError("Vertex type is not valid for this graph")

        self._vertexes[label] = vertex
        return vertex

    # Remove a vertex and its shared edges from every remaining endpoint.
    def removeVertex(self, label):
        if label not in self._vertexes:
            return None

        vertex = self._vertexes[label]
        for edge in vertex.getEdges():
            otherLabel = edge.getOtherLabel(label)
            if otherLabel != label and otherLabel in self._vertexes:
                otherEdges = self._vertexes[otherLabel].getEdges()
                if edge in otherEdges:
                    otherEdges.remove(edge)

        del self._vertexes[label]
        return vertex

    # Connect an edge to its two endpoints, which must already be in the graph.
    def insertEdge(self, edge):
        labels = edge.getLabels()
        if (len(labels) != 2 or not isinstance(labels[0], str) or not labels[0]
                or not isinstance(labels[1], str) or not labels[1]
                or labels[0] not in self._vertexes or labels[1] not in self._vertexes):
            raise ValueError("Both edge endpoints must already exist in the graph")

        edgeType = edge.getType()
        if edgeType not in ("bridge", "path", "corridor"):
            raise ValueError("Unknown edge type")
        if self._id == "MAZE" and edgeType != "corridor":
            raise ValueError("Maze edges must be corridors")
        if self._id == "ELEVATED" and edgeType == "corridor":
            raise ValueError("Maze corridors cannot belong to the elevated graph")

        if not isinstance(edge.getLength(), (int, float)) or isinstance(edge.getLength(), bool):
            raise ValueError("Edge length must be a positive finite number")
        if not isfinite(edge.getLength()) or edge.getLength() <= 0:
            raise ValueError("Edge length must be a positive finite number")

        times = edge.getTimes()
        if not isinstance(times, dict):
            raise ValueError("Edge times must be a dictionary")
        for transport, travelTime in times.items():
            if transport not in ("feet", "motorcycle"):
                raise ValueError("Unknown ground transport")
            if (not isinstance(travelTime, (int, float)) or isinstance(travelTime, bool)
                    or not isfinite(travelTime) or travelTime <= 0):
                raise ValueError("Permitted transport times must be positive finite numbers")

        resistance = edge.getResistance()
        if edgeType == "bridge":
            if type(resistance) is not int or resistance <= 0:
                raise ValueError("Bridge resistance must be a positive integer")
            if edge.getMaxResistance() != resistance:
                raise ValueError("Bridge maximum resistance must match its initial resistance")
        elif resistance is not None or edge.getMaxResistance() is not None:
            raise ValueError("Only bridges can have resistance")

        if edgeType == "corridor":
            velocity = edge.getVelocity()
            if (times or not isinstance(velocity, (int, float)) or isinstance(velocity, bool)
                    or not isfinite(velocity) or velocity <= 0):
                raise ValueError("Maze corridors need a positive velocity and no transport times")
        elif edge.getVelocity() != 0:
            raise ValueError("Only maze corridors can have a velocity")

        edge._attachToGraph(self)
        for label in set(labels):   # a self-loop is stored only once
            edges = self._vertexes[label].getEdges()
            if edge not in edges:
                edges.append(edge)
        return edge

    # True if every vertex can be reached from any other through available edges.
    # Breadth-first search from one vertex: the graph is connected if it visits all of them.
    # An empty graph is considered connected; the other rules (IN/OUT, BASE) reject it.
    def isConnected(self):
        if not self._vertexes:
            return True

        startLabel = next(iter(self._vertexes))
        visited = {startLabel}
        pending = Queue(isPriority=False)
        pending.queue(startLabel)

        while not pending.isEmpty():
            currentLabel = pending.dequeue()
            for edge in self._vertexes[currentLabel].getEdges():
                if edge.getAvailable():
                    nextLabel = edge.getOtherLabel(currentLabel)
                    if nextLabel not in visited:
                        visited.add(nextLabel)
                        pending.queue(nextLabel)

        return len(visited) == len(self._vertexes)

    # Return the edges of a minimum spanning tree from startLabel.
    def prim(self, startLabel, weightKey="length"):
        if startLabel not in self._vertexes:
            raise ValueError("Start label must exist in the graph")

        solution = []
        visited = {startLabel}
        frontier = Queue(isPriority=True)
        self._pushFrontier(startLabel, visited, frontier, weightKey)

        while not frontier.isEmpty():
            nextLabel, edge = frontier.dequeue()
            if nextLabel not in visited:
                visited.add(nextLabel)
                solution.append(edge)
                self._pushFrontier(nextLabel, visited, frontier, weightKey)
        return solution

    # Return (distances, path): distances maps each label to (previous label, distance)
    # and path is the list of labels of the shortest path, or [] if endLabel cannot be reached.
    # With endLabel None it does not stop early: every distance is final and the path is [].
    def dijkstra(self, startLabel, endLabel, weightKey="length"):
        if startLabel not in self._vertexes:
            raise ValueError("Start and end labels must exist in the graph")
        if endLabel is not None and endLabel not in self._vertexes:
            raise ValueError("Start and end labels must exist in the graph")

        distances = {}
        for label in self._vertexes:
            distances[label] = (None, float("inf"))
        distances[startLabel] = (None, 0)
        pending = Queue(isPriority=True)
        pending.queue(startLabel, priority=0)
        visited = set()

        while not pending.isEmpty():
            currentLabel = pending.dequeue()
            if currentLabel not in visited:
                currentDistance = distances[currentLabel][1]
                visited.add(currentLabel)
                if currentLabel == endLabel:
                    break

                for edge in self._vertexes[currentLabel].getEdges():
                    if edge.getAvailable():
                        nextLabel = edge.getOtherLabel(currentLabel)
                        if nextLabel not in visited:
                            edgeWeight = self._getEdgeWeight(edge, weightKey)
                            if edgeWeight is not None:
                                if edgeWeight < 0:
                                    raise ValueError("Dijkstra requires non-negative edge weights")
                                candidateDistance = currentDistance + edgeWeight
                                if candidateDistance < distances[nextLabel][1]:
                                    distances[nextLabel] = (currentLabel, candidateDistance)
                                    pending.queue(nextLabel, priority=candidateDistance)

        if endLabel is None:
            return distances, []

        if distances[endLabel][1] == float("inf"):
            return distances, []

        path = []
        currentLabel = endLabel
        while currentLabel is not None:
            path.append(currentLabel)
            currentLabel = distances[currentLabel][0]
        path.reverse()
        return distances, path

    # Push into the queue the available edges from label to vertexes not visited yet.
    # Tie-break between equivalent minimum spanning trees: with equal weight, the edge that
    # adds the lexicographically smaller vertex wins, then the smaller tree endpoint, then insertion order.
    def _pushFrontier(self, label, visited, frontier, weightKey):
        for edge in self._vertexes[label].getEdges():
            if edge.getAvailable():
                nextLabel = edge.getOtherLabel(label)
                if nextLabel not in visited:
                    weight = self._getEdgeWeight(edge, weightKey)
                    if weight is not None:
                        frontier.queue((nextLabel, edge), priority=(weight, nextLabel, label))

    # Every edge of the graph once: each edge is shared by its two endpoints.
    def getEdges(self):
        edges = []
        seen = set()
        for vertex in self._vertexes.values():
            for edge in vertex.getEdges():
                if edge not in seen:
                    seen.add(edge)
                    edges.append(edge)
        return edges

    # Vertexes whose type is vertexType ("IN", "OUT", "BASE", "TOWER" or "NORMAL"), in insertion order.
    def getVertexesByType(self, vertexType):
        vertexes = []
        for vertex in self._vertexes.values():
            if vertex.getType() == vertexType:
                vertexes.append(vertex)
        return vertexes

    # Every edge that joins firstLabel and secondLabel (more than one with parallel edges), available or not.
    def getEdgesBetween(self, firstLabel, secondLabel):
        edges = []
        if firstLabel not in self._vertexes:
            return edges

        for edge in self._vertexes[firstLabel].getEdges():
            if edge.getOtherLabel(firstLabel) == secondLabel:
                edges.append(edge)
        return edges

    # Available edge of least weight (weightKey as in dijkstra) between two vertexes, or None.
    # With parallel edges it is the one a shortest path between them goes through. Used by the
    # convoy (convoyWeight) and the ground trips (time of their transport).
    def getLightestEdgeBetween(self, firstLabel, secondLabel, weightKey):
        lightestEdge = None
        lightestWeight = None
        for edge in self.getEdgesBetween(firstLabel, secondLabel):
            if edge.getAvailable():
                weight = self._getEdgeWeight(edge, weightKey)
                if weight is not None and (lightestEdge is None or weight < lightestWeight):
                    lightestEdge = edge
                    lightestWeight = weight
        return lightestEdge

    # Midpoint [x, y] of edge.
    def getEdgeMidpoint(self, edge):
        firstLabel, secondLabel = edge.getLabels()
        first = self._vertexes[firstLabel].getCoordinates()
        second = self._vertexes[secondLabel].getCoordinates()
        return [(first[0] + second[0]) / 2, (first[1] + second[1]) / 2]

    # Point [x, y] at progress of the segment from startLabel to endLabel. Progress is limited to 0..1.
    def getPointBetween(self, startLabel, endLabel, progress):
        if progress < 0:
            progress = 0.0
        if progress > 1:
            progress = 1.0

        start = self._vertexes[startLabel].getCoordinates()
        end = self._vertexes[endLabel].getCoordinates()
        x = start[0] + (end[0] - start[0]) * progress
        y = start[1] + (end[1] - start[1]) * progress
        return [x, y]

    # Weight of the edge: "length", "resistance", "danger", "convoyWeight" (w(e) of a maze corridor)
    # or a transport of times ("feet", "motorcycle").
    def _getEdgeWeight(self, edge, weightKey):
        if weightKey == "length":
            return edge.getLength()
        if weightKey == "convoyWeight":
            return edge.getConvoyWeight()
        if weightKey == "resistance":
            return edge.getResistance()
        if weightKey == "danger":
            return edge.getDanger()
        times = edge.getTimes()
        if weightKey in times:
            return times[weightKey]
        if weightKey in ("feet", "motorcycle"):
            return None
        raise ValueError("Unknown edge weight: " + str(weightKey))
