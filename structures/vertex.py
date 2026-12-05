class Vertex:
    def __init__(self, id, label, coordinates, type, height=0, watchRadius=0):
        self._id = id                    # number >= 0
        self._label = label              # unique name inside its graph (used by the edges)
        self._coordinates = coordinates  # [x, y]
        self._type = type                # "IN", "OUT", "BASE", "TOWER", "CANDIDATE" or "NORMAL"
        self._edges = []                 # edges that touch this vertex (shared with the other endpoint)
        self._height = height            # z of a tower built here, in metres (elevated graph only)
        self._watchRadius = watchRadius  # RV: corridors whose midpoint is this close are watched (elevated graph only)

    def getId(self):
        return self._id

    def setId(self, id):
        self._id = id

    def getLabel(self):
        return self._label

    def setLabel(self, label):
        self._label = label

    def getCoordinates(self):
        return self._coordinates

    def setCoordinates(self, coordinates):
        self._coordinates = coordinates

    def getType(self):
        return self._type

    def setType(self, type):
        self._type = type

    def getEdges(self):
        return self._edges

    def setEdges(self, edges):
        self._edges = edges

    def getHeight(self):
        return self._height

    def setHeight(self, height):
        self._height = height

    def getWatchRadius(self):
        return self._watchRadius

    def setWatchRadius(self, watchRadius):
        self._watchRadius = watchRadius
