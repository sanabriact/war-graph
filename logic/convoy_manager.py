from math import dist


# Movement of the enemy convoy over the maze graph Gm (section 6 of the statement). It never imports pygame.
# Reactive navigation, case 1 of the match loop: at every intersection the weight of every corridor is
# computed again with the soldiers that are in towers,
#   D(q) = sum of damage * frequency of the soldiers whose effective range Ref reaches the point q,
#   P(e) = average of D(q) at the start, middle and end of e, multiplied by t(e) = length / velocity,
#   w(e) = t(e) + alpha * P(e),
# the best route to the exit is searched with Dijkstra and the convoy enters the first corridor of
# that route. Every corridor ends with a "convoyEdgeEnd" event at start + t(e), so the convoy never
# changes direction inside a corridor. Going back to the previous vertex is only allowed when no
# other first move reaches the exit. When a live machine reaches the exit, exitReached is True.
# Every decision also schedules a "convoyRouteChosen" event with the planned crossings of the route.
class ConvoyManager:
    def __init__(self, mazeGraph, elevatedGraph, towers, convoy, eventManager, settings, exitLabel):
        self._mazeGraph = mazeGraph              # Gm, where the convoy moves
        self._elevatedGraph = elevatedGraph      # Ge, only to read the coordinates of the towers
        self._towers = towers                    # list of Tower; their soldiers are the active defences
        self._convoy = convoy                    # models.convoy.convoy.Convoy
        self._eventManager = eventManager        # "convoyEdgeEnd" and "convoyRouteChosen" events
        self._settings = settings                # alpha, the time penalty per unit of estimated damage
        self._exitLabel = exitLabel              # label of the OUT vertex of Gm
        self._exitReached = False                # True when a live machine reaches the exit
        self._exitTime = None                    # logical time when it reached the exit
        self._lastDecision = ""                  # why the convoy chose its last corridor, shown by the UI
        self._nextAttackTimes = {}               # soldier -> earliest logical time of its next attack
        self._shots = []                         # attacks of the last shotMemory seconds, for the UI animations
        self._shotMemory = 2.0                   # seconds an attack is kept in shots
        self._lastAttack = ""                    # what the last combat update did, shown by the UI

    def getMazeGraph(self):
        return self._mazeGraph

    def setMazeGraph(self, mazeGraph):
        self._mazeGraph = mazeGraph

    def getElevatedGraph(self):
        return self._elevatedGraph

    def setElevatedGraph(self, elevatedGraph):
        self._elevatedGraph = elevatedGraph

    def getTowers(self):
        return self._towers

    def setTowers(self, towers):
        self._towers = towers

    def getConvoy(self):
        return self._convoy

    def setConvoy(self, convoy):
        self._convoy = convoy

    def getEventManager(self):
        return self._eventManager

    def setEventManager(self, eventManager):
        self._eventManager = eventManager

    def getSettings(self):
        return self._settings

    def setSettings(self, settings):
        self._settings = settings

    def getExitLabel(self):
        return self._exitLabel

    def setExitLabel(self, exitLabel):
        self._exitLabel = exitLabel

    def getExitReached(self):
        return self._exitReached

    def setExitReached(self, exitReached):
        self._exitReached = exitReached

    def getExitTime(self):
        return self._exitTime

    def setExitTime(self, exitTime):
        self._exitTime = exitTime

    def getLastDecision(self):
        return self._lastDecision

    def setLastDecision(self, lastDecision):
        self._lastDecision = lastDecision

    def getNextAttackTimes(self):
        return self._nextAttackTimes

    def setNextAttackTimes(self, nextAttackTimes):
        self._nextAttackTimes = nextAttackTimes

    def getShots(self):
        return self._shots

    def setShots(self, shots):
        self._shots = shots

    def getShotMemory(self):
        return self._shotMemory

    def setShotMemory(self, shotMemory):
        self._shotMemory = shotMemory

    def getLastAttack(self):
        return self._lastAttack

    def setLastAttack(self, lastAttack):
        self._lastAttack = lastAttack

    # First decision of the match: the convoy is at the entry of the maze.
    def start(self, startTime):
        self._chooseNextCorridor(startTime)

    # Dispatch an event to its handler with the scheduled time of the event, as DeploymentManager does.
    def handleEvent(self, event):
        eventHandlers = {
            "convoyEdgeEnd": self._onCorridorEnd,
        }
        handler = eventHandlers.get(event.getEventType())
        if handler is not None:
            handler(event.getData(), event.getTime())

    # The convoy finished crossing edge at eventTime: it is now at the other endpoint.
    def _onCorridorEnd(self, edge, eventTime):
        convoy = self._convoy
        currentLabel = convoy.getCurrentVertex().getLabel()
        nextLabel = edge.getOtherLabel(currentLabel)

        # Update the state of the convoy
        convoy.setPreviousVertex(convoy.getCurrentVertex())
        convoy.setCurrentVertex(self._mazeGraph.getVertexes()[nextLabel])
        convoy.setCurrentCorridor(None)
        convoy.setCorridorStartTime(eventTime)
        convoy.setCorridorDuration(0)

        if nextLabel == self._exitLabel:
            self._onExitReached(eventTime)
            return

        self._chooseNextCorridor(eventTime)

    # The match is lost when at least one live machine reaches the exit (section 11).
    def _onExitReached(self, eventTime):
        self._convoy.setRoute([self._exitLabel])
        if self._convoy.getAliveCount() > 0:
            self._exitReached = True
            self._exitTime = eventTime
            self._lastDecision = "El convoy llegó a la salida " + self._exitLabel + "."

    # Recompute every weight, search the best route from the current vertex to the exit and enter
    # its first corridor (section 6). If that route goes back to the previous vertex, the best route
    # whose first move is different is used instead; going back is allowed only when there is none.
    def _chooseNextCorridor(self, startTime):
        self._updateWeights()
        currentLabel = self._convoy.getCurrentVertex().getLabel()

        distances, route = self._mazeGraph.dijkstra(currentLabel, self._exitLabel, weightKey="convoyWeight")
        if not route:
            self._lastDecision = "El convoy no tiene ruta hacia la salida."
            return

        previousLabel = None
        if self._convoy.getPreviousVertex() is not None:
            previousLabel = self._convoy.getPreviousVertex().getLabel()

        avoidedLabel = None
        if route[1] == previousLabel:
            alternativeDistances, alternativeRoute = self._routeWithoutGoingBack(currentLabel, previousLabel)
            if alternativeRoute:
                distances = alternativeDistances
                route = alternativeRoute
                avoidedLabel = previousLabel

        # With parallel corridors, the one of least weight is the one the route goes through
        edge = self._mazeGraph.getLightestEdgeBetween(route[0], route[1], "convoyWeight")
        self._convoy.setRoute(route)
        self._lastDecision = self._describeDecision(route, distances[self._exitLabel][1], avoidedLabel)
        self._scheduleCorridor(edge, startTime)

        # DeploymentManager reads the planned route to send idle soldiers ahead of the convoy.
        # Same time and priority as the arrival, so it runs right after the decision.
        self._eventManager.schedule(
            time=startTime,
            priority=3,
            eventType="convoyRouteChosen",
            data=self._routeSchedule(route, startTime),
        )

    # Planned crossings of route from startTime as simple data: [startPoint, endPoint, startTime,
    # endTime] of every corridor, with the corridor of least weight between each pair of vertexes.
    # Later decisions may change the route, so it is only a forecast.
    def _routeSchedule(self, route, startTime):
        vertexes = self._mazeGraph.getVertexes()
        schedule = []
        corridorStart = startTime

        for index in range(len(route) - 1):
            edge = self._mazeGraph.getLightestEdgeBetween(route[index], route[index + 1], "convoyWeight")
            corridorEnd = corridorStart + self._travelTime(edge)
            startPoint = vertexes[route[index]].getCoordinates()
            endPoint = vertexes[route[index + 1]].getCoordinates()

            schedule.append([
                [startPoint[0], startPoint[1]],
                [endPoint[0], endPoint[1]],
                corridorStart,
                corridorEnd,
            ])
            corridorStart = corridorEnd
        return schedule

    # Best route from currentLabel to the exit whose first move does not go to previousLabel:
    # Dijkstra with the corridors between both vertexes unavailable for a moment. A Dijkstra route
    # never repeats a vertex, so it cannot use them later either. Their availability is restored
    # before returning. Return (distances, route), with an empty route when there is none.
    def _routeWithoutGoingBack(self, currentLabel, previousLabel):
        backCorridors = self._mazeGraph.getEdgesBetween(currentLabel, previousLabel)
        availability = []
        for corridor in backCorridors:
            availability.append(corridor.getAvailable())
            corridor.setAvailable(False)

        try:
            return self._mazeGraph.dijkstra(currentLabel, self._exitLabel, weightKey="convoyWeight")
        finally:
            for index in range(len(backCorridors)):
                backCorridors[index].setAvailable(availability[index])

    # w(e) = t(e) + alpha * P(e) of every corridor, with the soldiers that are in towers now.
    def _updateWeights(self):
        alpha = self._settings.getAlpha()
        vertexes = self._mazeGraph.getVertexes()

        for edge in self._mazeGraph.getEdges():
            firstLabel, secondLabel = edge.getLabels()
            startPoint = vertexes[firstLabel].getCoordinates()
            endPoint = vertexes[secondLabel].getCoordinates()
            middlePoint = self._mazeGraph.getEdgeMidpoint(edge)

            # Average damage rate of the three points, times the time spent in the corridor
            totalRate = self._damageRate(startPoint) + self._damageRate(middlePoint) + self._damageRate(endPoint)
            travelTime = self._travelTime(edge)
            danger = (totalRate / 3) * travelTime

            edge.setDanger(danger)
            edge.setConvoyWeight(travelTime + alpha * danger)

    # D(q): damage per second of the soldiers whose Ref reaches point. Soldiers on their way
    # have no Ref, so they do not count. An artillery soldier counts once, as the statement says.
    def _damageRate(self, point):
        rate = 0
        for tower, slot, soldier in self._soldiersInRange(point):
            rate += soldier.getDamage() * soldier.getFrequency()
        return rate

    # (tower, slot, soldier) of every soldier in a tower whose effective range Ref reaches point.
    # slot is the position of the soldier in its tower, so the UI knows which one fired.
    def _soldiersInRange(self, point):
        elevatedVertexes = self._elevatedGraph.getVertexes()
        inRange = []

        for tower in self._towers:
            towerCoordinates = elevatedVertexes[tower.getVertexLabel()].getCoordinates()
            distance = dist(towerCoordinates, point)
            soldiers = tower.getSoldiers()
            for slot in range(len(soldiers)):
                effectiveRange = soldiers[slot].getEffectiveRange()
                if effectiveRange is not None and distance <= effectiveRange:
                    inRange.append((tower, slot, soldiers[slot]))

        return inRange

    # Combat update at eventTime (section 5). Every soldier in a tower whose Ref reaches the convoy
    # attacks when its time between attacks (1 / frequency) has passed. A soldier is ready on the
    # first combat update after reaching its tower, and being out of range does not spend an attack.
    # Every attack is kept in shots for the UI. Return the reward of the machines destroyed.
    def resolveAttacks(self, eventTime):
        position = self.getConvoyPosition(eventTime)
        reward = 0
        tickText = ""
        tickDestroyed = False

        for tower, slot, soldier in self._soldiersInRange(position):
            targets = []
            if eventTime >= self._nextAttackTimes.get(soldier, 0):
                targets = self._convoy.getTargets(soldier)

            if targets:
                # The UI keeps showing this state until the animation of the attack reaches the convoy
                formationBefore = self._formationHealth()
                shotReward = self._convoy.receiveAttack(soldier)
                reward += shotReward
                self._nextAttackTimes[soldier] = round(eventTime + 1 / soldier.getFrequency(), 10)

                shot = self._recordShot(eventTime, tower, slot, soldier, position, targets, shotReward,
                                        formationBefore)

                # The panel shows the last attack of the tick, preferring one that destroyed a machine
                if shot["destroyed"] or not tickDestroyed:
                    tickText = self._describeShot(shot, targets)
                if shot["destroyed"]:
                    tickDestroyed = True

        if tickText:
            self._lastAttack = tickText
        self._forgetOldShots(eventTime)
        return reward

    # Keep one attack for the UI: simple data only (labels, kinds and map coordinates).
    # formationBefore: _formationHealth of the convoy just before this attack.
    def _recordShot(self, eventTime, tower, slot, soldier, position, targets, shotReward, formationBefore):
        origin = self._elevatedGraph.getVertexes()[tower.getVertexLabel()].getCoordinates()

        # Targets were alive before the attack: the ones at 0 now were destroyed by it
        destroyed = []
        for machine in targets:
            if machine.getResistance() <= 0:
                destroyed.append(machine.getKind())

        shot = {
            "time": eventTime,
            "towerLabel": tower.getVertexLabel(),
            "slot": slot,
            "kind": soldier.getKind(),
            "origin": [origin[0], origin[1]],
            "target": [position[0], position[1]],
            "damage": soldier.getDamage(),
            "hits": len(targets),
            "destroyed": destroyed,
            "reward": shotReward,
            "formationBefore": formationBefore,
        }
        self._shots.append(shot)
        return shot

    # Text for the panel (section 13): who attacked, which machines it reached and what it destroyed.
    def _describeShot(self, shot, targets):
        soldierNames = {"infantry": "Infantería", "sniper": "Francotirador", "artillery": "Artillero"}
        machineNames = {"tank": "Tanque", "truck": "Camión", "robot": "Robot"}
        damageText = "-" + format(shot["damage"], "g") + " HP"

        text = shot["towerLabel"] + ": " + soldierNames[shot["kind"]]
        if shot["kind"] == "artillery" and shot["hits"] == 1:
            text += " alcanza 1 máquina (" + damageText + ")."
        elif shot["kind"] == "artillery":
            text += " alcanza " + str(shot["hits"]) + " máquinas (" + damageText + " c/u)."
        else:
            target = targets[0]
            text += (" dispara a " + machineNames[target.getKind()] + " #" + str(target.getMachineId()) +
                     " (" + damageText + ").")

        destroyedCount = len(shot["destroyed"])
        if destroyedCount == 1:
            text += " Destruye " + machineNames[shot["destroyed"][0]] + ": +" + str(shot["reward"]) + "."
        elif destroyedCount > 1:
            text += " Destruye " + str(destroyedCount) + " máquinas: +" + str(shot["reward"]) + "."
        return text

    # Drop the attacks that are older than shotMemory seconds: their animations are over.
    def _forgetOldShots(self, currentTime):
        recentShots = []
        for shot in self._shots:
            if currentTime - shot["time"] <= self._shotMemory:
                recentShots.append(shot)
        self._shots = recentShots

    # Attacks for drawing at renderTime: a copy of each recent shot with its age in seconds.
    def getRecentShots(self, renderTime):
        recentShots = []
        for shot in self._shots:
            age = renderTime - shot["time"]
            if 0 <= age <= self._shotMemory:
                entry = dict(shot)
                entry["age"] = age
                recentShots.append(entry)
        return recentShots

    # Text for the UI: where the convoy is going and why its route changed (section 13).
    # totalCost: sum of w(e) of the route, the cost Dijkstra gives at the exit.
    def _describeDecision(self, route, totalCost, avoidedLabel):
        currentLabel = route[0]
        # ">" and not an arrow: the fonts of the panel do not have the arrow character
        routeText = " > ".join(route)

        text = "En " + currentLabel + " elige " + routeText + " (costo " + format(totalCost, ".1f") + " s)."
        previousVertex = self._convoy.getPreviousVertex()
        if avoidedLabel is not None:
            text += " Evita regresar a " + avoidedLabel + "."
        elif previousVertex is not None and route[1] == previousVertex.getLabel():
            text += " Regresa porque no hay otra ruta."
        return text

    # Enter edge at startTime and schedule the end of the crossing.
    def _scheduleCorridor(self, edge, startTime):
        duration = self._travelTime(edge)

        self._convoy.setCurrentCorridor(edge)
        self._convoy.setCorridorStartTime(startTime)
        self._convoy.setCorridorDuration(duration)

        # Resolve arrivals after troop movements and combat updates at the same logical instant.
        self._eventManager.schedule(
            time=round(startTime + duration, 10),
            priority=3,
            eventType="convoyEdgeEnd",
            data=edge,
        )

    # Position of the convoy for drawing, interpolated along its corridor at renderTime.
    def getConvoyPosition(self, renderTime):
        convoy = self._convoy
        currentLabel = convoy.getCurrentVertex().getLabel()
        edge = convoy.getCurrentCorridor()
        if edge is None:
            startPoint = convoy.getCurrentVertex().getCoordinates()
            return [startPoint[0], startPoint[1]]

        progress = 1.0
        if convoy.getCorridorDuration() > 0:
            progress = (renderTime - convoy.getCorridorStartTime()) / convoy.getCorridorDuration()

        nextLabel = edge.getOtherLabel(currentLabel)
        return self._mazeGraph.getPointBetween(currentLabel, nextLabel, progress)

    # Simple data for drawing the formation: _formationHealth plus whether it moves to the left
    # (the sprites face that way).
    def getFormation(self):
        formation = self._formationHealth()

        # Direction of the current corridor; at a vertex, the direction of the last one
        currentVertex = self._convoy.getCurrentVertex()
        edge = self._convoy.getCurrentCorridor()
        facingLeft = False
        if edge is not None:
            nextLabel = edge.getOtherLabel(currentVertex.getLabel())
            nextX = self._mazeGraph.getVertexes()[nextLabel].getCoordinates()[0]
            facingLeft = nextX < currentVertex.getCoordinates()[0]
        elif self._convoy.getPreviousVertex() is not None:
            previousX = self._convoy.getPreviousVertex().getCoordinates()[0]
            facingLeft = currentVertex.getCoordinates()[0] < previousX

        formation["facingLeft"] = facingLeft
        return formation

    # Health of the convoy as simple data: live machines of each kind, their current resistance and
    # the maximum resistance of every machine of that kind (destroyed ones included), plus the same
    # totals for the whole convoy.
    def _formationHealth(self):
        counts = {"tank": 0, "truck": 0, "robot": 0}
        kindResistance = {"tank": 0, "truck": 0, "robot": 0}
        kindMaxResistance = {"tank": 0, "truck": 0, "robot": 0}
        resistance = 0
        maxResistance = 0

        for machine in self._convoy.getMachines():
            kind = machine.getKind()
            kindMaxResistance[kind] += machine.getMaxResistance()
            maxResistance += machine.getMaxResistance()

        for machine in self._convoy.getAliveMachines():
            kind = machine.getKind()
            counts[kind] += 1
            kindResistance[kind] += machine.getResistance()
            resistance += machine.getResistance()

        return {
            "counts": counts,
            "kindResistance": kindResistance,
            "kindMaxResistance": kindMaxResistance,
            "resistance": resistance,
            "maxResistance": maxResistance,
        }

    # Coordinates of the remaining route for drawing: the convoy position, then the next vertexes.
    def getRouteCoordinates(self, renderTime):
        coordinates = [self.getConvoyPosition(renderTime)]
        vertexes = self._mazeGraph.getVertexes()
        route = self._convoy.getRoute()

        for index in range(1, len(route)):
            point = vertexes[route[index]].getCoordinates()
            coordinates.append([point[0], point[1]])
        return coordinates

    # t(e) = length / velocity, in seconds.
    def _travelTime(self, edge):
        return edge.getLength() / edge.getVelocity()
