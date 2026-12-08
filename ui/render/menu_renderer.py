import math
import random
import pygame


# Backdrop of the menu screens ("start", "newGame" and "settings"): a tactical map at dusk drawn with
# the pixel-art pieces of the game map. The terrain, a maze of corridors, the elevated network with
# its watchtowers and the planned route of the convoy are drawn once into a cached surface. Every
# frame a convoy crosses the map along that route, the towers fire at it while it is in range and a
# helicopter flies by. It only draws: it knows nothing about the logic of the game.
class MenuRenderer:
    def __init__(self, parts, icons, smallIcons, tinyIcons):
        self._parts = parts              # pieces of MapRenderer: "ground" tiles, "tree", "bush", "MAZE" and "ELEVATED" stamps
        self._icons = icons              # large sprites of PanelRenderer, "tower" among them
        self._smallIcons = smallIcons    # small sprites of PanelRenderer: soldiers, machines and "helicopter"
        self._tinyIcons = tinyIcons      # soldiers that stand behind the battlements of a tower
        self._size = None                # design size the backdrop was built for
        self._backdrop = None            # cached surface with every part that does not move
        self._route = []                 # points of the convoy route, from beyond the left edge to beyond the right one
        self._routeLengths = []          # distance along the route at each of its points
        self._towers = []                # one dictionary per watchtower: position, range, muzzle, shot kind, interval and phase
        self._formation = ["tank", "truck", "robot", "tank", "robot", "truck", "robot"]  # machines of the convoy, front first
        self._spacing = 40               # design units between two machines of the convoy
        self._speed = 48                 # design units per second of the convoy
        self._panels = {}                # (width, height) -> cached translucent card
        self._facingLeft = {}            # machine kind -> its small sprite turned to the left

        # Turned once: a new surface every frame would fill the scaling cache of PixelTraductor
        for kind in ("tank", "truck", "robot"):
            self._facingLeft[kind] = pygame.transform.flip(smallIcons[kind], True, False)

    def getParts(self):
        return self._parts

    def setParts(self, parts):
        self._parts = parts

    def getIcons(self):
        return self._icons

    def setIcons(self, icons):
        self._icons = icons

    def getSmallIcons(self):
        return self._smallIcons

    def setSmallIcons(self, smallIcons):
        self._smallIcons = smallIcons

    def getTinyIcons(self):
        return self._tinyIcons

    def setTinyIcons(self, tinyIcons):
        self._tinyIcons = tinyIcons

    def getSize(self):
        return self._size

    def setSize(self, size):
        self._size = size

    def getBackdrop(self):
        return self._backdrop

    def setBackdrop(self, backdrop):
        self._backdrop = backdrop

    def getRoute(self):
        return self._route

    def setRoute(self, route):
        self._route = route

    def getRouteLengths(self):
        return self._routeLengths

    def setRouteLengths(self, routeLengths):
        self._routeLengths = routeLengths

    def getTowers(self):
        return self._towers

    def setTowers(self, towers):
        self._towers = towers

    def getFormation(self):
        return self._formation

    def setFormation(self, formation):
        self._formation = formation

    def getSpacing(self):
        return self._spacing

    def setSpacing(self, spacing):
        self._spacing = spacing

    def getSpeed(self):
        return self._speed

    def setSpeed(self, speed):
        self._speed = speed

    def getPanels(self):
        return self._panels

    def setPanels(self, panels):
        self._panels = panels

    def getFacingLeft(self):
        return self._facingLeft

    def setFacingLeft(self, facingLeft):
        self._facingLeft = facingLeft

    # ------------- Drawing of every frame -------------
    # Draw the backdrop and the parts that move at now (seconds). The backdrop is built again when
    # the window changes its size in design units.
    def draw(self, screen, now):
        size = screen.getRect().size
        if self._backdrop is None or self._size != size:
            self._buildBackdrop(size)

        screen.blit(self._backdrop, (0, 0), cache=True)

        # Range rings under the convoy, shots over it and the helicopter above everything
        machines = self._machinePositions(now)
        self._drawAlerts(screen, machines)
        for kind, point in machines:
            sprite = self._smallIcons[kind]
            screen.blit(sprite, sprite.get_rect(center=point), cache=True)

        self._drawShots(screen, machines, now)
        self._drawHelicopter(screen, now)

    # Translucent card behind the title and the controls of a menu, with the gold corners of a
    # field map frame. A card is built once for each size.
    def drawPanel(self, screen, rect):
        key = (rect.width, rect.height)
        if key not in self._panels:
            self._panels[key] = self._buildPanel(rect.width, rect.height)

        screen.blit(self._panels[key], rect.topleft, cache=True)

    # Title of a menu screen in gold, with a dark outline, a shadow and a divider under it.
    def drawTitle(self, screen, font, text, center):
        x, y = center
        shadow = font.render(text, True, (14, 12, 10))
        outline = font.render(text, True, (58, 40, 22))
        title = font.render(text, True, (246, 198, 98))

        screen.blit(shadow, shadow.getRect(center=(x + 3, y + 4)))
        for offsetX, offsetY in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            screen.blit(outline, outline.getRect(center=(x + offsetX, y + offsetY)))
        screen.blit(title, title.getRect(center=center))

        # Divider: two lines with a diamond in the middle
        halfWidth = title.getWidth() // 2 + 30
        lineY = y + 38
        screen.line((150, 122, 70), (x - halfWidth, lineY), (x - 14, lineY), 2)
        screen.line((150, 122, 70), (x + 14, lineY), (x + halfWidth, lineY), 2)
        screen.polygon((246, 198, 98), [(x, lineY - 6), (x + 6, lineY), (x, lineY + 6), (x - 6, lineY)])

    # Row of the start screen: the three soldiers of the player against the three machines of the
    # convoy, facing each other around a "VS".
    def drawVersus(self, screen, font, center):
        x, y = center
        text = font.render("VS", True, (246, 198, 98))
        screen.blit(text, text.getRect(center=center))

        position = x - 36
        for kind in ("infantry", "sniper", "artillery"):
            sprite = self._smallIcons[kind]
            rect = sprite.get_rect(midright=(position, y))
            screen.blit(sprite, rect, cache=True)
            position = rect.left - 12

        position = x + 36
        for kind in ("tank", "truck", "robot"):
            sprite = self._facingLeft[kind]
            rect = sprite.get_rect(midleft=(position, y))
            screen.blit(sprite, rect, cache=True)
            position = rect.right + 12

    # Machines of the convoy that are on the visible route at now: (kind, point). The convoy enters
    # from the left, leaves on the right and comes back after a short pause.
    def _machinePositions(self, now):
        totalLength = self._routeLengths[-1]
        loopLength = totalLength + self._spacing * len(self._formation) + 240
        head = (now * self._speed) % loopLength

        machines = []
        for index in range(len(self._formation)):
            distance = head - index * self._spacing
            if 0 <= distance <= totalLength:
                point = self._pointAt(distance)

                # The wheels and legs bounce a little on the rough ground
                bounce = round(math.sin(now * 9 + index * 1.7))
                machines.append((self._formation[index], (round(point[0]), round(point[1]) + bounce)))
        return machines

    # Towers whose range reaches the convoy: an amber ring, as in the match.
    def _drawAlerts(self, screen, machines):
        for tower in self._towers:
            if self._towerTarget(tower, machines) is not None:
                screen.circle((255, 170, 80), tower["position"], tower["range"], width=2)

    # Every tower with the convoy in range fires at the nearest machine once per interval.
    def _drawShots(self, screen, machines, now):
        for tower in self._towers:
            target = self._towerTarget(tower, machines)
            if target is not None:
                age = (now + tower["phase"]) % tower["interval"]
                if age < 0.08:
                    screen.circle((255, 200, 90), tower["muzzle"], 3)

                if tower["kind"] == "sniper":
                    self._drawSniperShot(screen, tower["muzzle"], target, age)
                else:
                    self._drawTracer(screen, tower["muzzle"], target, age)

    # Nearest machine whose distance to the tower is within its range, or None.
    def _towerTarget(self, tower, machines):
        target = None
        targetDistance = 0
        for kind, point in machines:
            distance = math.dist(tower["position"], point)
            if distance <= tower["range"] and (target is None or distance < targetDistance):
                target = point
                targetDistance = distance
        return target

    # Infantry shot: a short amber tracer that flies to the target and a small flash where it hits.
    def _drawTracer(self, screen, start, end, age):
        travelTime = 0.18
        if age < travelTime:
            head = self._lerp(start, end, age / travelTime)
            tail = self._lerp(start, end, max(0, age - 0.06) / travelTime)
            screen.line((255, 214, 96), tail, head, 2)
            screen.circle((255, 248, 214), head, 2)
        elif age < travelTime + 0.18:
            progress = (age - travelTime) / 0.18
            screen.circle((255, 226, 120), end, round(3 + 5 * progress), width=1)

    # Sniper shot: an instant blue-white line that fades, with a ring where it hits.
    def _drawSniperShot(self, screen, start, end, age):
        duration = 0.3
        if age < duration:
            progress = age / duration
            color = self._mixColor((240, 250, 255), (90, 140, 200), progress)
            screen.line(color, start, end, max(1, round(3 * (1 - progress))))
            screen.circle((180, 220, 255), end, round(4 + 8 * progress), width=2)

    # Helicopter crossing the sky from right to left (its sprite faces left) for part of every period.
    def _drawHelicopter(self, screen, now):
        width, height = self._size
        period = 22
        flightTime = 10
        age = now % period
        if age > flightTime:
            return

        progress = age / flightTime
        x = round(width + 40 - (width + 80) * progress)
        y = round(height * 0.075 + math.sin(now * 2.2) * 3)
        sprite = self._smallIcons["helicopter"]
        screen.blit(sprite, sprite.get_rect(center=(x, y)), cache=True)

        # Spinning rotor: a pale blade that flickers over the sprite
        if int(now * 18) % 2 == 0:
            screen.line((214, 218, 226), (x - 16, y - 8), (x + 8, y - 8), 1)

    # ------------- Backdrop, built once per window size -------------
    # Build the cached backdrop for a window of size (design units) and the layout of the route and
    # the towers that the moving parts follow.
    def _buildBackdrop(self, size):
        width, height = size
        rng = random.Random(53)
        backdrop = pygame.Surface((width, height))
        self._size = size

        # Layout: the route of the convoy, a maze around it and the elevated network with the towers
        self._route = self._routePoints(width, height)
        self._routeLengths = self._measureRoute(self._route)
        corridors, mazeNodes = self._mazeLayout(width, height, rng)
        elevatedPositions = self._elevatedPositions(width, height)
        self._towers = self._towerLayout(elevatedPositions, height)

        # Ground and graphs with the pieces of the game map, then the dusk over all of them
        self._paintTerrain(backdrop, rng)
        for start, end in corridors:
            self._paintCorridor(backdrop, start, end)
        for first, second, linkType in self._elevatedLinks():
            self._paintLink(backdrop, elevatedPositions[first], elevatedPositions[second], linkType)
        for node in mazeNodes:
            pygame.draw.circle(backdrop, (44, 37, 40), node, 8)
            pygame.draw.circle(backdrop, (242, 138, 156), node, 5)
        for name, nodeType in (("base", "BASE"), ("west", "NORMAL"), ("center", "NORMAL"), ("east", "NORMAL")):
            self._paintElevatedNode(backdrop, elevatedPositions[name], nodeType)

        dusk = pygame.Surface((width, height), pygame.SRCALPHA)
        dusk.fill((12, 16, 30, 140))
        backdrop.blit(dusk, (0, 0))

        # Over the dusk: the grid of a military map, the planned route and the watchtowers
        self._paintGrid(backdrop)
        self._paintRoute(backdrop)
        for tower in self._towers:
            self._paintRange(backdrop, tower)
        for tower in self._towers:
            self._paintTower(backdrop, tower)

        self._paintVignette(backdrop)
        self._backdrop = backdrop

    # Bends of the convoy route in the lower part of the window, so the menus do not cover it.
    def _routePoints(self, width, height):
        fractions = ((-0.06, 0.70), (0.07, 0.71), (0.19, 0.80), (0.33, 0.89), (0.50, 0.86),
                     (0.66, 0.91), (0.80, 0.83), (0.92, 0.74), (1.06, 0.73))
        points = []
        for fractionX, fractionY in fractions:
            points.append((round(width * fractionX), round(height * fractionY)))
        return points

    # Distance along route at each of its points.
    def _measureRoute(self, route):
        lengths = [0]
        for index in range(1, len(route)):
            lengths.append(lengths[-1] + math.dist(route[index - 1], route[index]))
        return lengths

    # Point of the route at distance from its start.
    def _pointAt(self, distance):
        for index in range(1, len(self._route)):
            if distance <= self._routeLengths[index]:
                segmentLength = self._routeLengths[index] - self._routeLengths[index - 1]
                progress = 0
                if segmentLength > 0:
                    progress = (distance - self._routeLengths[index - 1]) / segmentLength
                return self._lerp(self._route[index - 1], self._route[index], progress)
        return self._route[-1]

    # Corridors of a decorative maze: a jittered grid in the upper part joined by random corridors,
    # plus the route of the convoy, whose bends also join the grid. Return (corridors, nodes).
    def _mazeLayout(self, width, height, rng):
        columns = 9
        rows = 5
        grid = []
        for row in range(rows):
            line = []
            for column in range(columns):
                x = width * (0.05 + column * 0.1125) + rng.randint(-18, 18)
                y = height * (0.10 + row * 0.12) + rng.randint(-14, 14)
                line.append((round(x), round(y)))
            grid.append(line)

        corridors = []
        gridNodes = []
        for row in range(rows):
            for column in range(columns):
                gridNodes.append(grid[row][column])
                if column + 1 < columns and rng.random() < 0.72:
                    corridors.append((grid[row][column], grid[row][column + 1]))
                if row + 1 < rows and rng.random() < 0.5:
                    corridors.append((grid[row][column], grid[row + 1][column]))

        nodes = list(gridNodes)
        for index in range(len(self._route) - 1):
            corridors.append((self._route[index], self._route[index + 1]))
        for index in range(1, len(self._route) - 1):
            corridors.append((self._route[index], self._nearest(self._route[index], gridNodes)))
            nodes.append(self._route[index])
        return corridors, nodes

    # Point of candidates nearest to point.
    def _nearest(self, point, candidates):
        nearest = candidates[0]
        for candidate in candidates:
            if math.dist(point, candidate) < math.dist(point, nearest):
                nearest = candidate
        return nearest

    # Positions of the elevated network: the base, three plain positions and four watchtowers next to
    # the route, outside the cards of the menus.
    def _elevatedPositions(self, width, height):
        fractions = {
            "base": (0.05, 0.38), "west": (0.21, 0.66), "center": (0.50, 0.73), "east": (0.96, 0.40),
            "tower1": (0.12, 0.60), "tower2": (0.36, 0.755), "tower3": (0.63, 0.765), "tower4": (0.89, 0.62),
        }
        positions = {}
        for name, (fractionX, fractionY) in fractions.items():
            positions[name] = (round(width * fractionX), round(height * fractionY))
        return positions

    # Paths and bridges of the elevated network: (first position, second position, type).
    def _elevatedLinks(self):
        return [
            ("base", "tower1", "path"), ("tower1", "west", "path"), ("west", "tower2", "bridge"),
            ("tower2", "center", "path"), ("center", "tower3", "bridge"), ("tower3", "tower4", "path"),
            ("tower4", "east", "path"),
        ]

    # One dictionary per watchtower. Its range reaches a little beyond the closest point of the route,
    # whatever the shape of the window, so the convoy always passes inside it.
    def _towerLayout(self, positions, height):
        settings = (
            ("tower1", "infantry", ["infantry", "artillery"]),
            ("tower2", "sniper", ["sniper", "infantry", "sniper"]),
            ("tower3", "infantry", ["infantry", "infantry"]),
            ("tower4", "sniper", ["sniper", "artillery", "infantry"]),
        )
        towers = []
        for index in range(len(settings)):
            name, kind, soldiers = settings[index]
            x, y = positions[name]

            interval = 0.8
            if kind == "sniper":
                interval = 1.4

            towers.append({
                "position": (x, y),
                "range": round(self._distanceToRoute((x, y)) + height * 0.05),
                "muzzle": (x - 8, y - 38),
                "kind": kind,
                "soldiers": soldiers,
                "interval": interval,
                "phase": index * 0.37,
            })
        return towers

    # Shortest distance from point to the route.
    def _distanceToRoute(self, point):
        shortest = None
        for index in range(len(self._route) - 1):
            distance = self._distanceToSegment(point, self._route[index], self._route[index + 1])
            if shortest is None or distance < shortest:
                shortest = distance
        return shortest

    def _distanceToSegment(self, point, start, end):
        deltaX = end[0] - start[0]
        deltaY = end[1] - start[1]
        lengthSquared = deltaX * deltaX + deltaY * deltaY

        progress = 0
        if lengthSquared > 0:
            progress = ((point[0] - start[0]) * deltaX + (point[1] - start[1]) * deltaY) / lengthSquared
            progress = max(0, min(1, progress))
        return math.dist(point, (start[0] + deltaX * progress, start[1] + deltaY * progress))

    # Ground of the game map, built at half size and scaled, with groves of trees and bushes.
    def _paintTerrain(self, backdrop, rng):
        width, height = backdrop.get_size()
        ground = self._parts["ground"]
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

        for _ in range(field.get_width() * field.get_height() // 2600):
            center = (rng.randrange(field.get_width()), rng.randrange(field.get_height()))
            for _ in range(rng.randint(2, 6)):
                position = (center[0] + rng.randint(-15, 15), center[1] + rng.randint(-11, 11))
                field.blit(self._parts[rng.choice(("tree", "tree", "bush"))], position)

        pygame.transform.scale(field, (width, height), backdrop)

    # Maze corridor with the look of the game map: a dark trench with earth stamps and marks.
    def _paintCorridor(self, surface, start, end):
        pygame.draw.line(surface, (49, 39, 31), start, end, 15)

        stamp = self._parts["MAZE"]
        steps = max(1, math.ceil(math.dist(start, end) / 5))
        for step in range(steps + 1):
            x, y = self._lerp(start, end, step / steps)
            surface.blit(stamp, (x - 5, y - 5))
            if step % 3 == 0:
                surface.fill((111, 84, 56), (x - 1, y, 3, 2))

    # Elevated path (narrow, light dots) or bridge (wide, dark planks), as on the game map.
    def _paintLink(self, surface, start, end, linkType):
        lineWidth = 7
        dotColor = (205, 171, 128)
        dotEvery = 4
        if linkType == "bridge":
            lineWidth = 12
            dotColor = (145, 108, 69)
            dotEvery = 2

        pygame.draw.line(surface, (90, 68, 48), start, end, lineWidth)
        stamp = self._parts["ELEVATED"]
        steps = max(1, math.ceil(math.dist(start, end) / 5))
        for step in range(steps + 1):
            x, y = self._lerp(start, end, step / steps)
            surface.blit(stamp, (x - 5, y - 5))
            if step % dotEvery == 0:
                pygame.draw.circle(surface, dotColor, (x, y), 2)

    # Elevated vertex: a light square on a dark ring, gold for the base.
    def _paintElevatedNode(self, surface, point, nodeType):
        x, y = point
        color = (132, 214, 227)
        if nodeType == "BASE":
            color = (252, 199, 88)

        pygame.draw.circle(surface, (44, 37, 40), point, 9)
        surface.fill(color, (x - 6, y - 6, 12, 12))
        surface.fill((77, 87, 92), (x - 2, y - 2, 4, 6))

    # Faint grid of a military map, with crosses at the major intersections.
    def _paintGrid(self, backdrop):
        width, height = backdrop.get_size()
        grid = pygame.Surface((width, height), pygame.SRCALPHA)
        for x in range(0, width, 40):
            alpha = 16
            if x % 200 == 0:
                alpha = 34
            pygame.draw.line(grid, (196, 220, 200, alpha), (x, 0), (x, height))
        for y in range(0, height, 40):
            alpha = 16
            if y % 200 == 0:
                alpha = 34
            pygame.draw.line(grid, (196, 220, 200, alpha), (0, y), (width, y))

        for x in range(200, width, 200):
            for y in range(200, height, 200):
                pygame.draw.line(grid, (222, 190, 125, 90), (x - 6, y), (x + 6, y))
                pygame.draw.line(grid, (222, 190, 125, 90), (x, y - 6), (x, y + 6))
        backdrop.blit(grid, (0, 0))

    # Planned route of the convoy: a soft orange band with dashes along it.
    def _paintRoute(self, backdrop):
        width, height = backdrop.get_size()
        overlay = pygame.Surface((width, height), pygame.SRCALPHA)
        pygame.draw.lines(overlay, (255, 140, 66, 110), False, self._route, 6)

        totalLength = self._routeLengths[-1]
        distance = 0
        while distance < totalLength:
            start = self._pointAt(distance)
            end = self._pointAt(min(totalLength, distance + 9))
            pygame.draw.line(overlay, (255, 196, 128, 210), start, end, 2)
            distance += 18
        backdrop.blit(overlay, (0, 0))

    # Dotted circle of the range of a tower, as in the match.
    def _paintRange(self, surface, tower):
        x, y = tower["position"]
        radius = tower["range"]
        dotCount = max(12, min(240, int(2 * math.pi * radius / 7)))
        for dotIndex in range(dotCount):
            angle = 2 * math.pi * dotIndex / dotCount
            dot = (round(x + math.cos(angle) * radius), round(y + math.sin(angle) * radius))
            pygame.draw.circle(surface, (98, 194, 161), dot, 2)

    # Watchtower sprite on its position with its soldiers behind the battlements and a shadow.
    def _paintTower(self, surface, tower):
        x, y = tower["position"]
        sprite = self._icons["tower"]
        towerRect = sprite.get_rect(midbottom=(x, y + 6))

        shadow = pygame.Surface((towerRect.width + 12, 12), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 110), shadow.get_rect())
        surface.blit(shadow, shadow.get_rect(center=(towerRect.centerx + 3, towerRect.bottom - 2)))

        # Soldiers first, so the battlements cover their legs
        soldiers = tower["soldiers"]
        for slot in range(len(soldiers)):
            soldier = self._tinyIcons[soldiers[slot]]
            surface.blit(soldier, soldier.get_rect(bottomleft=(towerRect.left + 1 + slot * 13, towerRect.top + 6)))
        surface.blit(sprite, towerRect)

    # Edges darker than the centre, so the eye goes to the menu.
    def _paintVignette(self, backdrop):
        width, height = backdrop.get_size()
        vignette = pygame.Surface((width, height), pygame.SRCALPHA)
        bands = 30
        bandWidth = 6
        for band in range(bands):
            alpha = round(170 * (1 - band / bands) ** 2)
            inset = band * bandWidth
            pygame.draw.rect(vignette, (4, 6, 10, alpha),
                             (inset, inset, width - 2 * inset, height - 2 * inset), bandWidth)
        backdrop.blit(vignette, (0, 0))

    # Card of width x height: a soft shadow, a dark translucent body, a thin border and gold corners.
    def _buildPanel(self, width, height):
        panel = pygame.Surface((width, height + 4), pygame.SRCALPHA)
        pygame.draw.rect(panel, (0, 0, 0, 90), (0, 4, width, height), border_radius=12)
        pygame.draw.rect(panel, (16, 18, 26, 214), (0, 0, width, height), border_radius=12)
        pygame.draw.rect(panel, (222, 190, 125, 110), (0, 0, width, height), 1, border_radius=12)

        gold = (246, 198, 98)
        length = 22
        inset = 7
        corners = (
            (inset, inset, 1, 1),
            (width - 1 - inset, inset, -1, 1),
            (inset, height - 1 - inset, 1, -1),
            (width - 1 - inset, height - 1 - inset, -1, -1),
        )
        for x, y, directionX, directionY in corners:
            pygame.draw.line(panel, gold, (x, y), (x + directionX * length, y), 2)
            pygame.draw.line(panel, gold, (x, y), (x, y + directionY * length), 2)
        return panel

    def _lerp(self, start, end, progress):
        return (round(start[0] + (end[0] - start[0]) * progress),
                round(start[1] + (end[1] - start[1]) * progress))

    def _mixColor(self, first, second, progress):
        color = []
        for index in range(3):
            color.append(round(first[index] + (second[index] - first[index]) * progress))
        return tuple(color)
