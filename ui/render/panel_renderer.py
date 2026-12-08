import pygame

# Draws the side panel of the "game" screen (map editor or shop) and the small planning
# message over the map. It only reads the state it receives; the buttons are drawn by Game.
# The soldier and coin images are small pixel-art sprites built here, so no image files are needed.
class PanelRenderer:
    def __init__(self, titleFont, textFont, smallFont):
        self._titleFont = titleFont   # panel title
        self._textFont = textFont     # statuses, instructions and results
        self._smallFont = smallFont   # planning message and prices
        # Name shown for each soldier kind
        self._kindNames = {"infantry": "Infantería", "sniper": "Francotirador", "artillery": "Artillero"}
        self._icons = {}              # kind -> large sprite ; "coin" -> coin of the budget
        self._smallIcons = {}         # kind -> small sprite (shop and inventory) ; "coin" -> coin of the prices
        self._tinyIcons = {}          # kind -> soldier standing on a tower of the map ; "reserved" -> silhouette of a reserved place
        self._buildIcons()

    def getTitleFont(self):
        return self._titleFont

    def setTitleFont(self, titleFont):
        self._titleFont = titleFont

    def getTextFont(self):
        return self._textFont

    def setTextFont(self, textFont):
        self._textFont = textFont

    def getSmallFont(self):
        return self._smallFont

    def setSmallFont(self, smallFont):
        self._smallFont = smallFont

    def getKindNames(self):
        return self._kindNames

    def setKindNames(self, kindNames):
        self._kindNames = kindNames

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

    # Panel of the map editor. editMode: "select", "MAZE", "ELEVATED" or "finished".
    def drawEditor(self, screen, panel, editMode, errorMessage):
        screen.fill((30, 28, 42), panel)
        x = panel.left + 16
        screen.blit(self._titleFont.render("Editor de mapa", True, (248, 237, 208)), (x, 26))

        statuses = {
            "select": "Selecciona un grafo",
            "MAZE": "Editando el laberinto",
            "ELEVATED": "Editando el grafo elevado",
            "finished": "Creación finalizada",
        }
        screen.blit(self._textFont.render(statuses[editMode], True, (246, 198, 98)), (x, 75))

        # Editor instructions sit between the heading and the centred graph controls.
        y = 116
        if editMode in ("MAZE", "ELEVATED"):
            y = self._drawText(screen, panel, "Clic: crear nodo. Arrastra entre nodos para editar su arista. "
                               "Doble clic y arrastra: mover nodo. R: eliminar nodo. Esc: cancelar.", y, font=self._smallFont) + 10
        if editMode == "MAZE":
            self._drawText(screen, panel, "Sobre un nodo, pulsa I para marcar IN u O para marcar OUT.", y, font=self._smallFont)
        if editMode == "ELEVATED":
            self._drawText(
                screen, panel,
                "Sobre un nodo pulsa B: base, C: candidato, T: tránsito o H: helipuerto. "
                "El círculo es su radio RV y vigila los corredores cuyo punto blanco queda dentro.",
                y, (190, 186, 178), self._smallFont,
            )
        if errorMessage:
            self._drawText(screen, panel, errorMessage, panel.centery + 180, (255, 152, 143))

    # Card at the top of the map with the result of the tower planning: only the colour legend
    # of the map, or a warning when no tower was chosen.
    def drawPlanning(self, screen, mapArea, planner):
        width = min(mapArea.width - 32, 760)
        left = mapArea.centerx - width // 2
        padding = 12
        towerLabels = planner.getTowerLabels()

        # Nothing chosen: a short warning card
        if not towerLabels:
            message = ("Ningún punto medio de un corredor (punto blanco) está dentro del radio RV "
                       "de una posición alcanzable desde la base.")
            rows = self._wrapLines(self._smallFont, message, width - 2 * padding)
            box = pygame.Rect(left, mapArea.top + 10, width, 40 + len(rows) * self._smallFont.getLineSize() + padding)
            self._drawCard(screen, box, (226, 84, 62))
            screen.circle((226, 84, 62), (box.left + padding + 9, box.top + padding + 10), 9)
            screen.blit(self._smallFont.render("!", True, (255, 255, 255)), (box.left + padding + 7, box.top + padding + 3))
            title = self._textFont.render("Sin torres elegidas", True, (255, 152, 143))
            screen.blit(title, (box.left + padding + 26, box.top + padding + 1))
            y = box.top + 40
            for row in rows:
                screen.blit(self._smallFont.render(row, True, (224, 221, 215)), (box.left + padding, y))
                y += self._smallFont.getLineSize()
            return

        # Legend of the map colours; the card is as wide as its content and centred on the map
        legend = (
            ("line", (235, 35, 45), f"Árbol TE ({len(planner.getSupplyTree())} aristas)"),
            ("line", (176, 102, 255), f"Vigilados"),
            ("circle", (132, 214, 227), "Radio RV"),
            ("dot", (245, 240, 225), "Punto medio"),
        )
        legendWidth = 0
        for _, _, description in legend:
            legendWidth += 24 + self._smallFont.size(description)[0] + 18
        legendWidth -= 18

        box = pygame.Rect(0, mapArea.top + 10, legendWidth + 2 * padding, 18 + 2 * padding)
        box.centerx = mapArea.centerx
        self._drawCard(screen, box, (222, 190, 125))

        y = box.top + padding
        x = box.left + padding
        for shape, color, description in legend:
            if shape == "line":
                screen.line(color, (x, y + 8), (x + 18, y + 8), 4)
            elif shape == "circle":
                screen.circle(color, (x + 9, y + 8), 7, width=1)
            else:
                screen.circle((44, 37, 40), (x + 9, y + 8), 4)
                screen.circle(color, (x + 9, y + 8), 2)
            surface = self._smallFont.render(description, True, (190, 186, 178))
            screen.blit(surface, (x + 24, y + 1))
            x += 24 + surface.getWidth() + 18

    # Rounded card with a soft shadow and a thin border of accent colour.
    def _drawCard(self, screen, box, accent):
        shadow = pygame.Surface((box.width, box.height), pygame.SRCALPHA)
        pygame.draw.rect(shadow, (0, 0, 0, 90), shadow.get_rect(), border_radius=10)
        screen.blit(shadow, (box.left, box.top + 3))

        background = pygame.Surface(box.size, pygame.SRCALPHA)
        pygame.draw.rect(background, (24, 22, 34, 232), background.get_rect(), border_radius=10)
        screen.blit(background, box)
        screen.rect(accent, box, width=1, border_radius=10)

    def inventorySlotRect(self, panel, inventoryTop, index):
        column = index % 6
        row = index // 6
        x = panel.left + 16 + column * 41
        y = inventoryTop + 26 + row * 32
        return pygame.Rect(x, y, 36, 30)

    def drawMessageBox(self, screen, message, top=500, topRight=False):
        bounds = screen.getRect()
        padding = 16
        maxWidth = min(600, bounds.width - 4 * padding)
        rows = []
        for paragraph in message.splitlines():
            rows.extend(self._wrapLines(self._textFont, paragraph, maxWidth))
        if not rows:
            return

        textWidth = 0
        for row in rows:
            textWidth = max(textWidth, self._textFont.size(row)[0])
        lineHeight = self._textFont.getLineSize()
        box = pygame.Rect(0, top, textWidth + 2 * padding, len(rows) * lineHeight + 2 * padding)
        if topRight:
            box.topright = (bounds.right - padding, bounds.top + padding)
        else:
            box.centerx = bounds.centerx
        self._drawCard(screen, box, (222, 190, 125))
        y = box.top + padding
        for row in rows:
            surface = self._textFont.render(row, True, (248, 237, 208))
            screen.blit(surface, surface.getRect(midtop=(box.centerx, y)))
            y += lineHeight

    # Compact shop for deployment and play: budget, soldier cards, inventory and helicopter status.
    # shopRows maps each kind to its card; Game positions the purchase and transport buttons.
    def drawShop(self, screen, panel, resourceManager, shopRows, inventoryTop, errorMessage,
                 selectedSoldiers, selectedTower, deploymentManager, helicopterInfoY, matchTime=None,
                 selectedTowerSoldiers=None, selectedSourceTower=None):
        screen.fill((30, 28, 42), panel)
        x = panel.left + 16
        cardWidth = panel.width - 32
        title = "Tienda"
        if matchTime is not None:
            title = "Partida · " + self.formatTime(matchTime)
        screen.blit(self._titleFont.render(title, True, (248, 237, 208)), (x, 20))

        # Budget with its coin
        money = resourceManager.getAvailableMoney()
        screen.blit(self._icons["coin"], (x, 60))
        amount = self._titleFont.render(f"{money:g}", True, (246, 198, 98))
        screen.blit(amount, (x + 28, 59))
        screen.blit(self._smallFont.render("disponibles", True, (246, 198, 98)), (x + 34 + amount.getWidth(), 67))
        reserved = self._smallFont.render(f"Reservado: {resourceManager.getReservedMoney():g}", True, (150, 146, 140))
        screen.blit(reserved, (x, 86))

        # One card per kind: image, name and price
        costs = resourceManager.getCosts()
        for kind, top in shopRows.items():
            card = pygame.Rect(x, top, cardWidth, 46)
            screen.rect((42, 39, 58), card, border_radius=8)
            screen.blit(self._smallIcons[kind], (card.left + 6, card.top + 9))
            screen.blit(self._smallFont.render(self._kindNames[kind], True, (248, 237, 208)), (card.left + 38, card.top + 7))

            priceColor = (246, 198, 98)
            if costs[kind] > money:
                priceColor = (255, 152, 143)
            screen.blit(self._smallIcons["coin"], (card.left + 38, card.top + 26))
            screen.blit(self._smallFont.render(f"{costs[kind]:g}", True, priceColor), (card.left + 54, card.top + 25))

        # Inventory: one small image per soldier waiting at the base
        inventory = resourceManager.getInventory()
        if len(inventory) == 0:
            header = self._textFont.render(f"Inventario", True, (246, 198, 98))
        else:
            header = self._textFont.render(f"Inventario ({len(inventory)})", True, (246, 198, 98))
        screen.blit(header, (x, inventoryTop))

        y = inventoryTop + 26
        if not inventory:
            y = self._drawText(screen, panel, "Compra soldados para enviarlos a las torres.", y, (150, 146, 140), self._smallFont)
        else:
            column = 0
            for index in range(len(inventory)):
                soldier = inventory[index]
                slotRect = self.inventorySlotRect(panel, inventoryTop, index)
                if index in selectedSoldiers:
                    screen.rect((71, 68, 95), slotRect, border_radius=4)
                    screen.rect((246, 198, 98), slotRect, width=2, border_radius=4)
                else:
                    screen.rect((55, 51, 66), slotRect, width=1, border_radius=4)
                screen.blit(self._smallIcons[soldier.getKind()], (slotRect.left + 6, slotRect.top + 1))
                column += 1
                if column == 6:
                    column = 0
                    y += 32
            if column > 0:
                y += 32

        if selectedTowerSoldiers is None:
            selectedTowerSoldiers = []
        selectionText = "Seleccionados: " + str(len(selectedSoldiers)) + " · Torre: "
        if selectedTowerSoldiers:
            selectionText = ("Traslado: " + str(len(selectedTowerSoldiers)) + " desde " +
                             str(selectedSourceTower) + " · destino: ")
            if selectedTower is None:
                selectionText += "elige una torre"
            else:
                selectionText += str(selectedTower)
        elif selectedTower is None:
            selectionText += "Elige una torre en el mapa"
        else:
            selectionText += str(selectedTower)
        self._drawText(screen, panel, selectionText, y + 2, (224, 221, 215), self._smallFont)
        self._drawText(screen, panel, "Para mover soldados, selecciónalos en la torre, elige destino y transporte.",
                       y + 24, (150, 146, 140), self._smallFont)

        # Helicopter: flights left, cost per flight and whether it is flying
        if deploymentManager is not None:
            helicopter = deploymentManager.getHelicopter()
            status = "En tierra"
            statusColor = (150, 146, 140)
            if deploymentManager.isHelicopterBusy():
                status = "En vuelo"
                statusColor = (246, 198, 98)

            screen.blit(self._smallIcons["helicopter"], (x, helicopterInfoY + 2))
            helicopterText = f"Vuelos: {helicopter.getRemainingUses():g} · {helicopter.getCost():g} por vuelo"
            screen.blit(self._smallFont.render(helicopterText, True, (190, 186, 178)), (x + 30, helicopterInfoY + 2))
            screen.blit(self._smallFont.render(status, True, statusColor), (x + 30, helicopterInfoY + 20))

        if errorMessage:
            self._drawText(screen, panel, errorMessage, panel.bottom - 80, (255, 152, 143), self._smallFont)

    # Draw tower status and each soldier's effective range during the match.
    # convoyDecision: why the convoy chose its last corridor (the UI must explain route changes).
    # convoyFormation: live machines of each kind and resistance of the convoy (ConvoyManager.getFormation).
    def drawMatch(self, screen, panel, elapsedTime, towers, errorMessage, convoyFormation=None, convoyDecision="",
                  lastAttack=""):
        screen.fill((30, 28, 42), panel)
        x = panel.left + 16
        screen.blit(self._titleFont.render("Partida", True, (248, 237, 208)), (x, 20))

        timeText = self.formatTime(elapsedTime)
        screen.blit(self._textFont.render("Tiempo: " + timeText, True, (246, 198, 98)), (x, 66))

        oldClip = screen.getClip()
        screen.setClip(panel)
        y = 108
        if convoyFormation is not None:
            y = self._drawConvoyCard(screen, pygame.Rect(x, 100, panel.width - 32, 112), convoyFormation) + 10
        if convoyDecision:
            y = self._drawText(screen, panel, convoyDecision, y, (255, 179, 104), self._smallFont) + 12
        # Last attack of the towers (section 13: the UI explains what happened)
        if lastAttack:
            y = self._drawText(screen, panel, "Último ataque: " + lastAttack, y, (246, 222, 140), self._smallFont) + 12
        for tower in towers:
            soldiers = tower.getSoldiers()
            cardHeight = 38 + len(soldiers) * 22
            card = pygame.Rect(x, y, panel.width - 32, cardHeight)
            screen.rect((42, 39, 58), card, border_radius=8)
            label = tower.getVertexLabel()
            title = label + "  ·  z = " + format(tower.getHeight(), "g") + " m"
            screen.blit(self._smallFont.render(title, True, (248, 237, 208)), (card.left + 8, card.top + 4))

            for index in range(len(soldiers)):
                soldier = soldiers[index]
                rowY = card.top + 24 + index * 22
                screen.blit(self._smallIcons[soldier.getKind()], (card.left + 8, rowY))
                kindName = self._kindNames[soldier.getKind()]
                text = kindName + "  ·  Ref: "
                effectiveRange = soldier.getEffectiveRange()
                if effectiveRange is None:
                    text += "sin calcular"
                else:
                    text += format(effectiveRange, ".1f") + " m"
                screen.blit(self._smallFont.render(text, True, (190, 210, 200)), (card.left + 36, rowY + 2))
            y += cardHeight + 8

        screen.setClip(oldClip)
        if errorMessage:
            self._drawText(screen, panel, errorMessage, 640, (255, 152, 143), self._smallFont)

    # Card of the enemy convoy: one column per machine kind with its sprite and live count, and the
    # bar of the total resistance. Return the y under the card.
    def _drawConvoyCard(self, screen, card, formation):
        screen.rect((52, 34, 36), card, border_radius=8)
        screen.rect((236, 64, 52), card, width=1, border_radius=8)
        screen.blit(self._smallFont.render("Convoy enemigo", True, (255, 196, 186)), (card.left + 8, card.top + 5))

        # Columns: sprites aligned at the bottom, count under each one
        kindNames = {"tank": "Tanques", "truck": "Camiones", "robot": "Robots"}
        columnWidth = card.width // 3
        spriteBottom = card.top + 48
        index = 0
        for kind in ("tank", "truck", "robot"):
            centerX = card.left + columnWidth * index + columnWidth // 2
            sprite = self._smallIcons[kind]
            count = formation["counts"][kind]
            if count == 0:
                sprite = sprite.copy()
                sprite.set_alpha(70)
            screen.blit(sprite, sprite.get_rect(midbottom=(centerX, spriteBottom)))

            # Live count, then the name of the kind in a dimmer colour
            countText = self._smallFont.render("x" + str(count), True, (255, 230, 220))
            screen.blit(countText, countText.getRect(midtop=(centerX, spriteBottom + 3)))
            nameText = self._smallFont.render(kindNames[kind], True, (176, 160, 156))
            screen.blit(nameText, nameText.getRect(midtop=(centerX, spriteBottom + 19)))
            index += 1

        # Resistance of the whole convoy: green, then yellow and red as it gets damaged
        bar = pygame.Rect(card.left + 8, card.bottom - 15, card.width - 16, 8)
        fraction, color = self.getResistanceStyle(formation)
        screen.rect((30, 22, 24), bar, border_radius=4)
        filled = pygame.Rect(bar.left, bar.top, round(bar.width * fraction), bar.height)
        if filled.width > 0:
            screen.rect(color, filled, border_radius=4)

        return card.bottom

    # (fraction, colour) of the resistance bar of the convoy: green, then yellow and red as it gets
    # damaged. Shared by the card of the panel and the plate of the convoy on the map.
    def getResistanceStyle(self, formation):
        fraction = 0
        if formation["maxResistance"] > 0:
            fraction = formation["resistance"] / formation["maxResistance"]

        color = (120, 200, 90)
        if fraction <= 0.25:
            color = (226, 72, 60)
        elif fraction <= 0.5:
            color = (240, 190, 70)
        return fraction, color

    # Seconds as "mm:ss", for the match panel and the result screen.
    def formatTime(self, elapsedTime):
        minutes = int(elapsedTime // 60)
        seconds = int(elapsedTime % 60)
        return str(minutes).zfill(2) + ":" + str(seconds).zfill(2)

    # Draw message wrapped to the width of the panel; return the y under the last line.
    def _drawText(self, screen, panel, message, y, color=(224, 221, 215), font=None):
        if font is None:
            font = self._textFont

        x = panel.left + 16
        for row in self._wrapLines(font, message, panel.right - x - 16):
            screen.blit(font.render(row, True, color), (x, y))
            y += font.getLineSize()
        return y

    # Split message into rows that fit in maxWidth pixels with font.
    def _wrapLines(self, font, message, maxWidth):
        rows = []
        line = ""
        for word in message.split():
            candidate = (line + " " + word).strip()
            if line and font.size(candidate)[0] > maxWidth:
                rows.append(line)
                line = word
            else:
                line = candidate

        rows.append(line)
        return rows

    # ------------- Sprites -------------
    def _buildIcons(self):
        sprites = {
            "infantry": self._infantryPixels(),
            "sniper": self._sniperPixels(),
            "artillery": self._artilleryPixels(),
        }
        palette = {
            "K": (34, 30, 30), "S": (232, 190, 150), "L": (58, 46, 38), "M": (150, 154, 162),
            "m": (96, 100, 110), "W": (124, 86, 50), "G": (92, 120, 64), "g": (64, 86, 46),
            "b": (110, 80, 50), "H": (104, 108, 66), "h": (74, 80, 48), "D": (40, 40, 44),
            "C": (90, 170, 210),
        }
        for kind, rows in sprites.items():
            self._icons[kind] = self._fromPixels(rows, palette, 3)        # 36 x 42
            self._smallIcons[kind] = self._fromPixels(rows, palette, 2)   # 24 x 28
            self._tinyIcons[kind] = self._fromPixels(rows, palette, 1)    # 12 x 14, three fit on a tower

        # A reserved place of a tower: the shape of a soldier as a pale translucent ghost, visible
        # over the dark trees and over the light ground
        silhouettePalette = {}
        for character in palette:
            silhouettePalette[character] = (236, 232, 220)
        self._tinyIcons["reserved"] = self._fromPixels(self._infantryPixels(), silhouettePalette, 1)
        self._tinyIcons["reserved"].set_alpha(140)

        # Watchtower of the map (40 x 42) and its small version for the panel (20 x 21)
        towerPalette = {
            "K": (34, 30, 30), "S": (178, 170, 152), "s": (140, 132, 118), "d": (100, 94, 86),
            "W": (128, 90, 52), "w": (88, 62, 38), "R": (204, 62, 50), "r": (142, 42, 36),
            "Y": (246, 198, 98), "D": (52, 40, 32), "L": (255, 214, 120),
        }
        self._icons["tower"] = self._fromPixels(self._towerPixels(), towerPalette, 2)
        self._smallIcons["tower"] = self._fromPixels(self._towerPixels(), towerPalette, 1)

        self._icons["coin"] = self._makeCoin(22)
        self._smallIcons["coin"] = self._makeCoin(12)
        self._smallIcons["helicopter"] = self._fromPixels(self._helicopterPixels(), palette, 2)   # 24 x 16

        # Enemy machines: grey steel with red sensors, so they do not look like the green soldiers
        machinePalette = {
            "K": (30, 28, 32), "M": (148, 152, 160), "m": (92, 96, 106), "L": (196, 200, 206),
            "R": (236, 64, 52), "r": (150, 48, 40), "T": (62, 62, 70), "Y": (246, 198, 98),
            "N": (88, 78, 66), "n": (126, 112, 92), "C": (90, 170, 210),
        }
        machineSprites = {
            "tank": self._tankPixels(),
            "truck": self._truckPixels(),
            "robot": self._robotPixels(),
        }
        for kind, rows in machineSprites.items():
            self._icons[kind] = self._fromPixels(rows, machinePalette, 3)
            self._smallIcons[kind] = self._fromPixels(rows, machinePalette, 2)   # tank and truck 32 x 20, robot 20 x 24

    # One square of pixelSize for every character of rows that is in palette ("." is transparent).
    def _fromPixels(self, rows, palette, pixelSize):
        sprite = pygame.Surface((len(rows[0]) * pixelSize, len(rows) * pixelSize), pygame.SRCALPHA)
        for y in range(len(rows)):
            for x in range(len(rows[y])):
                character = rows[y][x]
                if character in palette:
                    sprite.fill(palette[character], (x * pixelSize, y * pixelSize, pixelSize, pixelSize))
        return sprite

    def _makeCoin(self, size):
        coin = pygame.Surface((size, size), pygame.SRCALPHA)
        center = (size // 2, size // 2)
        pygame.draw.circle(coin, (150, 104, 24), center, size // 2)
        pygame.draw.circle(coin, (240, 192, 64), center, size // 2 - 2)
        pygame.draw.circle(coin, (200, 150, 40), center, size // 2 - 4, width=1)
        coin.fill((200, 150, 40), (size // 2 - 1, size // 4, 2, size // 2))
        pygame.draw.circle(coin, (255, 238, 160), (size // 3, size // 3), max(1, size // 10))
        return coin

    # Helmet, uniform, belt and rifle.
    def _infantryPixels(self):
        return [
            "....gggg....",
            "...gGGGGg...",
            "..gGGGGGGg..",
            "...SSSSSS...",
            "...SKSSKS...",
            "...SSSSSS...",
            "..gGGGGGGg.M",
            ".SGGGGGGGGSM",
            ".SGGbbbbGGSM",
            "..GGGGGGGG.M",
            "..GGG..GGG..",
            "..GGG..GGG..",
            "..LLL..LLL..",
            "..LLL..LLL..",
        ]

    # Ghillie hood and a long rifle with scope.
    def _sniperPixels(self):
        return [
            "...hhhhhh...",
            "..hHHHHHHh..",
            "..HHSSSSHH..",
            "..HSKSSKSH..",
            "..hHSSSSHh..",
            ".hHHHHHHHHh.",
            "hHHHHHHHHHHh",
            "DDDDDDDDDDDD",
            "...DCD......",
            ".hHHHHHHHHh.",
            "..HHH..HHH..",
            "..HHH..HHH..",
            "..LLL..LLL..",
            "..LLL..LLL..",
        ]

    # Rotor, cabin with window, tail and landing skids.
    def _helicopterPixels(self):
        return [
            "MMMMMMMMMM..",
            "....DD......",
            "..GGGGG.....",
            ".GCCGGGGGGGG",
            ".GCCGGGG...G",
            "..GGGGG.....",
            "...D...D....",
            ".DDDDDDDD...",
        ]

    # Tank facing right: turret with a red sensor, long cannon, armoured hull and treads.
    def _tankPixels(self):
        return [
            "......mmmm......",
            ".....mLMMMm.....",
            ".....MRMMMMMMMMM",
            ".....mMMMMm..mmm",
            "..mmmmmmmmmmmm..",
            ".mLMMMMMMMMMMMm.",
            ".mMrrrrrrrrrrMm.",
            "KKKKKKKKKKKKKKKK",
            "KTMTMTMTMTMTMTMK",
            ".KKKKKKKKKKKKKK.",
        ]

    # Supply truck facing right: canvas cargo box, cab with window and headlight, two wheels.
    def _truckPixels(self):
        return [
            "NNNNNNNNNN......",
            "NnnnnnnnnN......",
            "NnNnNnNnnN.mMMm.",
            "NnnnnnnnnN.MCCMm",
            "NnnnnnnnnN.MCCMM",
            "NNNNNNNNNNmMMMMY",
            "mmmmmmmmmmmmmmmm",
            "..KKK.....KKK...",
            ".KMmMK...KMmMK..",
            "..KKK.....KKK...",
        ]

    # Robot soldier: square head with a red visor, armoured chest with a yellow core, arms and legs.
    def _robotPixels(self):
        return [
            "....mm....",
            "..mMMMMm..",
            "..MRRRRM..",
            "..mMMMMm..",
            "....mm....",
            ".mLMMMMMm.",
            "mM.MYYM.Mm",
            "mM.MMMM.Mm",
            "...mMMm...",
            "..MM..MM..",
            "..MM..MM..",
            ".KKK..KKK.",
        ]

    # Cannon on a wooden carriage with two wheels.
    def _artilleryPixels(self):
        return [
            "............",
            "..........MM",
            "........MMMM",
            "......MMMMmm",
            "....MMMMmm..",
            "..MMMMmm....",
            ".KMMmm......",
            ".WWWWWWW....",
            "WWWWWWWWW...",
            "..KKK.KKK...",
            ".KWWWKWWWK..",
            ".KWKWKWKWK..",
            ".KWWWKWWWK..",
            "..KKK.KKK...",
        ]

    # Stone watchtower of the resistance: battlements on top (the soldiers stand behind them),
    # a wooden walkway, a red banner with a gold emblem, two window slits and the door.
    def _towerPixels(self):
        return [
            ".SSS..SSS..SSS..SSS.",
            ".SsS..SsS..SsS..SsS.",
            "SSSSSSSSSSSSSSSSSSSS",
            "sSsSSsSSsSSsSSsSSsSs",
            "dddddddddddddddddddd",
            "wWwWwWwWwWwWwWwWwWwW",
            ".wwwwwwwwwwwwwwwwww.",
            "..KsSSSsSSSSsSSSsK..",
            "..KSSsSSRRRRSSsSSK..",
            "..KSLSSSRYYRSSSLSK..",
            "..KsLSSSRYYRSSSLsK..",
            "..KSSsSSRRRRSsSSSK..",
            "..KSSSSSrRRrSSSSSK..",
            "..KsSSSSSrrSSSSSsK..",
            "..KSSsSSSSSSSSsSSK..",
            "..KSSSSSdKKdSSSSSK..",
            "..KsSSSdDDDDdSSSsK..",
            "..KSSsSdDDDDdSsSSK..",
            ".KKSSSSdDDDDdSSSSKK.",
            "KddddddddddddddddddK",
            "KKKKKKKKKKKKKKKKKKKK",
        ]
