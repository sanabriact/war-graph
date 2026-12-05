class Clock:
    def __init__(self, fixedStep):
        self._currentTime = 0.0
        self._stopped = False
        self._scale = 1.0              # 1.0 normal speed, 2.0 double (Pygame)
        self._fixedStep = fixedStep    # size of one simulation tick (Pygame)
        self._accumulator = 0.0        # real time not yet turned into ticks (Pygame)

    def getCurrentTime(self):
        return self._currentTime

    def setCurrentTime(self, currentTime):
        self._currentTime = currentTime

    def getStopped(self):
        return self._stopped

    def setStopped(self, stopped):
        self._stopped = stopped

    def getScale(self):
        return self._scale

    def setScale(self, scale):
        self._scale = scale

    def getFixedStep(self):
        return self._fixedStep

    def setFixedStep(self, fixedStep):
        self._fixedStep = fixedStep

    def getAccumulator(self):
        return self._accumulator

    def setAccumulator(self, accumulator):
        self._accumulator = accumulator
