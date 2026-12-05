# One transport operation in progress: soldiers that travel together to a tower.
# It only keeps the state; DeploymentManager moves it edge by edge with events.
class Trip:
    def __init__(self, tripId, soldiers, transport, towerLabel, currentLabel):
        self._tripId = tripId              # increasing number, tie-breaker between trips
        self._soldiers = soldiers          # list of Soldier carried
        self._transport = transport        # "feet" or "motorcycle" (key of edge.getTimes())
        self._towerLabel = towerLabel      # destination tower
        self._currentLabel = currentLabel  # vertex where it is, or the one it left
        self._currentEdge = None           # Edge being crossed, None while at a vertex
        self._nextLabel = None             # other endpoint of currentEdge
        self._edgeStartTime = 0.0          # logical second when it entered currentEdge
        self._edgeDuration = 0.0           # seconds needed to cross currentEdge
        self._state = "moving"             # "moving", "waiting" (no route) or "arrived" (operation finished)
        self._stops = []                   # helicopter only: [towerLabel, soldiers to drop] still to visit

    def getTripId(self):
        return self._tripId

    def setTripId(self, tripId):
        self._tripId = tripId

    def getSoldiers(self):
        return self._soldiers

    def setSoldiers(self, soldiers):
        self._soldiers = soldiers

    def getTransport(self):
        return self._transport

    def setTransport(self, transport):
        self._transport = transport

    def getTowerLabel(self):
        return self._towerLabel

    def setTowerLabel(self, towerLabel):
        self._towerLabel = towerLabel

    def getCurrentLabel(self):
        return self._currentLabel

    def setCurrentLabel(self, currentLabel):
        self._currentLabel = currentLabel

    def getCurrentEdge(self):
        return self._currentEdge

    def setCurrentEdge(self, currentEdge):
        self._currentEdge = currentEdge

    def getNextLabel(self):
        return self._nextLabel

    def setNextLabel(self, nextLabel):
        self._nextLabel = nextLabel

    def getEdgeStartTime(self):
        return self._edgeStartTime

    def setEdgeStartTime(self, edgeStartTime):
        self._edgeStartTime = edgeStartTime

    def getEdgeDuration(self):
        return self._edgeDuration

    def setEdgeDuration(self, edgeDuration):
        self._edgeDuration = edgeDuration

    def getState(self):
        return self._state

    def setState(self, state):
        self._state = state

    def getStops(self):
        return self._stops

    def setStops(self, stops):
        self._stops = stops
