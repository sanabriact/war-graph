class Edge:
    # Elevated edge (bridge): resistance, times and length. Maze corridor: length and velocity,
    # with resistance None and times empty (its travel time is t(e) = length / velocity).
    def __init__(self, labels, resistance, times, length, velocity=0):
        self._labels = labels            # (label1, label2) of its endpoints; order does not matter (undirected)
        self._available = True           # False while it cannot be crossed (e.g. a destroyed bridge)
        self._resistance = resistance    # bridges only; None in a maze corridor
        self._maxResistance = resistance # resistance restored when an elevated bridge is rebuilt
        self._times = times              # transport -> seconds to cross it, e.g. {"feet": 12, "motorcycle": 5}
        self._danger = 0                 # P(e), updated during the game
        self._convoyWeight = 0           # maze corridors only: w(e) = t(e) + alpha * P(e), route weight of the convoy
        self._length = length
        self._velocity = velocity        # maze corridors only: metres per second allowed

    def getLabels(self):
        return self._labels

    def setLabels(self, labels):
        self._labels = labels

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
        return self._times

    def setTimes(self, times):
        self._times = times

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
