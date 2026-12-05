# Something scheduled to happen at a logical time.
# eventType says what happens (e.g. "arrival", "bridge_collapse") and data
# holds who is involved (soldiers, tower, bridge...).


class Event:
    def __init__(self, time, priority, sequence, eventType, data):
        self._time = time              # logical second when it happens
        self._priority = priority      # lower runs first when times are equal
        self._sequence = sequence      # unique increasing number, final tie-breaker
        self._eventType = eventType
        self._data = data
        self._cancelled = False        # ignored when popped if True

    def getTime(self):
        return self._time

    def setTime(self, time):
        self._time = time

    def getPriority(self):
        return self._priority

    def setPriority(self, priority):
        self._priority = priority

    def getSequence(self):
        return self._sequence

    def setSequence(self, sequence):
        self._sequence = sequence

    def getEventType(self):
        return self._eventType

    def setEventType(self, eventType):
        self._eventType = eventType

    def getData(self):
        return self._data

    def setData(self, data):
        self._data = data

    def getCancelled(self):
        return self._cancelled

    def setCancelled(self, cancelled):
        self._cancelled = cancelled
