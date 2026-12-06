import asyncio
import os
import pygame
from functools import partial
from ui.render.button import Button
from ui.render.pixel_traductor import PixelTraductor
from ui.render.map_renderer import MapRenderer
from ui.render.number_input import NumberInput
from ui.render.panel_renderer import PanelRenderer
from ui.file_selector import FileSelector

# Class that generates all visual elements.
class Game:
    def __init__(self, dimensions, fps, orchestrator):
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
        pygame.init()
        self._designSize = tuple(dimensions)
        self._fps = fps                                      
        self._screen = pygame.display.set_mode(dimensions, pygame.RESIZABLE)
        self._pixelTraductor = PixelTraductor(self._screen, dimensions)
        self._dimensions = self._pixelTraductor.get_rect().size
        self._frameClock = pygame.time.Clock()   # real-time clock, limits the FPS
        self._running = False
        self._currentScreen = "start"        # First window
        self._loadingMessage = ""
        self._loadingErrorScreen = "game"
        self._orchestrator = orchestrator
        self._font = self._pixelTraductor.font(36)
        self._titleFont = self._pixelTraductor.font(72)
        self._messageFont = self._pixelTraductor.font(28)
        self._settingsInputs = self._createSettingsInputs()   # Fields of the "settings" screen

        mapArea = pygame.Rect(0, 0, self._dimensions[0] - 280, self._dimensions[1])
        self._mapRenderer = MapRenderer({"font": self._pixelTraductor.font(20)}, mapArea.size, mapArea)
        self._smallFont = self._pixelTraductor.font(22)
        self._panelRenderer = PanelRenderer(self._font, self._messageFont, self._smallFont)   # side panel and planning message
        # Top of each card of the shop (panel of the "deploy" phase); its "Comprar" button goes on the right
        self._shopRows = {"infantry": 110, "sniper": 162, "artillery": 214}
        self._inventoryTop = 278           # inventory of the shop, under the cards
        self._orderButtonsY = self._dimensions[1] - 236
        self._helicopterInfoY = self._orderButtonsY - 44
        self._startMatchButtonY = self._orderButtonsY + 104
        self._selectedSoldiers = []
        self._selectedTower = None
        self._dragStart = None
        self._lastNodeClick = None
        self._movePreview = None                 # (vertex, map coordinates) until the second click is released
        self._resultDelay = 0                    # real seconds the map has been shown since the match ended
        self._resultPause = 1.5                  # real seconds before the result screen, so the last attacks are seen
        self._edgeEndpoints = None
        dialog = self._edgeDialogRect()
        self._edgeInputs = [
            NumberInput("resistance", "Resistencia", (dialog.centerx, dialog.y + 75, 150, 40), allowDecimals=False)
        ]
        self._buttons = self._createButtons()
        self._fileSelector = FileSelector("Seleccionar escenario JSON", [("JSON", "*.json")]) # File explorer for the "Cargar desde JSON" button
        pygame.display.set_caption("WarGraph")

    def getDimensions(self):
        return self._dimensions

    def setDimensions(self, dimensions):
        self._dimensions = dimensions

    def getFps(self):
        return self._fps

    def setFps(self, fps):
        self._fps = fps

    def getScreen(self):
        return self._screen

    def setScreen(self, screen):
        self._screen = screen
        self._pixelTraductor = PixelTraductor(screen, self._designSize)
        self._layoutWindow()

    def _layoutWindow(self):
        self._resetMapGesture()
        self._dimensions = self._pixelTraductor.get_rect().size
        self._mapRenderer.setMapArea((0, 0, self._dimensions[0] - 280, self._dimensions[1]))
        self._mapRenderer.getParts()["font"] = self._pixelTraductor.font(20)
        self._font = self._pixelTraductor.font(36)
        self._titleFont = self._pixelTraductor.font(72)
        self._messageFont = self._pixelTraductor.font(28)
        self._smallFont = self._pixelTraductor.font(22)
        self._panelRenderer.setTitleFont(self._font)
        self._panelRenderer.setTextFont(self._messageFont)
        self._panelRenderer.setSmallFont(self._smallFont)
        self._orderButtonsY = self._dimensions[1] - 236
        self._helicopterInfoY = self._orderButtonsY - 44
        self._startMatchButtonY = self._orderButtonsY + 104
        self._buttons = self._createButtons()

        # Move the existing inputs so typed values and keyboard focus survive a resize.
        for field, layout in zip(self._settingsInputs, self._createSettingsInputs()):
            field.setRect(layout.getRect())
        dialog = self._edgeDialogRect()
        self._edgeInputs[0].setRect((dialog.centerx, dialog.y + 75, 150, 40))

    def getFrameClock(self):
        return self._frameClock

    def setFrameClock(self, frameClock):
        self._frameClock = frameClock

    def getRunning(self):
        return self._running

    def setRunning(self, running):
        self._running = running

    def getCurrentScreen(self):
        return self._currentScreen

    def setCurrentScreen(self, currentScreen):
        self._currentScreen = currentScreen

    def getFont(self):
        return self._font

    def setFont(self, font):
        self._font = font

    def getTitleFont(self):
        return self._titleFont

    def setTitleFont(self, titleFont):
        self._titleFont = titleFont

    def getMessageFont(self):
        return self._messageFont

    def setMessageFont(self, messageFont):
        self._messageFont = messageFont

    def getSmallFont(self):
        return self._smallFont

    def setSmallFont(self, smallFont):
        self._smallFont = smallFont

    def getButtons(self):
        return self._buttons

    def setButtons(self, buttons):
        self._buttons = buttons

    def getSettingsInputs(self):
        return self._settingsInputs

    def setSettingsInputs(self, settingsInputs):
        self._settingsInputs = settingsInputs

    def getMapRenderer(self):
        return self._mapRenderer

    def setMapRenderer(self, mapRenderer):
        self._mapRenderer = mapRenderer

    def getShopRows(self):
        return self._shopRows

    def setShopRows(self, shopRows):
        self._shopRows = shopRows

    def getInventoryTop(self):
        return self._inventoryTop

    def setInventoryTop(self, inventoryTop):
        self._inventoryTop = inventoryTop

    def getOrderButtonsY(self):
        return self._orderButtonsY

    def setOrderButtonsY(self, orderButtonsY):
        self._orderButtonsY = orderButtonsY

    def getHelicopterInfoY(self):
        return self._helicopterInfoY

    def setHelicopterInfoY(self, helicopterInfoY):
        self._helicopterInfoY = helicopterInfoY

    def getSelectedSoldiers(self):
        return self._selectedSoldiers

    def setSelectedSoldiers(self, selectedSoldiers):
        self._selectedSoldiers = selectedSoldiers

    def getSelectedTower(self):
        return self._selectedTower

    def setSelectedTower(self, selectedTower):
        self._selectedTower = selectedTower

    def getPanelRenderer(self):
        return self._panelRenderer

    def setPanelRenderer(self, panelRenderer):
        self._panelRenderer = panelRenderer

    def getDragStart(self):
        return self._dragStart

    def setDragStart(self, dragStart):
        self._dragStart = dragStart

    def getEdgeEndpoints(self):
        return self._edgeEndpoints

    def setEdgeEndpoints(self, edgeEndpoints):
        self._edgeEndpoints = edgeEndpoints

    def getEdgeInputs(self):
        return self._edgeInputs

    def setEdgeInputs(self, edgeInputs):
        self._edgeInputs = edgeInputs

    def getResultDelay(self):
        return self._resultDelay

    def setResultDelay(self, resultDelay):
        self._resultDelay = resultDelay

    def getResultPause(self):
        return self._resultPause

    def setResultPause(self, resultPause):
        self._resultPause = resultPause

    def getFileSelector(self):
        return self._fileSelector

    def setFileSelector(self, fileSelector):
        self._fileSelector = fileSelector

    def _edgeDialogRect(self):
        dialog = pygame.Rect(0, 0, 480, 230)
        dialog.center = self._mapRenderer.getMapArea().center
        return dialog

    def _createButtons(self):
        # Build the buttons of every screen, centered horizontally
        width, height = 320, 60
        x = (self._dimensions[0] - width) // 2
        gap = 20                                          # space between two buttons on the same row
        leftX = (self._dimensions[0] - 2 * width - gap) // 2
        mapArea = self._mapRenderer.getMapArea()
        sidebarWidth = self._dimensions[0] - mapArea.right
        panelWidth = sidebarWidth - 32
        panelX = mapArea.right + (sidebarWidth - panelWidth) // 2
        editorTop = mapArea.centery - 50                # two 44 px buttons with a 12 px gap
        dialog = self._edgeDialogRect()
        return {
            "start": [
                Button("newGame", "Nueva Partida", (x, 330, width, height)),
            ],
            "loading": [],
            "newGame": [
                Button("generateWithAI", "Generar con IA", (x, 250, width, height)),
                Button("loadFromJson", "Cargar desde JSON", (x, 330, width, height)),
                Button("createManually", "Crear Manualmente", (x, 410, width, height)),
            ],
            "settings": [
                Button("back", "Volver", (leftX, 560, width, height)),
                Button("save", "Guardar", (leftX + width + gap, 560, width, height)),
            ],
            "game": [
                Button("editMaze", "Editar laberinto", (panelX, editorTop, panelWidth, 44)),
                Button("editElevated", "Editar grafo elevado", (panelX, editorTop + 56, panelWidth, 44)),
                Button("finishMap", "Finalizar creación", (panelX, editorTop + 112, panelWidth, 44)),
                Button("backToMenu", "Volver al menú", (panelX, editorTop + 168, panelWidth, 44)),
                # Shop of the "deploy" phase: one button at the right of each card of shopRows
                Button("buyInfantry", "Comprar", (panelX + panelWidth - 88, self._shopRows["infantry"] + 8, 80, 30)),
                Button("buySniper", "Comprar", (panelX + panelWidth - 88, self._shopRows["sniper"] + 8, 80, 30)),
                Button("buyArtillery", "Comprar", (panelX + panelWidth - 88, self._shopRows["artillery"] + 8, 80, 30)),
                Button("orderFeet", "A pie", (panelX, self._orderButtonsY, 120, 44)),
                Button("orderMotorcycle", "Moto", (panelX + 128, self._orderButtonsY, 120, 44)),
                Button("orderHelicopter", "Helicóptero", (panelX, self._orderButtonsY + 52, panelWidth, 44)),
                Button("startMatch", "Iniciar partida", (panelX, self._startMatchButtonY, panelWidth, 44)),
            ],
            "edge": [
                Button("back", "Cancelar", (dialog.centerx - 170, dialog.bottom - 62, 160, 44)),
                Button("saveEdge", "Guardar", (dialog.centerx + 10, dialog.bottom - 62, 160, 44)),
            ],
            "result": [
                Button("backToStart", "Volver al inicio", (x, 450, width, height)),
            ],
        }

    def _createSettingsInputs(self):
        # One field per configurable value. The id is the key used by GameController.readSettings
        # Two columns: the rules of the scenario on the left, budget and helicopter on the right.
        # Each label is drawn to the left of its field.
        width, height = 160, 40
        leftX = self._dimensions[0] // 2 - 220
        rightX = self._dimensions[0] - 220
        return [
            NumberInput("config_towers", "Máximo de torres (K)", (leftX, 200, width, height), allowDecimals=False),
            NumberInput("config_score_time", "Tiempo de referencia (D0)", (leftX, 250, width, height), True),
            NumberInput("config_angle", "Ángulo (theta)", (leftX, 300, width, height), True),
            NumberInput("config_helicopter_uses", "Usos del helicóptero (hn)", (leftX, 350, width, height), allowDecimals=False),
            NumberInput("config_evading_damage_time", "Penalización por daño (alpha)", (leftX, 400, width, height), True),
            NumberInput("config_bridges_reconstruction_time", "Reconstrucción de puentes (tp)", (leftX, 450, width, height), True),
            NumberInput("config_budget", "Presupuesto inicial", (rightX, 200, width, height), allowDecimals=False),
            NumberInput("config_beta", "Factor de altura (beta)", (rightX, 250, width, height), allowDecimals=True),
            NumberInput("config_helicopter_cost", "Costo por vuelo", (rightX, 300, width, height), allowDecimals=False),
            NumberInput("config_helicopter_speed", "Velocidad helicóptero (m/s)", (rightX, 350, width, height), allowDecimals=True),
        ]

    def run(self):
        asyncio.run(self._runFrames())

    async def _runFrames(self):
        # Main loop: runs until the user closes the window.
        self._running = True
        try:
            while self._running:
                realDelta = self._frameClock.tick(
                    self._fps) / 1000.0   # Seconds since last frame
                self._handleInput()
                self._orchestrator.update(realDelta)
                if self._currentScreen == "loading" and not self._orchestrator.isLoading():
                    if self._orchestrator.getErrorMessage():
                        self._currentScreen = self._loadingErrorScreen
                    else:
                        self._currentScreen = "game"
                # The match ended: the map stays resultPause seconds so the last attacks finish, then the result
                if self._currentScreen == "game" and self._orchestrator.getPhase() == "finished":
                    self._resultDelay += realDelta
                    if self._resultDelay >= self._resultPause:
                        self._resultDelay = 0
                        self._currentScreen = "result"
                self._draw()
                await asyncio.sleep(0)
        finally:
            pygame.quit()
            await self._orchestrator.close()

    def _handleInput(self):
        # Read pygame user events. 
        events = pygame.event.get()
        if self._pixelTraductor.resize():
            self._layoutWindow()
        for inputEvent in events:
            if inputEvent.type == pygame.QUIT:
                self._running = False
                break

            processButtons = True
            if inputEvent.type in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION):
                inputEvent.pos = self._pixelTraductor.toLayout(inputEvent.pos)
            # The fields of the settings screen read clicks and typed keys
            if self._currentScreen == "settings":
                for numberInput in self._settingsInputs:
                    numberInput.handleInput(inputEvent)
            elif self._currentScreen == "edge":
                for numberInput in self._edgeInputs:
                    numberInput.handleInput(inputEvent)
            elif self._currentScreen == "game":
                self._handleMapInput(inputEvent)
                if self._currentScreen != "game":
                    processButtons = False
            # Only the buttons of the current screen can be clicked
            if processButtons:
                for button in self._visibleButtons(self._currentScreen):
                    if button.wasClicked(inputEvent):
                        self._onButtonClicked(button.id)
                        break

    # Buttons of screenName that can be seen and clicked now. On the "game" screen it depends
    # on the phase: the editor buttons while the map is built, the shop buttons in "deploy".
    def _visibleButtons(self, screenName):
        buttons = self._buttons[screenName]
        if screenName != "game":
            return buttons

        editorButtons = ("editMaze", "editElevated", "finishMap", "backToMenu")
        shopButtons = ("buyInfantry", "buySniper", "buyArtillery")
        orderButtons = ("orderFeet", "orderMotorcycle", "orderHelicopter")
        phase = self._orchestrator.getPhase()

        visible = []
        for button in buttons:
            if phase == "edit" and button.id in editorButtons:
                if button.id != "editMaze" or self._orchestrator.canEdit("MAZE"):
                    visible.append(button)
            elif phase == "deploy" and button.id in shopButtons:
                visible.append(button)
            elif phase == "deploy" and button.id in orderButtons:
                visible.append(button)
            elif phase == "deploy" and button.id == "startMatch":
                visible.append(button)
        return visible

    def _resetMapGesture(self):
        self._dragStart = None
        self._lastNodeClick = None
        self._movePreview = None

    def _handleMapInput(self, event):
        if self._orchestrator.getPhase() == "playing":
            return

        if self._orchestrator.getPhase() == "deploy":
            self._handleDeployInput(event)
            return

        mode = self._orchestrator.getEditMode()
        if mode not in ("MAZE", "ELEVATED"):
            return

        if event.type == pygame.WINDOWFOCUSLOST or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            self._resetMapGesture()
            return

        renderer = self._mapRenderer
        graph = self._orchestrator.getGraph()[mode]
        scale = renderer.getScale(self._orchestrator.getScenario())

        if self._movePreview is not None:
            self._handleVertexMove(event, scale)
            return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            lastClick = self._lastNodeClick
            self._resetMapGesture()
            if renderer.getMapArea().collidepoint(event.pos):
                label = renderer.findVertex(graph, event.pos, scale)
                self._dragStart = (event.pos, label)
                if label is not None and lastClick is not None:
                    vertex = graph.getVertexes()[label]
                    lastVertex, lastPos, lastTime = lastClick
                    if (vertex is lastVertex and pygame.time.get_ticks() - lastTime <= 400
                            and pygame.Vector2(lastPos).distance_to(event.pos) <= 6):
                        self._movePreview = (vertex, vertex.getCoordinates())

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1 and self._dragStart is not None:
            start, origin = self._dragStart
            self._dragStart = None

            if not renderer.getMapArea().collidepoint(event.pos):
                return
            
            destination = renderer.findVertex(graph, event.pos, scale)
            if origin is not None and origin == destination and pygame.Vector2(start).distance_to(event.pos) <= 4:
                self._lastNodeClick = (graph.getVertexes()[origin], event.pos, pygame.time.get_ticks())
                return
            # Maze corridor: created at once with the default velocity. Elevated bridge: dialog for its resistance
            if origin is not None and destination is not None and origin != destination and mode == "MAZE":
                self._orchestrator.saveMapEdge(origin, destination)

            elif origin is not None and destination is not None and origin != destination:
                self._openEdge(origin, destination)

            elif origin is None and destination is None and pygame.Vector2(start).distance_to(event.pos) <= 4:
                coordinates = renderer.toMap(event.pos, scale)
                if coordinates is not None:
                    self._orchestrator.addMapVertex(coordinates)

        elif event.type == pygame.KEYDOWN and mode == "MAZE" and event.key in (pygame.K_i, pygame.K_o):
            label = renderer.findVertex(graph, self._pixelTraductor.toLayout(pygame.mouse.get_pos()), scale)
            role = "IN"

            if event.key == pygame.K_o:
                role = "OUT"
                
            self._orchestrator.markMazeVertex(label, role)

    def _handleVertexMove(self, event, scale):
        released = event.type == pygame.MOUSEBUTTONUP and event.button == 1
        if event.type != pygame.MOUSEMOTION and not released:
            return

        vertex, _ = self._movePreview
        start, label = self._dragStart
        renderer = self._mapRenderer
        original = renderer.toScreen(vertex.getCoordinates(), scale)
        # Keep the point where the player grabbed the node under the pointer.
        position = (original[0] + event.pos[0] - start[0], original[1] + event.pos[1] - start[1])
        coordinates = renderer.toMap(position, scale)
        if coordinates is not None and renderer.getMapArea().collidepoint(event.pos):
            self._movePreview = (vertex, coordinates)
            if released and event.pos != start:
                self._orchestrator.moveMapVertex(label, coordinates)

        if released:
            self._resetMapGesture()

    def _handleDeployInput(self, event):
        if event.type != pygame.MOUSEBUTTONUP or event.button != 1:
            return

        renderer = self._mapRenderer
        mapArea = renderer.getMapArea()
        scale = renderer.getScale(self._orchestrator.getScenario())
        if mapArea.collidepoint(event.pos):
            elevatedGraph = self._orchestrator.getGraph()["ELEVATED"]
            towerLabel = renderer.findVertex(elevatedGraph, event.pos, scale)
            if towerLabel is not None:
                vertex = elevatedGraph.getVertexes()[towerLabel]
                if vertex.getType() == "TOWER":
                    if self._orchestrator.isTowerFull(towerLabel):
                        self._selectedTower = None
                        self._orchestrator.setErrorMessage("La torre " + towerLabel + " está llena.")
                    else:
                        self._selectedTower = towerLabel
                        self._orchestrator.setErrorMessage("")
            return

        panel = pygame.Rect(mapArea.right, 0, self._dimensions[0] - mapArea.right, mapArea.height)
        inventory = self._orchestrator.getResourceManager().getInventory()
        for index in range(len(inventory)):
            slotRect = self._panelRenderer.inventorySlotRect(panel, self._inventoryTop, index)
            if slotRect.collidepoint(event.pos):
                if index in self._selectedSoldiers:
                    self._selectedSoldiers.remove(index)
                else:
                    self._selectedSoldiers.append(index)
                break

    # Open the dialog of an elevated bridge, which asks for its resistance.
    def _openEdge(self, origin, destination):
        self._edgeEndpoints = (origin, destination)
        existing = self._orchestrator.getMapEdge(origin, destination)
        text = ""
        if existing is not None:
            text = str(existing.getResistance())

        self._edgeInputs[0].setText(text)
        self._edgeInputs[0].setActive(True)
        self._orchestrator.setErrorMessage("")
        self._currentScreen = "edge"

    def _onButtonClicked(self, buttonId):
        # Decide what to do with a click depending on the current screen.
        if self._currentScreen == "start":
            if buttonId == "newGame":
                self._currentScreen = "newGame"
                
        elif self._currentScreen == "newGame":
            if buttonId == "generateWithAI":
                self._orchestrator.startScenarioGeneration()
                self._showLoading("Generando escenario con IA", errorScreen="newGame")
            elif buttonId == "loadFromJson":
                # 1. File selection: the explorer opens and the user picks the JSON file
                path = self._fileSelector.selectFile()
                if path:   # "" when the user closes the explorer without choosing a file
                    self._showScenarioResult(self._orchestrator.loadFromJSON(path))
            elif buttonId == "createManually":
                values = self._orchestrator.createManually()
                self._openSettings(values)

        elif self._currentScreen == "settings":
            if buttonId == "save":
                # Valid values: go to "Flujo Pantalla Juego". Invalid: stay here with the error message
                if self._orchestrator.saveSettings(self._readSettingsInputs()):
                    self._currentScreen = "game"
            elif buttonId == "back":
                # The typed values are discarded: Settings only changes with "Guardar"
                self._orchestrator.setErrorMessage("")
                self._currentScreen = "newGame"

        elif self._currentScreen == "game":
            self._resetMapGesture()
            if buttonId == "finishMap":
                # A new deployment starts without the selection of a previous game
                if self._orchestrator.finishMap():
                    self._selectedSoldiers = []
                    self._selectedTower = None
            elif buttonId == "editMaze":
                self._orchestrator.selectLayer("MAZE")
            elif buttonId == "editElevated":
                self._orchestrator.selectLayer("ELEVATED")
            elif buttonId == "backToMenu":
                # The unfinished map is discarded: choosing a new game prepares a fresh one
                self._orchestrator.setErrorMessage("")
                self._currentScreen = "newGame"
            elif buttonId == "buyInfantry":
                self._orchestrator.buySoldier("infantry")
            elif buttonId == "buySniper":
                self._orchestrator.buySoldier("sniper")
            elif buttonId == "buyArtillery":
                self._orchestrator.buySoldier("artillery")
            elif buttonId == "orderFeet":
                if self._orchestrator.orderTransport(
                        self._selectedSoldiers, self._selectedTower, "feet"):
                    self._selectedSoldiers = []
                    self._selectedTower = None
            elif buttonId == "orderMotorcycle":
                if self._orchestrator.orderTransport(
                        self._selectedSoldiers, self._selectedTower, "motorcycle"):
                    self._selectedSoldiers = []
                    self._selectedTower = None
            elif buttonId == "orderHelicopter":
                if self._orchestrator.orderTransport(
                        self._selectedSoldiers, self._selectedTower, "helicopter"):
                    self._selectedSoldiers = []
                    self._selectedTower = None
            elif buttonId == "startMatch":
                if self._orchestrator.startMatch():
                    self._showLoading("Cargando convoy")
                    self._selectedSoldiers = []
                    self._selectedTower = None

        elif self._currentScreen == "edge":
            if buttonId == "saveEdge":
                origin, destination = self._edgeEndpoints
                value = self._edgeInputs[0].toNumber()
                if not self._orchestrator.saveMapEdge(origin, destination, value=value):
                    return

            self._edgeEndpoints = None
            self._orchestrator.setErrorMessage("")
            self._currentScreen = "game"

        elif self._currentScreen == "result":
            # A new game starts from the menu; loading a map resets the previous match
            if buttonId == "backToStart":
                self._orchestrator.setErrorMessage("")
                self._currentScreen = "start"

    # Show the settings screen with the current values of Settings (the default ones the first time).
    def _openSettings(self, values):
        for numberInput in self._settingsInputs:
            numberInput.setText(str(values[numberInput.getId()]))
            numberInput.setActive(False)
        self._currentScreen = "settings"

    # Values typed on the settings screen, keyed by the id of each field.
    def _readSettingsInputs(self):
        values = {}
        for numberInput in self._settingsInputs:
            values[numberInput.getId()] = numberInput.toNumber()
        return values

    # Valid scenario: go to the game screen. Invalid: stay on "newGame",
    # where _draw shows the orchestrator's error message.
    def _showScenarioResult(self, isValid):
        if isValid:
            self._currentScreen = "game"

    def _showLoading(self, message, errorScreen="game"):
        self._loadingMessage = message
        self._loadingErrorScreen = errorScreen
        self._currentScreen = "loading"

    def _draw(self):
        self._pixelTraductor.fill((30, 30, 30))

        if self._currentScreen == "start":
            self._drawTitle("WarGraph")
        elif self._currentScreen == "loading":
            self._drawLoading()
        elif self._currentScreen == "result":
            self._drawResult()
        elif self._currentScreen == "newGame":
            self._drawTitle("Nueva Partida")
            errorMessage = self._orchestrator.getErrorMessage()
            if errorMessage:
                self._panelRenderer.drawMessageBox(self._pixelTraductor, errorMessage,
                                                   topRight=self._orchestrator.getScenarioSource() == "ai")
        elif self._currentScreen == "settings":
            self._drawTitle("Configuración")
            for numberInput in self._settingsInputs:
                self._drawNumberInput(numberInput)
            errorMessage = self._orchestrator.getErrorMessage()
            if errorMessage:
                self._drawErrorMessage(errorMessage)

        elif self._currentScreen == "game":
            self._drawMap()
        elif self._currentScreen == "edge":
            self._drawMap()
            for button in self._visibleButtons("game"):
                self._drawButton(button)
            self._drawEdgeDialog()

        for button in self._visibleButtons(self._currentScreen):
            self._drawButton(button)
        
        pygame.display.flip()

    def _drawLoading(self):
        self._pixelTraductor.fill((30, 28, 42))
        centerX, centerY = self._pixelTraductor.get_rect().center
        title = self._font.render(self._loadingMessage, True, (248, 237, 208))
        self._pixelTraductor.blit(title, title.get_rect(center=(centerX, centerY - 24)))

        activeDot = (pygame.time.get_ticks() // 180) % 3
        for index in range(3):
            color = (111, 104, 98)
            if index == activeDot:
                color = (246, 198, 98)
            self._pixelTraductor.circle(color, (centerX + (index - 1) * 22, centerY + 18), 6)

    # The controller has frozen the clock and the convoy at the event that ended the match.
    def _drawResult(self):
        centerX = self._dimensions[0] // 2
        result = self._orchestrator.getMatchResult()
        if result == "defeat":
            self._pixelTraductor.fill((38, 18, 20))
            title = self._titleFont.render("DERROTA", True, (235, 82, 72))
            convoyManager = self._orchestrator.getConvoyManager()
            reason = "Una máquina del convoy llegó a la salida " + convoyManager.getExitLabel() + "."
        else:
            self._pixelTraductor.fill((22, 38, 30))
            title = self._titleFont.render("VICTORIA", True, (142, 220, 160))
            if result == "elimination":
                reason = "Por eliminación: todas las máquinas del convoy fueron destruidas."
            else:
                reason = "Por resistencia: ninguna máquina llegó a la salida en 300 segundos."

        self._pixelTraductor.blit(title, title.get_rect(center=(centerX, 200)))
        convoy = self._orchestrator.getConvoy()
        elapsedTime = self._orchestrator.getElapsedMatchTime()
        timeText = str(int(elapsedTime // 60)).zfill(2) + ":" + str(int(elapsedTime % 60)).zfill(2)
        lines = [
            reason,
            "Tiempo de partida: " + timeText,
            "Máquinas vivas: " + str(convoy.getAliveCount()) + " de " + str(len(convoy.getMachines())),
        ]
        for index in range(len(lines)):
            text = self._messageFont.render(lines[index], True, (240, 230, 216))
            self._pixelTraductor.blit(text, text.get_rect(center=(centerX, 280 + index * 40)))

    def _drawEdgeDialog(self):
        dialog = self._edgeDialogRect()
        self._pixelTraductor.rect((38, 36, 48), dialog, border_radius=8)
        self._pixelTraductor.rect((222, 190, 125), dialog, width=2, border_radius=8)

        origin, destination = self._edgeEndpoints
        title = self._font.render(f"Puente {origin} – {destination}", True, (248, 237, 208))
        oldClip = self._pixelTraductor.get_clip()
        self._pixelTraductor.set_clip(dialog.inflate(-16, -8))
        self._pixelTraductor.blit(title, title.get_rect(center=(dialog.centerx, dialog.y + 36)))
        self._drawNumberInput(self._edgeInputs[0])

        error = self._orchestrator.getErrorMessage()
        if error:
            message = self._messageFont.render(error, True, (255, 152, 143))
            self._pixelTraductor.blit(message, message.get_rect(center=(dialog.centerx, dialog.y + 141)))
        self._pixelTraductor.set_clip(oldClip)

    def _drawMap(self):
        renderer = self._mapRenderer
        area = renderer.getMapArea()
        scale = renderer.getScale(self._orchestrator.getScenario())
        self._pixelTraductor.set_clip(area)
        self._orchestrator.renderMap(partial(renderer.drawTerrain, self._pixelTraductor),
                                     partial(
                                         renderer.drawGraph,
                                         self._pixelTraductor,
                                         scale=scale,
                                         movePreview=self._movePreview,
                                     ))

        # Layers: route of the convoy, towers with their soldiers, travellers, convoy and the attacks on top
        convoyPosition = self._orchestrator.getConvoyPosition()
        shots = self._orchestrator.getRecentShots(extraRealTime=self._resultDelay)
        if convoyPosition is not None:
            renderer.drawConvoyRoute(self._pixelTraductor, self._orchestrator.getConvoyRouteCoordinates(), scale)

        renderer.drawTowers(
            self._pixelTraductor,
            self._orchestrator.getTowers(),
            self._orchestrator.getGraph()["ELEVATED"],
            scale,
            towerSprite=self._panelRenderer.getIcons()["tower"],
            tinyIcons=self._panelRenderer.getTinyIcons(),
            convoyCoordinates=convoyPosition,
            shots=shots,
            selectedTower=self._selectedTower,
        )

        travellers = self._orchestrator.getTravellers()
        self._mapRenderer.drawTravellers(
            self._pixelTraductor,
            travellers,
            scale,
            self._panelRenderer.getSmallIcons(),
        )

        # Convoy moving along its corridor, then the attacks it receives
        if convoyPosition is not None:
            renderer.drawConvoy(
                self._pixelTraductor,
                convoyPosition,
                scale,
                formation=self._orchestrator.getConvoyFormation(),
                icons=self._panelRenderer.getSmallIcons(),
            )
            renderer.drawShots(
                self._pixelTraductor,
                shots,
                scale,
                towerSprite=self._panelRenderer.getIcons()["tower"],
                tinyIcons=self._panelRenderer.getTinyIcons(),
                coin=self._panelRenderer.getSmallIcons()["coin"],
            )
        if self._movePreview is None and self._dragStart is not None and self._dragStart[1] is not None:
            graph = self._orchestrator.getGraph()[self._orchestrator.getEditMode()]
            node = graph.getVertexes()[self._dragStart[1]]
            self._pixelTraductor.line((254, 218, 105), renderer.toScreen(node.getCoordinates(), scale),
                             self._pixelTraductor.toLayout(pygame.mouse.get_pos()), 3)
        self._pixelTraductor.set_clip(None)

        # Side panel: the editor while the map is built, the tower planning afterwards.
        # The edge dialog shows its own error, so the panel only shows it on the "game" screen.
        panel = pygame.Rect(area.right, 0, self._dimensions[0] - area.right, area.height)
        errorMessage = ""
        if self._currentScreen == "game":
            errorMessage = self._orchestrator.getErrorMessage()

        # After the editor: the planning result as a small message over the map and the shop on the right
        if self._orchestrator.getPhase() == "edit":
            self._panelRenderer.drawEditor(self._pixelTraductor, panel, self._orchestrator.getEditMode(), errorMessage)
        elif self._orchestrator.getPhase() == "playing" or self._orchestrator.getPhase() == "finished":
            self._panelRenderer.drawMatch(
                self._pixelTraductor,
                panel,
                self._orchestrator.getElapsedMatchTime(),
                self._orchestrator.getTowers(),
                errorMessage,
                convoyFormation=self._orchestrator.getConvoyFormation(),
                convoyDecision=self._orchestrator.getConvoyDecision(),
                lastAttack=self._orchestrator.getLastAttack(),
            )
        else:
            self._panelRenderer.drawPlanning(self._pixelTraductor, area, self._orchestrator.getTowerPlanner())
            self._panelRenderer.drawShop(
                self._pixelTraductor, panel, self._orchestrator.getResourceManager(),
                shopRows=self._shopRows, inventoryTop=self._inventoryTop, errorMessage=errorMessage,
                selectedSoldiers=self._selectedSoldiers, selectedTower=self._selectedTower,
                deploymentManager=self._orchestrator.getDeploymentManager(),
                helicopterInfoY=self._helicopterInfoY,
            )

    def _drawTitle(self, text):
        surface = self._titleFont.render(text, True, (230, 230, 230))
        self._pixelTraductor.blit(surface, surface.get_rect(center=(self._dimensions[0] // 2, 150)))

    # Draw an error message in red under the buttons.
    def _drawErrorMessage(self, text):
        surface = self._messageFont.render(text, True, (230, 90, 90))
        self._pixelTraductor.blit(surface, surface.get_rect(center=(self._dimensions[0] // 2, 520)))

    def _drawButton(self, button):
        # Draw a button, lighter while the mouse is over it.
        hovered = button.rect.collidepoint(self._pixelTraductor.toLayout(pygame.mouse.get_pos()))
        
        if hovered:
            color = (90, 110, 90)
        else:
            color = (60, 80, 60)
            
        self._pixelTraductor.rect(color, button.rect, border_radius=8)
        self._pixelTraductor.rect((200, 200, 200), button.rect, width=2, border_radius=8)

        # The text follows the height of the button: menu buttons (60 px), panel buttons (44 px), shop buttons (30 px)
        font = self._font
        if button.rect.height < 36:
            font = self._smallFont
        elif button.rect.height < 50:
            font = self._messageFont

        label = font.render(button.name, True, (240, 240, 240))
        self._pixelTraductor.blit(label, label.get_rect(center=button.rect.center))

    def _drawNumberInput(self, numberInput):
        # Draw the label on the left and the field on the right, highlighted while it is selected.
        rect = numberInput.getRect()
        label = self._messageFont.render(numberInput.getLabel(), True, (230, 230, 230))
        self._pixelTraductor.blit(label, label.get_rect(midright=(rect.left - 20, rect.centery)))

        if numberInput.getActive():
            borderColor = (150, 200, 150)
        else:
            borderColor = (200, 200, 200)

        self._pixelTraductor.rect((45, 45, 45), rect, border_radius=6)
        self._pixelTraductor.rect(borderColor, rect, width=2, border_radius=6)

        text = numberInput.getText()
        if numberInput.getActive():
            text += "|"   # cursor
        surface = self._font.render(text, True, (240, 240, 240))
        self._pixelTraductor.blit(surface, surface.get_rect(midleft=(rect.left + 10, rect.centery)))
