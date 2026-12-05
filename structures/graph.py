import heapq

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

    # Check whether the available edges contain a cycle.
    def hasCycle(self):
        visited = set()
        for label in self._vertexes:
            if label not in visited and self._hasCycleFrom(label, None, visited):
                return True
        return False

    # Depth-first search: reaching a visited vertex through an edge other than the one
    # used to arrive (parentEdge) closes a cycle. Comparing edges also detects parallel edges.
    def _hasCycleFrom(self, label, parentEdge, visited):
        visited.add(label)
        for edge in self._vertexes[label].getEdges():
            if edge.getAvailable():
                otherLabel = self._getOtherLabel(edge, label)
                if otherLabel not in visited:
                    if self._hasCycleFrom(otherLabel, edge, visited):
                        return True
                elif edge is not parentEdge:
                    return True
        return False

    # True if every vertex can be reached from any other through available edges.
    # Breadth-first search from one vertex: the graph is connected if it visits all of them.
    # An empty graph is considered connected; the other rules (IN/OUT, BASE) reject it.
    def isConnected(self):
        if not self._vertexes:
            return True

        startLabel = next(iter(self._vertexes))
        visited = {startLabel}
        pending = Queue()
        pending.enqueue(startLabel)

        while not pending.isEmpty():
            currentLabel = pending.dequeue()
            for edge in self._vertexes[currentLabel].getEdges():
                if edge.getAvailable():
                    nextLabel = self._getOtherLabel(edge, currentLabel)
                    if nextLabel not in visited:
                        visited.add(nextLabel)
                        pending.enqueue(nextLabel)

        return len(visited) == len(self._vertexes)

    # Return the edges of a minimum spanning tree from startLabel,
    # or of a minimum spanning forest when no start label is given.
    def prim(self, startLabel=None, weightKey="length"):
        if startLabel is not None and startLabel not in self._vertexes:
            raise ValueError("Start label must exist in the graph")

        solution = []
        visited = set()
        order = 0   # tie-breaker so heapq never compares two edges
        if startLabel is not None:
            startLabels = [startLabel]
        else:
            startLabels = list(self._vertexes)
        for currentStartLabel in startLabels:
            if currentStartLabel not in visited:
                visited.add(currentStartLabel)
                queue = []
                order = self._pushFrontier(currentStartLabel, visited, queue, order, weightKey)
                while queue:
                    weight, nextLabel, _, _, edge = heapq.heappop(queue)
                    if nextLabel not in visited:
                        visited.add(nextLabel)
                        solution.append(edge)
                        order = self._pushFrontier(nextLabel, visited, queue, order, weightKey)
        return solution

    # Return (distances, path): distances maps each label to (previous label, distance)
    # and path is the list of labels of the shortest path, or [] if endLabel cannot be reached.
    # With endLabel None it does not stop early: every distance is final and the path is [].
    def dijkstra(self, startLabel, endLabel, weightKey="length"):
        if startLabel not in self._vertexes:
            raise ValueError("Start and end labels must exist in the graph")
        if endLabel is not None and endLabel not in self._vertexes:
            raise ValueError("Start and end labels must exist in the graph")

        distances = {label: (None, float("inf")) for label in self._vertexes}
        distances[startLabel] = (None, 0)
        queue = [(0, 0, startLabel)]
        order = 1   # tie-breaker for equal distances
        visited = set()

        while queue:
            currentDistance, _, currentLabel = heapq.heappop(queue)
            if currentLabel not in visited:
                visited.add(currentLabel)
                if currentLabel == endLabel:
                    break

                for edge in self._vertexes[currentLabel].getEdges():
                    if edge.getAvailable():
                        nextLabel = self._getOtherLabel(edge, currentLabel)
                        if nextLabel not in visited:
                            edgeWeight = self._getEdgeWeight(edge, weightKey)
                            if edgeWeight < 0:
                                raise ValueError("Dijkstra requires non-negative edge weights")
                            candidateDistance = currentDistance + edgeWeight
                            if candidateDistance < distances[nextLabel][1]:
                                distances[nextLabel] = (currentLabel, candidateDistance)
                                heapq.heappush(queue, (candidateDistance, order, nextLabel))
                                order += 1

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
    def _pushFrontier(self, label, visited, queue, order, weightKey):
        for edge in self._vertexes[label].getEdges():
            if edge.getAvailable():
                nextLabel = self._getOtherLabel(edge, label)
                if nextLabel not in visited:
                    weight = self._getEdgeWeight(edge, weightKey)
                    heapq.heappush(queue, (weight, nextLabel, label, order, edge))
                    order += 1
        return order

    # Endpoint of the edge that is not label (label itself for a self-loop).
    def _getOtherLabel(self, edge, label):
        firstLabel, secondLabel = edge.getLabels()
        if firstLabel == label:
            return secondLabel
        return firstLabel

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
