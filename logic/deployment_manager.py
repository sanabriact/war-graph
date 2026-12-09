from math import dist, sqrt

from logic.trip import Trip


# Ground transport orders of the deployment (sections 7 and 8 of the statement). It never imports pygame.
# A trip moves edge by edge through the whole elevated graph: at every vertex the route to the
# tower is computed again with Dijkstra, so fallen bridges are avoided. Every motorcycle that
# finishes crossing a bridge lowers its resistance by 1; at 0 the bridge falls and is rebuilt tp
# seconds later. Trips without a route wait at their vertex and retry when a bridge is rebuilt.
# Helicopter (section 9): a single helicopter flies in a straight line from the base, drops at
# each tower as many soldiers as fit there, takes the rest to the nearest tower with free places
# and goes back to the base. It does not use bridges. Its cost is reserved when the flight is
# ordered and charged when it is back at the base.
# Reassignment: every time the convoy chooses its route ("convoyRouteChosen"), each tower whose
# idle soldiers no longer reach that route sends at most one motorcycle ahead of the convoy.
class DeploymentManager:
    def __init__(self, elevatedGraph, towers, resourceManager, eventManager, clock, settings, baseLabel, helicopter,
                 byFoot, motorcycle):
        self._elevatedGraph = elevatedGraph      # Ge, the soldiers travel over all of it
        self._towers = towers                    # list of Tower
        self._resourceManager = resourceManager  # inventory of the soldiers waiting at the base
        self._eventManager = eventManager        # "tripEdgeEnd", "bridgeRebuilt" and "flightLegEnd" events
        self._clock = clock
        self._settings = settings                # tp, time to rebuild a bridge
        self._baseLabel = baseLabel              # every ground trip starts at the base
        self._trips = []                         # Trip list, in the order they were ordered
        self._errorMessage = ""                  # why the last order failed, "" if it did not
        self._helicopter = helicopter            # models.transport.helicopter.Helicopter (cost, remainingUses)
        self._byFoot = byFoot                    # models.transport.by_foot.ByFoot, capacity of a trip on foot
        self._motorcycle = motorcycle            # models.transport.motorcycle.Motorcycle, capacity of a motorcycle

    def getElevatedGraph(self):
        return self._elevatedGraph

    def setElevatedGraph(self, elevatedGraph):
        self._elevatedGraph = elevatedGraph

    def getTowers(self):
        return self._towers

    def setTowers(self, towers):
        self._towers = towers

    def getResourceManager(self):
        return self._resourceManager

    def setResourceManager(self, resourceManager):
        self._resourceManager = resourceManager

    def getEventManager(self):
        return self._eventManager

    def setEventManager(self, eventManager):
        self._eventManager = eventManager

    def getClock(self):
        return self._clock

    def setClock(self, clock):
        self._clock = clock

    def getSettings(self):
        return self._settings

    def setSettings(self, settings):
        self._settings = settings

    def getBaseLabel(self):
        return self._baseLabel

    def setBaseLabel(self, baseLabel):
        self._baseLabel = baseLabel

    def getTrips(self):
        return self._trips

    def setTrips(self, trips):
        self._trips = trips

    def getHelicopter(self):
        return self._helicopter

    def setHelicopter(self, helicopter):
        self._helicopter = helicopter

    def getByFoot(self):
        return self._byFoot

    def setByFoot(self, byFoot):
        self._byFoot = byFoot

    def getMotorcycle(self):
        return self._motorcycle

    def setMotorcycle(self, motorcycle):
        self._motorcycle = motorcycle

    def getErrorMessage(self):
        return self._errorMessage

    def setErrorMessage(self, errorMessage):
        self._errorMessage = errorMessage

    # Order a trip from the base to towerLabel. transport: "feet" (1 soldier), "motorcycle"
    # (1 or 2 soldiers on the same motorcycle) or "helicopter" (1 to 4 soldiers, see _orderFlight).
    # All or nothing: return True and reserve the places of the towers, or False with errorMessage
    # and nothing changed.
    def orderTransport(self, inventoryIndexes, towerLabel, transport):
        if self._resourceManager is None:
            self._errorMessage = "No hay un inventario disponible para ordenar traslados."
            return False

        if not isinstance(inventoryIndexes, list) or not inventoryIndexes:
            self._errorMessage = "Selecciona los soldados que deseas trasladar."
            return False

        if transport not in ("feet", "motorcycle", "helicopter"):
            self._errorMessage = "El transporte debe ser a pie, en motocicleta o en helicóptero."
            return False

        # Capacity of each transport comes from its model: 1 on foot, 2 by motorcycle, 4 by helicopter
        if transport == "feet" and len(inventoryIndexes) > self._byFoot.getCapacity():
            self._errorMessage = ("A pie se traslada " + str(self._byFoot.getCapacity()) +
                                  " soldado por operación.")
            return False

        if transport == "motorcycle" and len(inventoryIndexes) > self._motorcycle.getCapacity():
            self._errorMessage = ("Una motocicleta puede trasladar hasta " +
                                  str(self._motorcycle.getCapacity()) + " soldados.")
            return False

        if transport == "helicopter" and len(inventoryIndexes) > self._helicopter.getCapacity():
            self._errorMessage = ("El helicóptero puede trasladar hasta " +
                                  str(self._helicopter.getCapacity()) + " soldados.")
            return False

        inventory = self._resourceManager.getInventory()
        selectedIndexes = set()
        selectedSoldiers = []
        for index in inventoryIndexes:
            if type(index) is not int or index < 0 or index >= len(inventory):
                self._errorMessage = "La selección contiene una posición de inventario inválida."
                return False
            if index in selectedIndexes:
                self._errorMessage = "No se puede seleccionar dos veces al mismo soldado."
                return False
            selectedIndexes.add(index)
            selectedSoldiers.append(inventory[index])

        tower = self.findTower(towerLabel)
        if tower is None:
            self._errorMessage = "Selecciona una torre válida en el mapa."
            return False

        if transport == "helicopter":
            return self._orderFlight(selectedIndexes, selectedSoldiers, tower)

        if tower.getFreeSlots() < len(selectedSoldiers):
            self._errorMessage = "La torre no tiene cupo suficiente para esos soldados."
            return False

        route = self._findRoute(self._baseLabel, towerLabel, transport)
        if not route:
            self._errorMessage = "No existe una ruta disponible hasta esa torre."
            return False

        self._removeFromInventory(selectedIndexes)
        reservationQueue = tower.getReservationQueue()
        for soldier in selectedSoldiers:
            reservationQueue.queue(soldier)

        trip = Trip(
            soldiers=selectedSoldiers,
            transport=transport,
            towerLabel=towerLabel,
            currentLabel=self._baseLabel,
        )
        self._trips.append(trip)
        # The route was already searched to validate the order
        self._followRoute(trip, route, self._clock.getCurrentTime())
        self._errorMessage = ""
        return True

    # Move soldiers already occupying one tower to another using the ground-trip flow.
    def moveSoldiers(self, soldiers, originLabel, destinationLabel, transport):
        if not isinstance(soldiers, list) or not soldiers:
            self._errorMessage = "Selecciona soldados de una torre para trasladarlos."
            return False
        if originLabel == destinationLabel:
            self._errorMessage = "Elige una torre destino diferente a la de origen."
            return False

        origin = self.findTower(originLabel)
        destination = self.findTower(destinationLabel)
        if origin is None or destination is None:
            self._errorMessage = "El origen y el destino deben ser torres existentes."
            return False

        selected = set()
        for soldier in soldiers:
            if soldier in selected or soldier not in origin.getSoldiers():
                self._errorMessage = "La selección contiene soldados que no ocupan la torre de origen."
                return False
            if self.isSoldierTravelling(soldier):
                self._errorMessage = "Un soldado seleccionado ya está en tránsito."
                return False
            selected.add(soldier)

        if transport not in ("feet", "motorcycle"):
            self._errorMessage = "El traslado entre torres debe ser a pie o en motocicleta."
            return False
        capacity = self._byFoot.getCapacity()
        if transport == "motorcycle":
            capacity = self._motorcycle.getCapacity()
        if len(soldiers) > capacity:
            self._errorMessage = "La selección supera la capacidad del transporte elegido."
            return False
        if destination.getFreeSlots() < len(soldiers):
            self._errorMessage = "La torre destino no tiene cupo suficiente, contando sus reservas."
            return False

        route = self._findRoute(originLabel, destinationLabel, transport)
        if not route:
            self._errorMessage = "No existe una ruta disponible hasta la torre destino."
            return False

        originSoldiers = origin.getSoldiers()
        for soldier in soldiers:
            originSoldiers.remove(soldier)
            destination.getReservationQueue().queue(soldier)

        trip = Trip(soldiers=list(soldiers), transport=transport, towerLabel=destinationLabel,
                    currentLabel=originLabel)
        self._trips.append(trip)
        self._followRoute(trip, route, self._clock.getCurrentTime())
        self._errorMessage = ""
        return True

    # True when a soldier belongs to any active trip.
    def isSoldierTravelling(self, soldier):
        for trip in self._trips:
            if trip.getState() != "arrived" and soldier in trip.getSoldiers():
                return True
        return False

    # Helicopter flight with the selected soldiers to tower (already validated by orderTransport).
    # Checks: helicopter on the ground, uses left, money for the flight and free places: the
    # destination keeps as many as fit and the rest go to the nearest towers with free places.
    def _orderFlight(self, selectedIndexes, selectedSoldiers, tower):
        if self.isHelicopterBusy():
            self._errorMessage = "El helicóptero está en vuelo.Espera a que vuelva a la base."
            return False

        if self._helicopter.getRemainingUses() <= 0:
            self._errorMessage = "El helicóptero ya no tiene vuelos disponibles."
            return False

        if tower.getFreeSlots() <= 0:
            self._errorMessage = "La torre no tiene cupo para más soldados."
            return False

        stops = self._planFlightStops(tower, selectedSoldiers)
        if not stops:
            self._errorMessage = "Las torres no tienen cupo suficiente para esos soldados."
            return False

        if not self._resourceManager.reserve(self._helicopter.getCost()):
            self._errorMessage = self._resourceManager.getErrorMessage()
            return False

        # From here nothing can fail: take the soldiers and reserve the places of every stop
        self._helicopter.setRemainingUses(self._helicopter.getRemainingUses() - 1)
        self._removeFromInventory(selectedIndexes)
        for towerLabel, soldiers in stops:
            reservationQueue = self.findTower(towerLabel).getReservationQueue()
            for soldier in soldiers:
                reservationQueue.queue(soldier)

        trip = Trip(
            soldiers=list(selectedSoldiers),
            transport="helicopter",
            towerLabel=tower.getVertexLabel(),
            currentLabel=self._baseLabel,
        )
        trip.setStops(stops)
        self._trips.append(trip)
        self._startFlightLeg(trip, stops[0][0], self._clock.getCurrentTime())
        self._errorMessage = ""
        return True

    # Split soldiers into stops [towerLabel, soldiers]: first the destination tower, then the
    # tower with free places nearest (straight line) to the previous stop, ties by label.
    # Return [] if the towers do not have places for all of them. Nothing is changed here.
    def _planFlightStops(self, tower, soldiers):
        vertexes = self._elevatedGraph.getVertexes()
        stops = []
        visited = set()
        pending = list(soldiers)
        current = tower

        while current is not None and pending:
            take = min(current.getFreeSlots(), len(pending))
            if take > 0:
                stops.append([current.getVertexLabel(), pending[:take]])
                pending = pending[take:]
            visited.add(current.getVertexLabel())

            # Nearest tower not visited yet that still has free places
            origin = vertexes[current.getVertexLabel()].getCoordinates()
            nearest = None
            nearestDistance = 0
            for candidate in self._towers:
                label = candidate.getVertexLabel()
                if label not in visited and candidate.getFreeSlots() > 0:
                    distance = dist(origin, vertexes[label].getCoordinates())
                    closer = nearest is None or distance < nearestDistance
                    tie = nearest is not None and distance == nearestDistance and label < nearest.getVertexLabel()
                    if closer or tie:
                        nearest = candidate
                        nearestDistance = distance
            current = nearest

        if pending:
            return []
        return stops

    # True while the helicopter is flying, including the way back to the base.
    def isHelicopterBusy(self):
        for trip in self._trips:
            if trip.getTransport() == "helicopter" and trip.getState() != "arrived":
                return True
        return False

    # True while a trip that still carries soldiers has not arrived.
    def hasSoldiersTravelling(self):
        for trip in self._trips:
            if trip.getState() != "arrived" and trip.getSoldiers():
                return True
        return False

    # Fly in a straight line from the current vertex of trip to targetLabel, starting at startTime.
    def _startFlightLeg(self, trip, targetLabel, startTime):
        vertexes = self._elevatedGraph.getVertexes()
        origin = vertexes[trip.getCurrentLabel()].getCoordinates()
        target = vertexes[targetLabel].getCoordinates()
        duration = dist(origin, target) / self._helicopter.getVelocity()

        trip.setNextLabel(targetLabel)
        trip.setEdgeStartTime(startTime)
        trip.setEdgeDuration(duration)
        trip.setState("moving")
        self._eventManager.schedule(
            time=startTime + duration,
            priority=1,
            eventType="flightLegEnd",
            data=trip,
        )

    # The helicopter reached the end of a leg: drop the soldiers of that stop and fly to the
    # next one, or back to the base. Back at the base, the reserved money is charged.
    def _onFlightLegEnd(self, trip, eventTime):
        if trip.getState() != "moving":
            return

        trip.setCurrentLabel(trip.getNextLabel())
        trip.setNextLabel(None)

        stops = trip.getStops()
        if stops and stops[0][0] == trip.getCurrentLabel():
            towerLabel, soldiers = stops.pop(0)
            self._placeSoldiers(towerLabel, soldiers)

            onBoard = []
            for soldier in trip.getSoldiers():
                if soldier not in soldiers:
                    onBoard.append(soldier)
            trip.setSoldiers(onBoard)

        if stops:
            self._startFlightLeg(trip, stops[0][0], eventTime)
        elif trip.getCurrentLabel() != self._baseLabel:
            self._startFlightLeg(trip, self._baseLabel, eventTime)
        else:
            self._resourceManager.chargeReserved(self._helicopter.getCost())
            trip.setState("arrived")

    # Take the soldiers at selectedIndexes out of the inventory, keeping the order of the rest.
    def _removeFromInventory(self, selectedIndexes):
        inventory = self._resourceManager.getInventory()
        remainingInventory = []
        for index in range(len(inventory)):
            if index not in selectedIndexes:
                remainingInventory.append(inventory[index])

        self._resourceManager.setInventory(remainingInventory)

    # Dispatch an event to its handler. Handlers receive the scheduled time of the event, not the
    # time of the clock tick that popped it, so the result does not depend on fixedStep.
    def handleEvent(self, event):
        eventHandlers = {
            "tripEdgeEnd": self._onEdgeEnd,
            "bridgeRebuilt": self._onBridgeRebuilt,
            "flightLegEnd": self._onFlightLegEnd,
            "convoyRouteChosen": self._onConvoyRouteChosen,
        }
        handler = eventHandlers.get(event.getEventType())
        if handler is not None:
            handler(event.getData(), event.getTime())

    # Labels of the shortest route from startLabel to towerLabel with transport, or [] without one.
    def _findRoute(self, startLabel, towerLabel, transport):
        try:
            _, route = self._elevatedGraph.dijkstra(startLabel, towerLabel, weightKey=transport)
        except (KeyError, ValueError):
            route = []
        return route

    # From the current vertex of trip, enter the first edge of the shortest route to its tower,
    # starting at startTime. Without a route the trip waits at its vertex.
    def _startNextEdge(self, trip, startTime):
        if trip.getState() == "arrived":
            return

        route = self._findRoute(trip.getCurrentLabel(), trip.getTowerLabel(), trip.getTransport())
        self._followRoute(trip, route, startTime)

    # Enter at startTime the first edge of route (labels from the current vertex of trip to its tower).
    # An empty route makes the trip wait; a route of one label means it is already at its tower.
    def _followRoute(self, trip, route, startTime):
        if not route:
            trip.setCurrentEdge(None)
            trip.setNextLabel(None)
            trip.setState("waiting")
            return

        if len(route) == 1:
            self._arrive(trip)
            return

        # With parallel bridges, the fastest available one for this transport
        nextLabel = route[1]
        nextEdge = self._elevatedGraph.getLightestEdgeBetween(trip.getCurrentLabel(), nextLabel, trip.getTransport())
        if nextEdge is None:
            trip.setCurrentEdge(None)
            trip.setNextLabel(None)
            trip.setState("waiting")
            return

        edgeDuration = nextEdge.getTimes()[trip.getTransport()]

        trip.setCurrentEdge(nextEdge)
        trip.setNextLabel(nextLabel)
        trip.setEdgeStartTime(startTime)
        trip.setEdgeDuration(edgeDuration)
        trip.setState("moving")
        self._eventManager.schedule(
            time=startTime + edgeDuration,
            priority=1,
            eventType="tripEdgeEnd",
            data=trip,
        )

    # The trip reached the other endpoint of its edge at eventTime.
    def _onEdgeEnd(self, trip, eventTime):
        if trip.getState() != "moving" or trip.getCurrentEdge() is None:
            return

        # Edge availability is checked when entering a bridge, so active crossings finish.
        edge = trip.getCurrentEdge()
        nextLabel = trip.getNextLabel()
        if trip.getTransport() == "motorcycle":
            self._wearBridge(edge, eventTime)

        trip.setCurrentLabel(nextLabel)
        trip.setCurrentEdge(None)
        trip.setNextLabel(None)
        if nextLabel == trip.getTowerLabel():
            self._arrive(trip)
        else:
            self._startNextEdge(trip, eventTime)

    # The bridge is back with its original resistance; waiting trips try again.
    def _onBridgeRebuilt(self, edge, eventTime):
        if edge.getType() != "bridge":
            return
        maxResistance = edge.getMaxResistance()
        if type(maxResistance) is not int or maxResistance <= 0:
            return
        edge.setResistance(edge.getMaxResistance())
        edge.setAvailable(True)

        # Trips are appended in the order they were ordered, so this retries waiting trips deterministically.
        for trip in self._trips:
            if trip.getState() == "waiting":
                self._startNextEdge(trip, eventTime)

    # A motorcycle finished crossing the bridge at eventTime.
    def _wearBridge(self, edge, eventTime):
        if edge.getType() != "bridge":
            return

        resistance = edge.getResistance() - 1
        if resistance < 0:
            resistance = 0
        edge.setResistance(resistance)
        if resistance <= 0 and edge.getAvailable():
            edge.setAvailable(False)
            # A bridge rebuild event runs before trip arrivals at the same logical time.
            rebuildTime = eventTime + self._settings.getTp()
            self._eventManager.schedule(
                time=rebuildTime,
                priority=0,
                eventType="bridgeRebuilt",
                data=edge,
            )

    # A ground trip reached its tower.
    def _arrive(self, trip):
        self._placeSoldiers(trip.getTowerLabel(), trip.getSoldiers())
        trip.setCurrentLabel(trip.getTowerLabel())
        trip.setCurrentEdge(None)
        trip.setNextLabel(None)
        trip.setState("arrived")

    # The soldiers leave the reservations of the tower at towerLabel and occupy it.
    # reservationQueue is FIFO but trips may arrive in another order, so it is rebuilt without them.
    def _placeSoldiers(self, towerLabel, soldiers):
        tower = self.findTower(towerLabel)
        if tower is None:
            return

        reservationQueue = tower.getReservationQueue()
        for _ in range(reservationQueue.size()):
            soldier = reservationQueue.dequeue()
            if soldier not in soldiers:
                reservationQueue.queue(soldier)

        for soldier in soldiers:
            soldier.setEffectiveRange(self._effectiveRange(soldier, tower))
            tower.getSoldiers().append(soldier)

    # Ref follows the agreed rule: Ref = Rbase * (1 + beta * z).
    def _effectiveRange(self, soldier, tower):
        return soldier.getRange() * (1 + self._settings.getBeta() * tower.getHeight())

    # The convoy chose its route at eventTime. schedule: [startPoint, endPoint, startTime, endTime]
    # of every planned corridor up to the exit. An idle soldier cannot reach the rest of that route
    # from its tower. Towers whose best idle soldier has the longest Ref choose first, because they
    # compete for the free places of the destinations; ties by label.
    def _onConvoyRouteChosen(self, schedule, eventTime):
        origins = []
        for tower in sorted(self._towers, key=lambda tower: tower.getVertexLabel()):
            idleSoldiers = []
            for soldier in tower.getSoldiers():
                if self._expectedDamage(soldier, tower, eventTime, schedule) == 0:
                    idleSoldiers.append(soldier)

            if idleSoldiers:
                # Python sorts are stable, so soldiers with the same Ref keep their slot order
                idleSoldiers.sort(key=lambda soldier: soldier.getEffectiveRange(), reverse=True)
                origins.append([tower, idleSoldiers])

        origins.sort(key=lambda origin: origin[1][0].getEffectiveRange(), reverse=True)

        for tower, idleSoldiers in origins:
            self._sendAhead(tower, idleSoldiers, schedule, eventTime)

    # One motorcycle trip from origin: the idle soldier with the longest Ref that can still attack
    # the convoy somewhere goes to the tower where it would deal the most damage. The next idle
    # soldiers, by Ref, ride with it while the motorcycle and the destination have places and they
    # would also attack there. Nothing is sent when no idle soldier can attack anywhere.
    def _sendAhead(self, origin, idleSoldiers, schedule, eventTime):
        arrivals = self._motorcycleArrivals(origin, eventTime)

        for index in range(len(idleSoldiers)):
            destination = self._bestDestination(idleSoldiers[index], arrivals, schedule)
            if destination is not None:
                arrivalTime = arrivals[destination.getVertexLabel()]
                passengers = [idleSoldiers[index]]

                for companion in idleSoldiers[index + 1:]:
                    hasPlace = (len(passengers) < self._motorcycle.getCapacity() and
                                len(passengers) < destination.getFreeSlots())
                    if hasPlace and self._expectedDamage(companion, destination, arrivalTime, schedule) > 0:
                        passengers.append(companion)

                self.moveSoldiers(passengers, origin.getVertexLabel(), destination.getVertexLabel(),
                                  transport="motorcycle")
                return

    # Logical time when a motorcycle leaving origin at eventTime reaches every other tower with free
    # places, with Dijkstra over the motorcycle times of Ge. Towers without a route are left out.
    def _motorcycleArrivals(self, origin, eventTime):
        distances, _ = self._elevatedGraph.dijkstra(origin.getVertexLabel(), None, weightKey="motorcycle")

        arrivals = {}
        for tower in self._towers:
            label = tower.getVertexLabel()
            travelTime = distances[label][1]
            if tower is not origin and tower.getFreeSlots() > 0 and travelTime != float("inf"):
                arrivals[label] = eventTime + travelTime
        return arrivals

    # Tower of arrivals where soldier would deal the most damage to the convoy, or None when it
    # would not attack in any of them. Ties by label.
    def _bestDestination(self, soldier, arrivals, schedule):
        bestTower = None
        bestDamage = 0
        for label in sorted(arrivals):
            tower = self.findTower(label)
            damage = self._expectedDamage(soldier, tower, arrivals[label], schedule)
            if damage > bestDamage:
                bestTower = tower
                bestDamage = damage
        return bestTower

    # Damage soldier would deal from tower to the convoy following schedule, attacking from
    # readyTime on: damage * frequency for every second the convoy stays within its Ref there.
    def _expectedDamage(self, soldier, tower, readyTime, schedule):
        towerCoordinates = self._elevatedGraph.getVertexes()[tower.getVertexLabel()].getCoordinates()
        effectiveRange = self._effectiveRange(soldier, tower)

        timeInRange = 0
        for enterTime, leaveTime in self._rangeWindows(towerCoordinates, effectiveRange, schedule):
            attackStart = max(enterTime, readyTime)
            if leaveTime > attackStart:
                timeInRange += leaveTime - attackStart
        return timeInRange * soldier.getDamage() * soldier.getFrequency()

    # [enterTime, leaveTime] of every planned corridor while the convoy is at a distance of at most
    # radius from center. The convoy moves in a straight line at constant speed inside a corridor,
    # so the instants are the roots of |start + s * (end - start) - center|^2 = radius^2, s in [0, 1].
    def _rangeWindows(self, center, radius, schedule):
        windows = []
        for startPoint, endPoint, startTime, endTime in schedule:
            directionX = endPoint[0] - startPoint[0]
            directionY = endPoint[1] - startPoint[1]
            offsetX = startPoint[0] - center[0]
            offsetY = startPoint[1] - center[1]

            a = directionX * directionX + directionY * directionY
            b = 2 * (offsetX * directionX + offsetY * directionY)
            c = offsetX * offsetX + offsetY * offsetY - radius * radius
            discriminant = b * b - 4 * a * c

            # The validation forbids corridors of length 0, so a > 0
            if discriminant >= 0:
                root = sqrt(discriminant)
                enterProgress = max((-b - root) / (2 * a), 0)
                leaveProgress = min((-b + root) / (2 * a), 1)
                if enterProgress <= leaveProgress:
                    duration = endTime - startTime
                    windows.append([startTime + enterProgress * duration, startTime + leaveProgress * duration])
        return windows

    # Tower standing at the elevated vertex label, or None. GameController also uses it.
    def findTower(self, label):
        for tower in self._towers:
            if tower.getVertexLabel() == label:
                return tower
        return None

    # Position of every soldier that has not arrived yet, interpolated on its edge or flight leg
    # at renderTime, plus the helicopter itself (kind "helicopter") while it flies.
    # Return a list of {"kind", "transport", "coordinates"} in map metres; the UI converts them.
    def getTravellers(self, renderTime):
        travellers = []
        vertexes = self._elevatedGraph.getVertexes()
        for trip in self._trips:
            if trip.getState() != "arrived":
                # Ground trips have nextLabel while they cross an edge; flights, while they fly a leg
                if trip.getNextLabel() is None:
                    coordinates = vertexes[trip.getCurrentLabel()].getCoordinates()
                    currentCoordinates = [coordinates[0], coordinates[1]]
                else:
                    progress = 1.0
                    if trip.getEdgeDuration() > 0:
                        progress = (renderTime - trip.getEdgeStartTime()) / trip.getEdgeDuration()

                    currentCoordinates = self._elevatedGraph.getPointBetween(
                        trip.getCurrentLabel(),
                        trip.getNextLabel(),
                        progress,
                    )

                if trip.getTransport() == "helicopter":
                    travellers.append({
                        "kind": "helicopter",
                        "transport": "helicopter",
                        "coordinates": currentCoordinates[:],
                    })

                for soldier in trip.getSoldiers():
                    travellers.append({
                        "kind": soldier.getKind(),
                        "transport": trip.getTransport(),
                        "coordinates": currentCoordinates[:],
                    })
        return travellers
