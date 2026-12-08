class Edge:
    # Type is "bridge", "path" or "corridor"; edges are shared by identity between both endpoints.
    def __init__(self, labels, resistance, times, length, velocity=0, edgeType=None):
        self._labels = tuple(labels)     # (label1, label2) of its endpoints; order does not matter (undirected)
        self._type = edgeType
        if self._type is None:
            if velocity > 0:
                self._type = "corridor"
            elif resistance is None:
                self._type = "path"
            else:
                self._type = "bridge"
        self._graph = None               # Graph instance that owns this edge
        self._available = True           # False while it cannot be crossed (e.g. a destroyed bridge)
        self._resistance = resistance    # bridges only; None in a maze corridor
        self._maxResistance = resistance # maximum bridge resistance; None for paths and corridors
        self._times = dict(times)         # permitted transport -> positive seconds to cross it
        self._danger = 0                 # P(e), updated during the game
        self._convoyWeight = 0           # maze corridors only: w(e) = t(e) + alpha * P(e), route weight of the convoy
        self._length = length
        self._velocity = velocity        # maze corridors only: metres per second allowed

    def getType(self):
        return self._type

    def setType(self, edgeType):
        if edgeType not in ("bridge", "path", "corridor"):
            raise ValueError("An edge type must be bridge, path or corridor")
        self._type = edgeType

    # Bind the edge to one graph for its lifetime.
    def _attachToGraph(self, graph):
        if self._graph is not None and self._graph is not graph:
            raise ValueError("An edge cannot belong to more than one graph")
        self._graph = graph

    def getLabels(self):
        return self._labels

    # Endpoint that is not label (label itself for a self-loop). Used by Graph and both managers.
    def getOtherLabel(self, label):
        firstLabel, secondLabel = self._labels
        if firstLabel == label:
            return secondLabel
        return firstLabel

    def getAvailable(self):
        return self._available

    def setAvailable(self, available):
        self._available = available

    def getResistance(self):
        return self._resistance

    def setResistance(self, resistance):
        self._resistance = resistance

    def getMaxResistance(self):
        return self._maxResistance

    def setMaxResistance(self, maxResistance):
        self._maxResistance = maxResistance

    def getTimes(self):
        return dict(self._times)

    def setTimes(self, times):
        self._times = dict(times)

    def getDanger(self):
        return self._danger

    def setDanger(self, danger):
        self._danger = danger

    def getConvoyWeight(self):
        return self._convoyWeight

    def setConvoyWeight(self, convoyWeight):
        self._convoyWeight = convoyWeight

    def getLength(self):
        return self._length

    def setLength(self, length):
        self._length = length

    def getVelocity(self):
        return self._velocity

    def setVelocity(self, velocity):
        self._velocity = velocity
