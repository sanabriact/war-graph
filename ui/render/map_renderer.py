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
        self._parts["font"] = pygame.font.Font(None, 20)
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
        screen.blit(self._terrain, self._mapArea)

    # highlighted: edges drawn with a stripe on top (watched corridors of the maze, TE of the elevated graph).
    def drawGraph(self, screen, graph, highlighted, scale, selectedTower=None, towers=None):
        if towers is None:
            towers = []

        nodes = graph.getVertexes()
        layer = graph.getId()
        positions = {}
        for label, node in nodes.items():
            positions[label] = self.toScreen(node.getCoordinates(), scale)

        # Elevated graph: watch radius RV of every position that can hold a tower
        if layer == "ELEVATED":
            for label, node in nodes.items():
                self._drawWatchRadius(screen, positions[label], node, scale)
            for tower in towers:
                towerLabel = tower.getVertexLabel()
                if towerLabel in positions and tower.getSoldiers():
                    greatestRange = None
                    for soldier in tower.getSoldiers():
                        effectiveRange = soldier.getEffectiveRange()
                        if effectiveRange is not None:
                            if greatestRange is None or effectiveRange > greatestRange:
                                greatestRange = effectiveRange
                    if greatestRange is not None:
                        radius = round(greatestRange * scale)
                        if radius > 0:
                            dotCount = max(12, min(240, int(2 * math.pi * radius / 7)))
                            for dotIndex in range(dotCount):
                                angle = 2 * math.pi * dotIndex / dotCount
                                dotX = round(positions[towerLabel][0] + math.cos(angle) * radius)
                                dotY = round(positions[towerLabel][1] + math.sin(angle) * radius)
                                pygame.draw.circle(screen, (98, 194, 161), (dotX, dotY), 2)

        drawn = set()
        pending = list(nodes.values())
        while pending:
            node = pending.pop()
            for edge in node.getEdges():
                if edge not in drawn:
                    a, b = edge.getLabels()
                    self._drawEdge(
                        screen,
                        positions[a],
                        positions[b],
                        layer,
                        edge in highlighted,
                        edge.getAvailable(),
                    )
                    drawn.add(edge)

        for label, node in nodes.items():
            self._drawVertex(screen, positions[label], label, node.getType(), layer)
            if layer == "ELEVATED" and node.getType() == "TOWER":
                for tower in towers:
                    if tower.getVertexLabel() == label:
                        occupied = len(tower.getSoldiers()) + tower.getReservationQueue().size()
                        occupancy = str(occupied) + "/" + str(tower.getCapacity())
                        occupancyColor = (252, 244, 220)
                        if occupied >= tower.getCapacity():
                            occupancyColor = (255, 132, 126)
                        text = self._parts["font"].render(occupancy, True, occupancyColor, (49, 44, 42))
                        textRect = text.get_rect(midleft=(positions[label][0] + 10, positions[label][1] - 9))
                        screen.blit(text, textRect)
                        break
            if selectedTower == label and layer == "ELEVATED":
                pygame.draw.circle(screen, (246, 198, 98), positions[label], 15, width=3)

    # Route the convoy chose at its last intersection: from its position to the exit of the maze.
    def drawConvoyRoute(self, screen, routeCoordinates, scale):
        if len(routeCoordinates) < 2:
            return

        points = []
        for coordinates in routeCoordinates:
            points.append(self.toScreen(coordinates, scale))
        pygame.draw.lines(screen, (255, 140, 66), False, points, 5)

    # Convoy as a pin over its position: a plate with one sprite per live machine kind (facing the
    # direction of the corridor), the number of machines of each kind and the resistance bar.
    def drawConvoy(self, screen, coordinates, scale, formation, icons):
        x, y = self.toScreen(coordinates, scale)

        # Sprites of the kinds that still have live machines
        items = []
        for kind in ("tank", "truck", "robot"):
            count = formation["counts"][kind]
            if count > 0:
                sprite = icons[kind]
                if formation["facingLeft"]:
                    sprite = pygame.transform.flip(sprite, True, False)
                items.append((sprite, count))

        # Exact position on the corridor: shadow and a red ring
        shadow = pygame.Surface((30, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 90), shadow.get_rect())
        screen.blit(shadow, shadow.get_rect(center=(x, y + 2)))
        pygame.draw.circle(screen, (236, 64, 52), (x, y), 6)
        pygame.draw.circle(screen, (255, 220, 210), (x, y), 6, width=2)
        if not items:
            return

        # Plate size: sprites side by side, aligned at the bottom, with their count under them
        gap = 6
        padding = 6
        spritesWidth = 0
        spritesHeight = 0
        for sprite, count in items:
            spritesWidth += sprite.get_width()
            if sprite.get_height() > spritesHeight:
                spritesHeight = sprite.get_height()
        spritesWidth += gap * (len(items) - 1)
        plateWidth = spritesWidth + 2 * padding
        plateHeight = spritesHeight + 34
        plate = pygame.Rect(0, 0, plateWidth, plateHeight)
        plate.midbottom = (x, y - 12)

        # Pointer from the plate to the position, then the plate
        pygame.draw.polygon(screen, (236, 64, 52), [(x - 6, plate.bottom - 1), (x + 6, plate.bottom - 1), (x, y - 6)])
        background = pygame.Surface(plate.size, pygame.SRCALPHA)
        pygame.draw.rect(background, (40, 26, 28, 225), background.get_rect(), border_radius=7)
        screen.blit(background, plate.topleft)
        pygame.draw.rect(screen, (236, 64, 52), plate, width=2, border_radius=7)

        font = self._parts["font"]
        spriteBottom = plate.top + padding + spritesHeight
        left = plate.left + padding
        for sprite, count in items:
            screen.blit(sprite, sprite.get_rect(bottomleft=(left, spriteBottom)))
            text = font.render("x" + str(count), True, (255, 230, 220))
            screen.blit(text, text.get_rect(midtop=(left + sprite.get_width() // 2, spriteBottom + 1)))
            left += sprite.get_width() + gap

        # Resistance of the whole convoy
        bar = pygame.Rect(plate.left + padding, plate.bottom - 9, plate.width - 2 * padding, 4)
        fraction = 0
        if formation["maxResistance"] > 0:
            fraction = formation["resistance"] / formation["maxResistance"]
        color = (120, 200, 90)
        if fraction <= 0.25:
            color = (226, 72, 60)
        elif fraction <= 0.5:
            color = (240, 190, 70)
        pygame.draw.rect(screen, (20, 14, 16), bar)
        pygame.draw.rect(screen, color, (bar.left, bar.top, round(bar.width * fraction), bar.height))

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
                pygame.draw.circle(screen, (246, 198, 98), marker, 8)
                label = self._parts["font"].render("M", True, (44, 37, 40))
                screen.blit(label, label.get_rect(center=marker))

    # Circle of radius RV: a maze corridor is watched when its midpoint (white dot) falls inside.
    def _drawWatchRadius(self, screen, pos, node, scale):
        if node.getType() == "BASE":
            return

        radius = round(node.getWatchRadius() * scale)
        if radius <= 0:
            return

        color = (132, 214, 227)
        if node.getType() == "TOWER":
            color = (226, 84, 62)
        pygame.draw.circle(screen, color, pos, radius, width=1)

    def _drawEdge(self, screen, start, end, layer, highlighted, available):
        if not available:
            pygame.draw.line(screen, (76, 78, 82), start, end, width=10)
            steps = max(1, math.ceil(math.dist(start, end) / 5))
            for step in range(0, steps + 1, 3):
                progress = step / steps
                x = round(start[0] + (end[0] - start[0]) * progress)
                y = round(start[1] + (end[1] - start[1]) * progress)
                pygame.draw.circle(screen, (178, 180, 184), (x, y), 2)
            return

        maze = layer == "MAZE"
        if maze:
            pygame.draw.line(screen, (49, 39, 31), start, end, width=15)
        else:
            pygame.draw.line(screen, (90, 68, 48), start, end, width=12)

        steps = max(1, math.ceil(math.dist(start, end) / 5))
        for step in range(steps + 1):
            t = step / steps
            x = round(start[0] + (end[0] - start[0]) * t)
            y = round(start[1] + (end[1] - start[1]) * t)
            screen.blit(self._parts[layer], (x - 5, y - 5))
            if maze and step % 3 == 0:
                screen.fill((111, 84, 56), (x - 1, y, 3, 2))
            elif not maze and step % 2 == 0:
                pygame.draw.circle(screen, (145, 108, 69), (x, y), 2)

        # Violet stripe: corridor watched by a tower. Red stripe: edge of the minimum spanning tree TE.
        if highlighted and maze:
            pygame.draw.line(screen, (176, 102, 255), start, end, width=4)
        elif highlighted:
            pygame.draw.line(screen, (235, 35, 45), start, end, width=5)

        # White dot: midpoint of a corridor, the point that a watch radius must reach
        if maze:
            middle = ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2)
            pygame.draw.circle(screen, (44, 37, 40), middle, 4)
            pygame.draw.circle(screen, (245, 240, 225), middle, 2)

    def _drawVertex(self, screen, pos, label, role, layer):
        x, y = pos
        color = (132, 214, 227)
        if layer == "MAZE":
            color = (242, 138, 156)
        elif role == "BASE":
            color = (252, 199, 88)
        elif role == "TOWER":
            color = (226, 84, 62)
        pygame.draw.circle(screen, (44, 37, 40), pos, 9)
        if layer == "MAZE":
            pygame.draw.circle(screen, color, pos, 6)
        else:
            pygame.draw.rect(screen, color, (x - 6, y - 6, 12, 12))
            screen.fill((77, 87, 92), (x - 2, y - 2, 4, 6))
        caption = label
        if role != "NORMAL":
            caption = f"{label} · {role}"

        text = self._parts["font"].render(caption, True, (252, 244, 220), (49, 44, 42))
        rect = text.get_rect(midtop=(x, y + 10)).clamp(self._mapArea)
        screen.blit(text, rect)
