import math
import random
import pygame

# A cached pixel-art landscape and two graph layers in logical screen coordinates.
class MapRenderer:
    def __init__(self, parts, terrain, mapArea):
        self._parts = parts
        self._terrain = pygame.Surface(terrain)
        self._mapArea = pygame.Rect(mapArea)
        self._manualScale = 4        # pixels per metre of a map made in the manual editor (no scenario)
        # Seconds each attack animation takes to reach the convoy; until then the plate shows the
        # convoy as it was before that attack
        self._impactDelays = {"infantry": 0.12, "sniper": 0, "artillery": 0.5}
        self._buildTerrain()

    def getParts(self):
        return self._parts

    def setParts(self, parts):
        self._parts = parts
        self._buildTerrain()

    def getTerrain(self):
        return self._terrain

    def setTerrain(self, terrain):
        self._terrain = terrain

    def getMapArea(self):
        return self._mapArea

    def setMapArea(self, mapArea):
        self._mapArea = pygame.Rect(mapArea)

    def getManualScale(self):
        return self._manualScale

    def setManualScale(self, manualScale):
        self._manualScale = manualScale

    def getImpactDelays(self):
        return self._impactDelays

    def setImpactDelays(self, impactDelays):
        self._impactDelays = impactDelays

    def _buildTerrain(self):
        rng = random.Random(37)
        palettes = [
            ((70, 106, 57), (74, 112, 60), (61, 99, 53)),
            ((82, 119, 61), (90, 128, 66), (76, 112, 56)),
            ((113, 98, 66), (127, 112, 75), (103, 89, 62)),
        ]
        ground = []
        for colors in palettes:
            tile = pygame.Surface((8, 8))
            tile.fill(colors[0])
            for _ in range(8):
                tile.set_at((rng.randrange(8), rng.randrange(8)), rng.choice(colors))
            ground.append(tile)
        self._parts["ground"] = ground
        self._parts["tree"] = self._makeTree()
        self._parts["bush"] = self._makeBush()
        self._parts["lake"] = self._makeLake()
        for layer, color in (("MAZE", (71, 49, 38)), ("ELEVATED", (209, 171, 110))):
            stamp = pygame.Surface((10, 10), pygame.SRCALPHA)
            pygame.draw.circle(stamp, color, (5, 5), 5)
            self._parts[layer] = stamp

        width, height = self._terrain.get_size()
        field = pygame.Surface(((width + 1) // 2, (height + 1) // 2))
        for y in range(0, field.get_height(), 8):
            for x in range(0, field.get_width(), 8):
                contour = math.sin(x / 31 + math.sin(y / 29)) + math.cos(y / 24 + x / 58)
                index = 0
                if contour > 1.15:
                    index = 2
                elif contour > -0.55:
                    index = 1
                field.blit(ground[index], (x, y))
        # Scatter vegetation in groves, leaving open meadows between them.
        for _ in range(field.get_width() * field.get_height() // 2200):
            center = (rng.randrange(field.get_width()), rng.randrange(field.get_height()))
            for _ in range(rng.randint(2, 7)):
                pos = (center[0] + rng.randint(-15, 15), center[1] + rng.randint(-11, 11))
                field.blit(self._parts[rng.choice(("tree", "tree", "bush"))], pos)
        lake = self._parts["lake"]
        for fx, fy in ((0.08, 0.77), (0.72, 0.13)):
            field.blit(lake, (int(field.get_width() * fx), int(field.get_height() * fy)))
        pygame.transform.scale(field, (width, height), self._terrain)

    def _makeTree(self):
        tree = pygame.Surface((19, 25), pygame.SRCALPHA)
        pygame.draw.ellipse(tree, (40, 64, 39), (4, 17, 15, 6))
        tree.fill((80, 59, 41), (8, 13, 4, 10))
        for center, radius, color in (
            ((9, 12), 8, (37, 72, 44)), ((12, 10), 6, (44, 85, 48)),
            ((7, 9), 6, (54, 99, 53)), ((9, 6), 5, (65, 111, 57)),
            ((5, 7), 2, (79, 122, 63)),
        ):
            pygame.draw.circle(tree, color, center, radius)
        return tree

    def _makeBush(self):
        bush = pygame.Surface((16, 11), pygame.SRCALPHA)
        pygame.draw.ellipse(bush, (49, 75, 41), (1, 5, 15, 6))
        for x, y in ((4, 5), (8, 4), (12, 6)):
            pygame.draw.circle(bush, (55, 91, 47), (x, y), 4)
            pygame.draw.circle(bush, (80, 119, 56), (x - 1, y - 1), 2)
        bush.set_at((7, 3), (186, 152, 84))
        return bush

    def _makeLake(self):
        lake = pygame.Surface((66, 40), pygame.SRCALPHA)
        shore = [(1, 20), (7, 10), (18, 6), (29, 7), (39, 2), (53, 5),
                 (62, 12), (65, 22), (57, 31), (44, 34), (35, 38), (18, 35), (6, 30)]
        for factor, color in ((1, (130, 144, 92)), (0.91, (69, 125, 132)), (0.76, (50, 100, 128))):
            ring = []
            for x, y in shore:
                ring.append((round(33 + (x - 33) * factor), round(20 + (y - 20) * factor)))
            pygame.draw.polygon(lake, color, ring)
        for x, y in ((14, 20), (25, 12), (46, 25), (40, 27)):
            pygame.draw.line(lake, (98, 157, 161), (x, y), (x + 3, y))
        for x, y in ((5, 28), (8, 30), (56, 8)):
            pygame.draw.line(lake, (68, 94, 54), (x, y), (x - 1, y - 4))
        return lake

    # Both layers use the original scenario's extent, so editing never shifts existing nodes.
    # Pixels per metre. A manual map uses manualScale, so a radius of 10 m is 40 px on screen.
    def getScale(self, scenario):
        if scenario is None:
            return self._manualScale

        maxX = 0
        maxY = 0
        for layer in scenario["graphs"]:
            for node in layer["vertexes"]:
                x, y = node["coordinates"]
                maxX = max(maxX, x)
                maxY = max(maxY, y)

        return min((self._mapArea.width - 60) / maxX, (self._mapArea.height - 60) / maxY)

    def toScreen(self, coordinates, scale):
        return (self._mapArea.left + 24 + round(coordinates[0] * scale),
                self._mapArea.top + 24 + round(coordinates[1] * scale))

    def toMap(self, pos, scale):
        x = pos[0] - self._mapArea.left - 24
        y = pos[1] - self._mapArea.top - 24
        if self._mapArea.inflate(-48, -48).collidepoint(pos) and x > 0 and y > 0:
            return (x / scale, y / scale)
        return None

    def findVertex(self, graph, pos, scale):
        nearest = None
        distance = 13
        for node in graph.getVertexes().values():
            candidate = math.dist(self.toScreen(node.getCoordinates(), scale), pos)
            if candidate <= distance:
                nearest, distance = node.getLabel(), candidate
        return nearest

    def drawTerrain(self, screen):
        width, height = self._terrain.get_size()
        for y in range(self._mapArea.top, self._mapArea.bottom, height):
            for x in range(self._mapArea.left, self._mapArea.right, width):
                screen.blit(self._terrain, (x, y), cache=True)

    # highlighted: edges drawn with a stripe on top (watched corridors of the maze, TE of the elevated graph).
    # The towers, their soldiers and their effective range are drawn on top by drawTowers.
    # showWatchRadius: False during the match, where only the effective range Ref decides the attacks.
    def drawGraph(self, screen, graph, highlighted, scale, movePreview=None, showWatchRadius=True):
        nodes = graph.getVertexes()
        layer = graph.getId()
        positions = {}
        for label, node in nodes.items():
            coordinates = node.getCoordinates()
            if movePreview is not None and node is movePreview[0]:
                coordinates = movePreview[1]
            positions[label] = self.toScreen(coordinates, scale)

        # Once the towers are chosen, only they keep their watch radius, and the positions that were
        # not chosen (NORMAL and CANDIDATE) lose their name
        towersChosen = layer == "ELEVATED" and len(graph.getVertexesByType("TOWER")) > 0

        # Elevated graph: watch radius RV of every position that can hold a tower. RV only chooses
        # the towers, so it is hidden during the match
        if layer == "ELEVATED" and showWatchRadius:
            for label, node in nodes.items():
                if not towersChosen or node.getType() == "TOWER":
                    self._drawWatchRadius(screen, positions[label], node, scale)

        for edge in graph.getEdges():
            a, b = edge.getLabels()
            self._drawEdge(
                screen,
                positions[a],
                positions[b],
                layer,
                edge in highlighted,
                edge.getAvailable(),
                edge.getType(),
            )

        for label, node in nodes.items():
            showCaption = not towersChosen or node.getType() not in ("NORMAL", "CANDIDATE")
            self._drawVertex(screen, positions[label], label, node.getType(), layer, showCaption)

    # Watchtowers of the match: the dotted circle of the greatest effective range Ref (brighter while
    # the convoy is inside it), the tower sprite, the soldiers behind its battlements looking at the
    # convoy (silhouettes for reserved places) and the occupancy n/3. A soldier that has just fired
    # shows the flash of its weapon and a small recoil.
    def drawTowers(self, screen, towers, elevatedGraph, scale, towerSprite, tinyIcons, convoyCoordinates=None,
                   shots=None, selectedTower=None, selectedSoldiers=None):
        if shots is None:
            shots = []
        if selectedSoldiers is None:
            selectedSoldiers = []

        vertexes = elevatedGraph.getVertexes()
        lastShots = self._lastShotBySlot(shots)

        for tower in towers:
            label = tower.getVertexLabel()
            if label in vertexes:
                coordinates = vertexes[label].getCoordinates()
                position = self.toScreen(coordinates, scale)
                self._drawRange(screen, tower, coordinates, position, scale, convoyCoordinates)

        for tower in towers:
            label = tower.getVertexLabel()
            if label in vertexes:
                coordinates = vertexes[label].getCoordinates()
                position = self.toScreen(coordinates, scale)

                facingLeft = False
                if convoyCoordinates is not None:
                    facingLeft = convoyCoordinates[0] < coordinates[0]

                towerRect = self._towerRect(position, towerSprite)
                self._drawTower(screen, tower, towerRect, towerSprite, tinyIcons, facingLeft, lastShots,
                                label == selectedTower, selectedSoldiers)

    # Soldier sprite under the map cursor, if any; used to select troops for tower transfers.
    def findTowerSoldier(self, towers, elevatedGraph, pos, scale, towerSprite, tinyIcons):
        vertexes = elevatedGraph.getVertexes()
        for tower in towers:
            label = tower.getVertexLabel()
            if label in vertexes:
                position = self.toScreen(vertexes[label].getCoordinates(), scale)
                towerRect = self._towerRect(position, towerSprite)
                soldiers = tower.getSoldiers()
                for slot in range(len(soldiers)):
                    soldier = soldiers[slot]
                    slotRect = self._slotRect(towerRect, slot, tinyIcons[soldier.getKind()])
                    if slotRect.collidepoint(pos):
                        return tower, soldier
        return None

    # Dotted circle of the greatest Ref of the soldiers in tower; brighter while the convoy is inside.
    def _drawRange(self, screen, tower, coordinates, position, scale, convoyCoordinates):
        greatestRange = None
        for soldier in tower.getSoldiers():
            effectiveRange = soldier.getEffectiveRange()
            if effectiveRange is not None:
                if greatestRange is None or effectiveRange > greatestRange:
                    greatestRange = effectiveRange
        if greatestRange is None:
            return

        radius = round(greatestRange * scale)
        if radius <= 0:
            return

        color = (98, 194, 161)
        dotRadius = 2
        if convoyCoordinates is not None and math.dist(coordinates, convoyCoordinates) <= greatestRange:
            color = (255, 214, 120)
            dotRadius = 3
            screen.circle((255, 170, 80), position, radius, width=1)

        dotCount = max(12, min(240, int(2 * math.pi * radius / 7)))
        for dotIndex in range(dotCount):
            angle = 2 * math.pi * dotIndex / dotCount
            dotX = round(position[0] + math.cos(angle) * radius)
            dotY = round(position[1] + math.sin(angle) * radius)
            screen.circle(color, (dotX, dotY), dotRadius)

    # Tower sprite standing on its vertex: the base of the sprite is a little under the vertex.
    def _towerRect(self, position, towerSprite):
        rect = towerSprite.get_rect()
        rect.midbottom = (position[0], position[1] + 6)
        return rect

    # Place of slot (0, 1 or 2) on the walkway: the soldier stands behind the battlements.
    def _slotRect(self, towerRect, slot, soldierSprite):
        rect = soldierSprite.get_rect()
        rect.bottomleft = (towerRect.left + 1 + slot * 13, towerRect.top + 6)
        return rect

    # End of the weapon of a soldier of kind standing at slotRect (the sprites face right).
    def _muzzle(self, slotRect, kind, facingLeft):
        height = 7
        if kind == "artillery":
            height = 2

        if facingLeft:
            return (slotRect.left - 1, slotRect.top + height)
        return (slotRect.right + 1, slotRect.top + height)

    # Newest shot of every (tower label, slot), to show which soldiers have just fired.
    def _lastShotBySlot(self, shots):
        lastShots = {}
        for shot in shots:
            key = (shot["towerLabel"], shot["slot"])
            if key not in lastShots or shot["age"] < lastShots[key]["age"]:
                lastShots[key] = shot
        return lastShots

    def _drawTower(self, screen, tower, towerRect, towerSprite, tinyIcons, facingLeft, lastShots, selected,
                   selectedSoldiers):
        label = tower.getVertexLabel()

        # Shadow on the ground
        shadow = pygame.Surface((towerRect.width + 12, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        screen.blit(shadow, shadow.get_rect(center=(towerRect.centerx + 3, towerRect.bottom - 2)))

        # Soldiers first, so the battlements cover their legs; then the reserved places
        soldiers = tower.getSoldiers()
        for slot in range(len(soldiers)):
            kind = soldiers[slot].getKind()
            sprite = tinyIcons[kind]
            if facingLeft:
                sprite = pygame.transform.flip(sprite, True, False)
            slotRect = self._slotRect(towerRect, slot, sprite)

            # Recoil: the soldier that has just fired moves one pixel back
            shot = lastShots.get((label, slot))
            firing = shot is not None and shot["age"] < 0.15
            if firing and facingLeft:
                slotRect.x += 1
            elif firing:
                slotRect.x -= 1
            screen.blit(sprite, slotRect)
            if soldiers[slot] in selectedSoldiers:
                screen.rect((246, 198, 98), slotRect.inflate(4, 4), width=1, border_radius=2)

            if firing:
                muzzle = self._muzzle(slotRect, kind, facingLeft)
                flashRadius = 3
                if kind == "artillery":
                    flashRadius = 5
                screen.circle((255, 200, 90), muzzle, flashRadius)
                screen.circle((255, 250, 220), muzzle, max(1, flashRadius - 2))

        reservedCount = tower.getOccupiedSlots() - len(soldiers)
        for index in range(reservedCount):
            slotRect = self._slotRect(towerRect, len(soldiers) + index, tinyIcons["reserved"])
            screen.blit(tinyIcons["reserved"], slotRect)

        screen.blit(towerSprite, towerRect)
        if selected:
            screen.rect((246, 198, 98), towerRect.inflate(8, 8), width=2, border_radius=5)

        # Occupancy next to the battlements, red when the tower is full
        occupied = tower.getOccupiedSlots()
        occupancyColor = (252, 244, 220)
        if occupied >= tower.getCapacity():
            occupancyColor = (255, 132, 126)
        text = self._parts["font"].render(str(occupied) + "/" + str(tower.getCapacity()), True, occupancyColor,
                                          (49, 44, 42))
        screen.blit(text, text.getRect(midleft=(towerRect.right + 4, towerRect.top + 14)))

    # Attacks of the last seconds (GameController.getRecentShots), drawn over the convoy.
    # Each kind has its own effect: an infantry tracer, the instant line of a sniper and an artillery
    # shell that flies in an arc and explodes over the whole formation. After the impact the damage
    # rises over the convoy, and the reward when the attack destroyed machines.
    # towerSprite and tinyIcons are the ones of drawTowers, so the shots start at the weapons; coin
    # goes next to the reward.
    def drawShots(self, screen, shots, scale, towerSprite, tinyIcons, coin):
        for shot in shots:
            origin = self.toScreen(shot["origin"], scale)
            target = self.toScreen(shot["target"], scale)
            facingLeft = shot["target"][0] < shot["origin"][0]

            towerRect = self._towerRect(origin, towerSprite)
            slotRect = self._slotRect(towerRect, shot["slot"], tinyIcons[shot["kind"]])
            muzzle = self._muzzle(slotRect, shot["kind"], facingLeft)

            if shot["kind"] == "infantry":
                travelTime = self._drawTracer(screen, muzzle, target, shot["age"])
            elif shot["kind"] == "sniper":
                travelTime = self._drawSniperLine(screen, muzzle, target, shot["age"])
            else:
                travelTime = self._drawShell(screen, muzzle, target, shot["age"])

            self._drawShotTexts(screen, shot, target, shot["age"] - travelTime, coin)

    # Infantry: a short yellow tracer that reaches the convoy after its impact delay, then a spark.
    # Return the travel time of the bullet.
    def _drawTracer(self, screen, start, end, age):
        travelTime = self._impactDelays["infantry"]
        if age < travelTime:
            head = self._lerp(start, end, age / travelTime)
            tail = self._lerp(start, end, max(0, age - 0.05) / travelTime)
            screen.line((255, 214, 96), tail, head, 2)
            screen.circle((255, 248, 214), head, 2)
        elif age < travelTime + 0.18:
            progress = (age - travelTime) / 0.18
            screen.circle((255, 226, 120), end, round(3 + 5 * progress), width=1)
            screen.circle((255, 248, 214), end, 1)
        return travelTime

    # Sniper: an instant blue-white line that fades in 0.3 s, with a ring where it hits.
    def _drawSniperLine(self, screen, start, end, age):
        duration = 0.3
        if age < duration:
            progress = age / duration
            color = self._mixColor((240, 250, 255), (90, 140, 200), progress)
            screen.line(color, start, end, max(1, round(3 * (1 - progress))))
            if progress < 0.5:
                screen.line((255, 255, 255), start, end, 1)
            screen.circle((180, 220, 255), end, round(4 + 8 * progress), width=2)
        return self._impactDelays["sniper"]

    # Artillery: a shell in an arc during its impact delay with a short trail, then an explosion with
    # rings, a bright core and smoke that covers the whole formation (it damages every live machine).
    def _drawShell(self, screen, start, end, age):
        travelTime = self._impactDelays["artillery"]
        if age < travelTime:
            arcHeight = max(24, 0.35 * math.dist(start, end))
            for index in range(4, 0, -1):
                progress = (age - index * 0.03) / travelTime
                if progress > 0:
                    point = self._arcPoint(start, end, arcHeight, progress)
                    screen.circle((255, 150, 70), point, max(1, 3 - index // 2))
            shell = self._arcPoint(start, end, arcHeight, age / travelTime)
            screen.circle((255, 170, 80), shell, 5)
            screen.circle((36, 32, 30), shell, 3)
            return travelTime

        duration = 0.8
        if age < travelTime + duration:
            progress = (age - travelTime) / duration

            # Smoke rising around the impact
            for index in range(5):
                angle = 2 * math.pi * index / 5 + 0.6
                distance = 10 + 14 * progress
                puffX = end[0] + math.cos(angle) * distance
                puffY = end[1] + math.sin(angle) * distance * 0.6 - 12 * progress
                puff = pygame.Surface((14, 14), pygame.SRCALPHA)
                pygame.draw.circle(puff, (70, 66, 64, round(150 * (1 - progress))), (7, 7), 7)
                screen.blit(puff, (round(puffX) - 7, round(puffY) - 7))

            screen.circle((255, 110, 50), end, round(6 + 26 * progress), width=max(1, round(4 * (1 - progress))))
            coreRadius = round(12 * (1 - progress))
            if coreRadius > 0:
                screen.circle((255, 214, 110), end, coreRadius)
                screen.circle((255, 250, 225), end, max(1, coreRadius // 2))
        return travelTime

    # After the impact (sinceImpact >= 0): the damage rises for one second from under the convoy (its
    # plate is above it), next to the ones of the other soldiers of the tower; a destroying attack adds
    # a red burst and its reward under the damage.
    def _drawShotTexts(self, screen, shot, target, sinceImpact, coin):
        if sinceImpact < 0 or sinceImpact >= 1.0:
            return

        colors = {"infantry": (255, 226, 120), "sniper": (180, 220, 255), "artillery": (255, 150, 90)}
        damageText = "-" + format(shot["damage"], "g")
        if shot["hits"] > 1:
            damageText += " x" + str(shot["hits"])

        rise = round(22 * sinceImpact)
        x = target[0] + (shot["slot"] - 1) * 22
        self._drawOutlinedText(screen, damageText, colors[shot["kind"]], (x, target[1] + 16 - rise))

        if shot["reward"] > 0:
            if sinceImpact < 0.6:
                progress = sinceImpact / 0.6
                screen.circle((226, 72, 60), target, round(10 + 22 * progress), width=max(1, round(3 * (1 - progress))))

            rewardText = "+" + str(shot["reward"])
            rewardY = target[1] + 32 - rise
            textRect = self._drawOutlinedText(screen, rewardText, (246, 198, 98), (x + 8, rewardY))
            screen.blit(coin, coin.get_rect(midright=(textRect.left - 2, textRect.centery)))

    # Text centred at center with a dark outline, so it can be read over the map and the convoy.
    # Return its rectangle.
    def _drawOutlinedText(self, screen, message, color, center):
        font = self._parts["font"]
        outline = font.render(message, True, (30, 24, 24))
        rect = outline.getRect(center=center)
        for offsetX, offsetY in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            screen.blit(outline, (rect.left + offsetX, rect.top + offsetY))
        screen.blit(font.render(message, True, color), rect)
        return rect

    # Point at progress (0 to 1) of the segment from start to end.
    def _lerp(self, start, end, progress):
        return (start[0] + (end[0] - start[0]) * progress, start[1] + (end[1] - start[1]) * progress)

    # Point at progress of a parabola from start to end that bulges arcHeight pixels in the middle.
    # It bulges sideways from the segment (to the upper side, or to the left when it is vertical),
    # so the curve is seen whatever the direction of the shot.
    def _arcPoint(self, start, end, arcHeight, progress):
        x, y = self._lerp(start, end, progress)
        length = math.dist(start, end)
        if length == 0:
            return (x, y)

        normalX = (end[1] - start[1]) / length
        normalY = (start[0] - end[0]) / length
        if normalY > 0 or (normalY == 0 and normalX > 0):
            normalX = -normalX
            normalY = -normalY

        bulge = arcHeight * 4 * progress * (1 - progress)
        return (x + normalX * bulge, y + normalY * bulge)

    # Colour between first (progress 0) and second (progress 1).
    def _mixColor(self, first, second, progress):
        color = []
        for index in range(3):
            color.append(round(first[index] + (second[index] - first[index]) * progress))
        return tuple(color)

    # Route the convoy chose at its last intersection: from its position to the exit of the maze.
    def drawConvoyRoute(self, screen, routeCoordinates, scale):
        if len(routeCoordinates) < 2:
            return

        points = []
        for coordinates in routeCoordinates:
            points.append(self.toScreen(coordinates, scale))
        screen.lines((255, 140, 66), False, points, 5)

    # Formation to draw at the time of shots (GameController.getRecentShots): while an attack has not
    # reached the convoy yet, the one recorded just before the oldest of those attacks; otherwise
    # formation, the current one. This way counts and bars change when the impact is seen.
    def getVisibleFormation(self, formation, shots):
        # shots keeps the order of the attacks, so the first pending one is the oldest
        for shot in shots:
            if shot["age"] < self._impactDelays[shot["kind"]]:
                visibleFormation = dict(shot["formationBefore"])
                visibleFormation["facingLeft"] = formation["facingLeft"]
                return visibleFormation
        return formation

    # Convoy as a pin over its position: a plate with one column per machine kind (its sprite facing
    # the direction of the corridor, the live count and the resistance bar of that kind) and, under
    # them, the current and maximum resistance of the whole convoy with its bar. The three columns
    # are always drawn (dimmed without live machines), so the plate keeps its size.
    # resistanceStyle(resistance, maxResistance) gives the (fraction, colour) of a bar; it is
    # PanelRenderer.getResistanceStyle, so the plate and the panel share the same colours.
    def drawConvoy(self, screen, coordinates, scale, formation, icons, resistanceStyle):
        x, y = self.toScreen(coordinates, scale)
        font = self._parts["font"]

        # Exact position on the corridor: shadow and a red ring
        shadow = pygame.Surface((30, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        screen.blit(shadow, shadow.get_rect(center=(x, y + 2)))
        screen.circle((236, 64, 52), (x, y), 6)
        screen.circle((255, 220, 210), (x, y), 6, width=2)

        # One column per kind: as wide as its sprite or its count, whichever is wider
        columns = []
        for kind in ("tank", "truck", "robot"):
            count = formation["counts"][kind]
            sprite = icons[kind]
            if formation["facingLeft"]:
                sprite = pygame.transform.flip(sprite, True, False)
            if count == 0:
                sprite = sprite.copy()
                sprite.set_alpha(70)

            countText = font.render("x" + str(count), True, (255, 230, 220))
            width = max(sprite.get_width(), countText.getWidth())
            columns.append((kind, sprite, countText, width))

        # Plate size: the columns side by side, or the total resistance text if it is wider
        gap = 6
        padding = 6
        lineHeight = font.getLineSize()
        columnsWidth = gap * (len(columns) - 1)
        spritesHeight = 0
        for kind, sprite, countText, width in columns:
            columnsWidth += width
            if sprite.get_height() > spritesHeight:
                spritesHeight = sprite.get_height()

        resistanceText = font.render(
            str(round(formation["resistance"])) + "/" + str(round(formation["maxResistance"])) + " HP",
            True,
            (255, 230, 220),
        )
        contentWidth = max(columnsWidth, resistanceText.getWidth())
        # Sprites, count, kind bar (3) with its gap (3), total text, total bar (4) with its gap (1)
        plateHeight = padding + spritesHeight + 1 + lineHeight + 6 + lineHeight + 1 + 4 + padding
        plate = pygame.Rect(0, 0, contentWidth + 2 * padding, plateHeight)
        plate.midbottom = (x, y - 12)

        # Pointer from the plate to the position, then the plate
        screen.polygon((236, 64, 52), [(x - 6, plate.bottom - 1), (x + 6, plate.bottom - 1), (x, y - 6)])
        background = pygame.Surface(plate.size, pygame.SRCALPHA)
        pygame.draw.rect(background, (40, 26, 28, 225), background.get_rect(), border_radius=7)
        screen.blit(background, plate.topleft)
        screen.rect((236, 64, 52), plate, width=2, border_radius=7)

        # Columns: sprite aligned at the bottom, live count and the resistance bar of the kind
        spriteBottom = plate.top + padding + spritesHeight
        kindBarTop = spriteBottom + 1 + lineHeight
        left = plate.centerx - columnsWidth // 2
        for kind, sprite, countText, width in columns:
            centerX = left + width // 2
            screen.blit(sprite, sprite.get_rect(midbottom=(centerX, spriteBottom)))
            screen.blit(countText, countText.getRect(midtop=(centerX, spriteBottom + 1)))

            kindBar = pygame.Rect(left, kindBarTop, width, 3)
            self._drawResistanceBar(
                screen,
                kindBar,
                resistanceStyle(formation["kindResistance"][kind], formation["kindMaxResistance"][kind]),
            )
            left += width + gap

        # Resistance of the whole convoy: its value, then its bar
        textTop = kindBarTop + 6
        screen.blit(resistanceText, resistanceText.getRect(midtop=(plate.centerx, textTop)))
        bar = pygame.Rect(plate.left + padding, textTop + lineHeight + 1, contentWidth, 4)
        self._drawResistanceBar(screen, bar, resistanceStyle(formation["resistance"], formation["maxResistance"]))

    # Dark track of bar filled from the left with style, the (fraction, colour) of resistanceStyle.
    def _drawResistanceBar(self, screen, bar, style):
        fraction, color = style
        screen.rect((20, 14, 16), bar)
        filledWidth = round(bar.width * fraction)
        if filledWidth > 0:
            screen.rect(color, (bar.left, bar.top, filledWidth, bar.height))

    def drawTravellers(self, screen, travellers, scale, icons):
        for index in range(len(travellers)):
            traveller = travellers[index]
            coordinates = self.toScreen(traveller["coordinates"], scale)
            offset = 0
            for previousIndex in range(index):
                previous = travellers[previousIndex]
                if previous["coordinates"] == traveller["coordinates"]:
                    offset += 8
            coordinates = (coordinates[0] + offset, coordinates[1])
            icon = icons[traveller["kind"]]
            iconRect = icon.get_rect(center=coordinates)
            screen.blit(icon, iconRect)
            if traveller["transport"] == "motorcycle":
                marker = (coordinates[0] + 10, coordinates[1] - 12)
                screen.circle((246, 198, 98), marker, 8)
                label = self._parts["font"].render("M", True, (44, 37, 40))
                screen.blit(label, label.getRect(center=marker))

    # Circle of radius RV: a maze corridor is watched when its midpoint (white dot) falls inside.
    # Same colour for every position, as in the legend of PanelRenderer.drawPlanning.
    def _drawWatchRadius(self, screen, pos, node, scale):
        if node.getType() == "BASE":
            return

        radius = round(node.getWatchRadius() * scale)
        if radius <= 0:
            return

        screen.circle((132, 214, 227), pos, radius, width=1)

    def _drawEdge(self, screen, start, end, layer, highlighted, available, edgeType):
        if not available:
            screen.line((76, 78, 82), start, end, width=10)
            steps = max(1, math.ceil(math.dist(start, end) / 5))
            for step in range(0, steps + 1, 3):
                point = self._lerp(start, end, step / steps)
                screen.circle((178, 180, 184), (round(point[0]), round(point[1])), 2)
            return

        maze = layer == "MAZE"
        if maze:
            screen.line((49, 39, 31), start, end, width=15)
        elif edgeType == "path":
            screen.line((90, 68, 48), start, end, width=7)
        else:
            screen.line((90, 68, 48), start, end, width=12)

        steps = max(1, math.ceil(math.dist(start, end) / 5))
        for step in range(steps + 1):
            point = self._lerp(start, end, step / steps)
            x = round(point[0])
            y = round(point[1])
            screen.blit(self._parts[layer], (x - 5, y - 5), cache=True)
            if maze and step % 3 == 0:
                screen.fill((111, 84, 56), (x - 1, y, 3, 2))
            elif not maze and edgeType == "path" and step % 4 == 0:
                screen.circle((205, 171, 128), (x, y), 2)
            elif not maze and step % 2 == 0:
                screen.circle((145, 108, 69), (x, y), 2)

        # Violet stripe: corridor watched by a tower. Red stripe: edge of the minimum spanning tree TE.
        if highlighted and maze:
            screen.line((176, 102, 255), start, end, width=4)
        elif highlighted:
            screen.line((235, 35, 45), start, end, width=5)

        # White dot: midpoint of a corridor, the point that a watch radius must reach
        if maze:
            middle = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
            screen.circle((44, 37, 40), middle, 4)
            screen.circle((245, 240, 225), middle, 2)

    # showCaption: False hides the label of the vertex, but not its marker.
    def _drawVertex(self, screen, pos, label, role, layer, showCaption):
        x, y = pos
        if role == "TOWER" and layer == "ELEVATED":
            self._drawCaption(screen, pos, label + " · " + role)
            return

        color = (132, 214, 227)
        if layer == "MAZE":
            color = (242, 138, 156)
        elif role == "BASE":
            color = (252, 199, 88)
        screen.circle((44, 37, 40), pos, 9)
        if layer == "MAZE":
            screen.circle(color, pos, 6)
        else:
            screen.rect(color, (x - 6, y - 6, 12, 12))
            screen.fill((77, 87, 92), (x - 2, y - 2, 4, 6))
        if showCaption:
            caption = label
            if role != "NORMAL":
                caption = f"{label} · {role}"
            self._drawCaption(screen, pos, caption)

    # Label of a vertex, under it and inside the map.
    def _drawCaption(self, screen, pos, caption):
        text = self._parts["font"].render(caption, True, (252, 244, 220), (49, 44, 42))
        rect = text.getRect(midtop=(pos[0], pos[1] + 10)).clamp(self._mapArea)
        screen.blit(text, rect)
