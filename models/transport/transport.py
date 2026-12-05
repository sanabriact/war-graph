class Transport:
    def __init__(self, capacity, velocity):
        self._capacity = capacity    # max soldiers carried
        self._velocity = velocity

    def getCapacity(self):
        return self._capacity

    def setCapacity(self, capacity):
        self._capacity = capacity

    def getVelocity(self):
        return self._velocity

    def setVelocity(self, velocity):
        self._velocity = velocity