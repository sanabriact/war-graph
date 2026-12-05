from models.transport.transport import Transport
class Helicopter(Transport):
    def __init__(self, velocity, cost, remainingUses):
        super().__init__(capacity=4, velocity=velocity)
        self._cost = cost                    # fixed cost per flight
        self._remainingUses = remainingUses

    def getCost(self):
        return self._cost

    def setCost(self, cost):
        self._cost = cost

    def getRemainingUses(self):
        return self._remainingUses

    def setRemainingUses(self, remainingUses):
        self._remainingUses = remainingUses