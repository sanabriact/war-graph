# Tower that holds soldiers (aggregation: soldiers exist on their own).

from structures.queue import Queue


class Tower:
    def __init__(self, vertexLabel, height, range):
        self._vertexLabel = vertexLabel      # label of the elevated vertex where it stands
        self._height = height                # z
        self._soldiers = []                  # list of Soldier
        self._range = range                  # watch radius RV of its position
        self._capacity = 3                   # max soldiers, counting the ones on their way
        self._reservationQueue = Queue(isPriority=False)  # soldiers on their way to this tower

    def getVertexLabel(self):
        return self._vertexLabel

    def setVertexLabel(self, vertexLabel):
        self._vertexLabel = vertexLabel

    def getHeight(self):
        return self._height

    def setHeight(self, height):
        self._height = height

    def getSoldiers(self):
        return self._soldiers

    def setSoldiers(self, soldiers):
        self._soldiers = soldiers

    def getRange(self):
        return self._range

    def setRange(self, range):
        self._range = range

    def getCapacity(self):
        return self._capacity

    def setCapacity(self, capacity):
        self._capacity = capacity

    def getReservationQueue(self):
        return self._reservationQueue

    def setReservationQueue(self, reservationQueue):
        self._reservationQueue = reservationQueue

    # Places taken: soldiers inside plus the ones on their way (reservations). The single place
    # of this rule, so a reserved place is never counted as free (section 7).
    def getOccupiedSlots(self):
        return len(self._soldiers) + self._reservationQueue.size()

    def getFreeSlots(self):
        return self._capacity - self.getOccupiedSlots()
