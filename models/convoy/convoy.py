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

    # Number of machines that still have resistance.
    def getAliveCount(self):
        count = 0
        for machine in self._machines:
            if machine.getResistance() > 0:
                count += 1
        return count

    # Target of an infantry or sniper shot (section 5): the live machine with the lowest current
    # resistance, ties by id. None when every machine is destroyed.
    def chooseTarget(self):
        target = None
        for machine in self._machines:
            if machine.getResistance() > 0:
                if target is None:
                    target = machine
                elif machine.getResistance() < target.getResistance():
                    target = machine
                elif (machine.getResistance() == target.getResistance()
                        and machine.getMachineId() < target.getMachineId()):
                    target = machine
        return target

    # Machines that an attack of soldier reaches: every live machine for an artillery soldier
    # (they all share one position), otherwise the target of chooseTarget. [] when none is alive.
    def getTargets(self, soldier):
        targets = []
        if soldier.getKind() == "artillery":
            for machine in self._machines:
                if machine.getResistance() > 0:
                    targets.append(machine)
            return targets

        target = self.chooseTarget()
        if target is not None:
            targets.append(target)
        return targets

    # Apply the attack of soldier to its targets. Return the reward of the machines it destroyed.
    def receiveAttack(self, soldier):
        damage = soldier.getDamage()
        reward = 0
        for machine in self.getTargets(soldier):
            reward += machine.takeDamage(damage)
        return reward
