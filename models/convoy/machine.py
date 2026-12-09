class Machine:
    def __init__(self, kind, machineId, maxResistance, reward):
        self._kind = kind                    # "tank", "truck" or "robot", given by each subclass
        self._machineId = machineId          # unique identity of the machine
        self._maxResistance = maxResistance  # HP at the start
        self._resistance = maxResistance     # current HP
        self._reward = reward                # money given when destroyed
        self._rewardGiven = False            # reward is paid only once

    def getKind(self):
        return self._kind

    def setKind(self, kind):
        self._kind = kind

    def getMachineId(self):
        return self._machineId

    def setMachineId(self, machineId):
        self._machineId = machineId

    def getMaxResistance(self):
        return self._maxResistance

    def setMaxResistance(self, maxResistance):
        self._maxResistance = maxResistance

    def getResistance(self):
        return self._resistance

    def setResistance(self, resistance):
        self._resistance = resistance

    def getReward(self):
        return self._reward

    def setReward(self, reward):
        self._reward = reward

    def getRewardGiven(self):
        return self._rewardGiven

    def setRewardGiven(self, rewardGiven):
        self._rewardGiven = rewardGiven

    # Return the reward only on the hit that destroys this machine.
    def takeDamage(self, damage):
        if self._resistance <= 0 or damage <= 0:
            return 0

        self._resistance = max(0, self._resistance - damage)
        if self._resistance == 0 and not self._rewardGiven:
            self._rewardGiven = True
            return self._reward
        return 0

