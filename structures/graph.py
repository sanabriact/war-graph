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
        if label in self._vertexes and self._vertexes[label] is not vertex:
            raise ValueError("A vertex with this label already exists")
        self._vertexes[label] = vertex
        return vertex

    # Connect an edge to its two endpoints, which must already be in the graph.
    def insertEdge(self, edge):
        labels = edge.getLabels()
        if len(labels) != 2 or labels[0] not in self._vertexes or labels[1] not in self._vertexes:
            raise ValueError("Both edge endpoints must already exist in the graph")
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
        raise ValueError("Unknown edge weight: " + str(weightKey))
