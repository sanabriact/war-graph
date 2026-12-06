class Convoy:
    # Compact formation (section 6 of the statement): every live machine shares the position and the route.
    def __init__(self, machines, startVertex):
        self._machines = machines            # list of Machine
        self._currentVertex = startVertex    # GM vertex where the convoy is (or last left)
        self._previousVertex = None          # needed for the "no immediate backtrack" rule
        self._currentCorridor = None         # GM edge being traversed, None at a vertex
        self._corridorStartTime = 0          # logical time when it entered the current corridor
        self._corridorDuration = 0           # t(e) = length / velocity of the current corridor, in seconds
        self._route = []                     # labels of the last chosen route, from the current vertex to the exit

    def getMachines(self):
        return self._machines

    def setMachines(self, machines):
        self._machines = machines

    def getCurrentVertex(self):
        return self._currentVertex

    def setCurrentVertex(self, currentVertex):
        self._currentVertex = currentVertex

    def getPreviousVertex(self):
        return self._previousVertex

    def setPreviousVertex(self, previousVertex):
        self._previousVertex = previousVertex

    def getCurrentCorridor(self):
        return self._currentCorridor

    def setCurrentCorridor(self, currentCorridor):
        self._currentCorridor = currentCorridor

    def getCorridorStartTime(self):
        return self._corridorStartTime

    def setCorridorStartTime(self, corridorStartTime):
        self._corridorStartTime = corridorStartTime

    def getCorridorDuration(self):
        return self._corridorDuration

    def setCorridorDuration(self, corridorDuration):
        self._corridorDuration = corridorDuration

    def getRoute(self):
        return self._route

    def setRoute(self, route):
        self._route = route
        
    def getAliveCount(self):
            count = 0
            for machine in self._machines:
                if machine.getResistance() > 0:
                    count += 1
            return count

    # All live machines share one position, so an in-range artillery shot reaches all of them.
    def receiveAttack(self, soldier):
        damage = soldier.getDamage()
        if soldier.getKind() == "artillery":
            reward = 0
            for machine in self._machines:
                reward += machine.takeDamage(damage)
            return reward

        target = None
        for machine in self._machines:
            if machine.getResistance() > 0:
                if target is None or (machine.getResistance(), machine.getMachineId()) < (
                        target.getResistance(), target.getMachineId()):
                    target = machine

        if target is None:
            return 0
        return target.takeDamage(damage)
