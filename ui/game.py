import asyncio
import os
import pygame
from functools import partial
from ui.render.button import Button
from ui.render.pixel_traductor import PixelTraductor
from ui.render.map_renderer import MapRenderer
from ui.render.menu_renderer import MenuRenderer
from ui.render.number_input import NumberInput
from ui.render.panel_renderer import PanelRenderer
from ui.file_selector import FileSelector

# Class that generates all visual elements.
class Game:
    def __init__(self, dimensions, fps, orchestrator):
        os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
        pygame.init()
        # A held key repeats every 40 ms after 400 ms, so holding Backspace keeps deleting in a field
        pygame.key.set_repeat(400, 40)
        self._fps = fps
        self._screen = pygame.display.set_mode(dimensions, pygame.RESIZABLE)
        self._pixelTraductor = PixelTraductor(self._screen, dimensions)
        self._dimensions = self._pixelTraductor.getRect().size
        self._frameClock = pygame.time.Clock()   # real-time clock, limits the FPS
        self._running = False
        self._currentScreen = "start"        # First window
        self._loadingMessage = ""
        self._loadingErrorScreen = "game"
        self._orchestrator = orchestrator

        # Fonts, positions and buttons depend on the window size: _layoutWindow sets them at the end
        self._font = None
        self._titleFont = None
        self._messageFont = None
        self._smallFont = None
        self._settingsInputs = self._createSettingsInputs()   # Fields of the "settings" screen
        mapArea = self._mapAreaRect()
        self._mapRenderer = MapRenderer({"font": self._pixelTraductor.font(20)}, mapArea.size, mapArea)
        self._panelRenderer = PanelRenderer(None, None, None)   # side panel and planning message
        # Backdrop of "start", "newGame" and "settings", drawn with the pieces of the map and the panel sprites
        self._menuRenderer = MenuRenderer(
            parts=self._mapRenderer.getParts(),
            icons=self._panelRenderer.getIcons(),
            smallIcons=self._panelRenderer.getSmallIcons(),
            tinyIcons=self._panelRenderer.getTinyIcons(),
        )
        # Top of each card of the shop (panel of the "deploy" phase); its "Comprar" button goes on the right
        self._shopRows = {"infantry": 110, "sniper": 162, "artillery": 214}
        self._inventoryTop = 278           # inventory of the shop, under the cards
        self._orderButtonsY = 0
        self._helicopterInfoY = 0
        self._startMatchButtonY = 0
        self._selectedSoldiers = []
        self._selectedTowerSoldiers = []
        self._selectedSourceTower = None
        self._selectedTower = None
        self._dragStart = None
        self._lastNodeClick = None
        self._movePreview = None                 # (vertex, map coordinates) until the second click is released
        self._resultDelay = 0                    # real seconds the map has been shown since the match ended
        self._resultPause = 1.5                  # real seconds before the result screen, so the last attacks are seen
        self._edgeEndpoints = None
        self._edgeInputs = [
            NumberInput("resistance", "Resistencia", (0, 0, 150, 40), allowDecimals=False),
        ]
        self._edgeType = "bridge"
        self._buttons = {}
        self._fileSelector = FileSelector("Seleccionar escenario JSON", [("JSON", "*.json")]) # File explorer for the "Cargar desde JSON" button

        self._layoutWindow()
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

    # Fonts, positions and buttons for the current window size. Called by __init__ and on every resize.
    def _layoutWindow(self):
        self._resetMapGesture()
        self._dimensions = self._pixelTraductor.getRect().size
        self._mapRenderer.setMapArea(self._mapAreaRect())
        self._mapRenderer.getParts()["font"] = self._pixelTraductor.font(20)
        self._font = self._pixelTraductor.font(36)
        self._titleFont = self._pixelTraductor.font(72)
        self._messageFont = self._pixelTraductor.font(28)
        self._smallFont = self._pixelTraductor.font(24)
        self._panelRenderer.setTitleFont(self._font)
        self._panelRenderer.setTextFont(self._messageFont)
        self._panelRenderer.setSmallFont(self._smallFont)

        # Bottom of the shop panel, anchored to the bottom of the window: helicopter status, the
        # transport buttons (two rows of 44 with 8 between them) and "Iniciar partida". Errors go to
        # a message box over the map, so this space is not shared with them.
        self._orderButtonsY = self._dimensions[1] - 164
        self._helicopterInfoY = self._orderButtonsY - 44
        self._startMatchButtonY = self._orderButtonsY + 104
        self._buttons = self._createButtons()

        # Move the existing inputs so typed values and keyboard focus survive a resize.
        for field, layout in zip(self._settingsInputs, self._createSettingsInputs()):
            field.setRect(layout.getRect())
        dialog = self._edgeDialogRect()
        self._edgeInputs[0].setRect((dialog.centerx, dialog.y + 150, 150, 40))

    # Map on the left of the window; the side panel takes the last 280 units.
    def _mapAreaRect(self):
        return pygame.Rect(0, 0, self._dimensions[0] - 280, self._dimensions[1])

    # Side panel at the right of the map.
    def _panelRect(self):
        mapArea = self._mapRenderer.getMapArea()
        return pygame.Rect(mapArea.right, 0, self._dimensions[0] - mapArea.right, mapArea.height)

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

    def getMenuRenderer(self):
        return self._menuRenderer

    def setMenuRenderer(self, menuRenderer):
        self._menuRenderer = menuRenderer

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
        dialog = pygame.Rect(0, 0, 520, 340)
        dialog.center = self._mapRenderer.getMapArea().center
        return dialog

    def _createButtons(self):
        # Build the buttons of every screen, centered horizontally
        width, height = 320, 60
        x = (self._dimensions[0] - width) // 2
        gap = 20                                          # space between two buttons on the same row
        leftX = (self._dimensions[0] - 2 * width - gap) // 2
        mapArea = self._mapRenderer.getMapArea()
        sidebar = self._panelRect()
        panelWidth = sidebar.width - 32
        panelX = sidebar.left + (sidebar.width - panelWidth) // 2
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
                Button("back", "Volver", (leftX, 600, width, 60)),
                Button("save", "Guardar", (leftX + width + gap, 600, width, 60)),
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
                # Right under the inventory area, whose height is fixed by PanelRenderer
                Button("sellSoldiers", "Vender selección",
                       (panelX, self._panelRenderer.inventoryBottom(self._inventoryTop) + 4, panelWidth, 36)),
                Button("orderFeet", "A pie", (panelX, self._orderButtonsY, 120, 44)),
                Button("orderMotorcycle", "Moto", (panelX + 128, self._orderButtonsY, 120, 44)),
                Button("orderHelicopter", "Helicóptero", (panelX, self._orderButtonsY + 52, panelWidth, 44)),
                Button("startMatch", "Iniciar partida", (panelX, self._startMatchButtonY, panelWidth, 44)),
            ],
            "edge": [
                Button("edgeBridge", "Puente", (dialog.left + 25, dialog.y + 65, 140, 42)),
                Button("edgePath", "Camino", (dialog.left + 175, dialog.y + 65, 140, 42)),
                Button("back", "Cancelar", (dialog.centerx - 170, dialog.bottom - 58, 160, 44)),
                Button("saveEdge", "Guardar", (dialog.centerx + 10, dialog.bottom - 58, 160, 44)),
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
            NumberInput("config_helicopter_uses", "Usos del helicóptero (hn)", (leftX, 300, width, height), allowDecimals=False),
            NumberInput("config_evading_damage_time", "Penalización por daño (alpha)", (leftX, 350, width, height), True),
            NumberInput("config_bridges_reconstruction_time", "Reconstrucción de puentes (tp)", (leftX, 400, width, height), True),
            NumberInput("config_feet_speed", "Velocidad a pie GE (m/s)", (leftX, 450, width, height), True),
            NumberInput("config_motorcycle_speed", "Velocidad moto GE (m/s)", (leftX, 500, width, height), True),
            NumberInput("config_budget", "Presupuesto inicial", (rightX, 200, width, height), allowDecimals=False),
            NumberInput("config_beta", "Factor de altura (beta)", (rightX, 250, width, height), allowDecimals=True),
            NumberInput("config_helicopter_cost", "Costo por vuelo", (rightX, 300, width, height), allowDecimals=False),
            NumberInput("config_helicopter_speed", "Velocidad helicóptero (m/s)", (rightX, 350, width, height), allowDecimals=True),
            NumberInput("convoy_tanks", "Tanques (total ≤ 300)", (rightX, 420, width, height), allowDecimals=False),
            NumberInput("convoy_trucks", "Camiones", (rightX, 470, width, height), allowDecimals=False),
            NumberInput("convoy_robots", "Robots", (rightX, 520, width, height), allowDecimals=False),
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
                self._clearUnavailableTowerSelection()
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
    # on the phase: editor buttons while the map is built, operations during deployment or play.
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
            elif phase in ("deploy", "playing") and button.id in shopButtons:
                visible.append(button)
            elif phase in ("deploy", "playing") and button.id in orderButtons:
                if button.id != "orderHelicopter" or not self._selectedTowerSoldiers:
                    visible.append(button)
            elif phase == "deploy" and button.id == "startMatch":
                visible.append(button)
            elif phase in ("deploy", "playing") and button.id == "sellSoldiers":
                visible.append(button)
        return visible

    def _resetMapGesture(self):
        self._dragStart = None
        self._lastNodeClick = None
        self._movePreview = None

    # Drop selections for soldiers that a manual or automatic operation moved out of their tower.
    def _clearUnavailableTowerSelection(self):
        if not self._selectedTowerSoldiers:
            return

        deploymentManager = self._orchestrator.getDeploymentManager()
        source = None
        if deploymentManager is not None:
            source = deploymentManager.findTower(self._selectedSourceTower)
        if source is None:
            self._selectedTowerSoldiers = []
            self._selectedSourceTower = None
            self._selectedTower = None
            return

        remaining = []
        for soldier in self._selectedTowerSoldiers:
            if soldier in source.getSoldiers():
                remaining.append(soldier)
        self._selectedTowerSoldiers = remaining
        if not remaining:
            self._selectedSourceTower = None
            self._selectedTower = None

    def _handleMapInput(self, event):
        if self._orchestrator.getPhase() == "playing":
            self._handleDeployInput(event)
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

        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            label = renderer.findVertex(graph, self._pixelTraductor.toLayout(pygame.mouse.get_pos()), scale)
            if label is not None and self._orchestrator.removeMapVertex(label):
                self._resetMapGesture()
                self._edgeEndpoints = None
                self._selectedSoldiers = []
                self._selectedTowerSoldiers = []
                self._selectedSourceTower = None
                self._selectedTower = None
            return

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
        elif event.type == pygame.KEYDOWN and mode == "ELEVATED":
            roles = {pygame.K_b: "BASE", pygame.K_c: "CANDIDATE",
                     pygame.K_t: "TRANSIT", pygame.K_h: "HELIPORT"}
            if event.key in roles:
                label = renderer.findVertex(graph, self._pixelTraductor.toLayout(pygame.mouse.get_pos()), scale)
                self._orchestrator.setElevatedVertexType(label, roles[event.key])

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
            soldierSelection = renderer.findTowerSoldier(
                self._orchestrator.getTowers(), elevatedGraph, event.pos, scale,
                self._panelRenderer.getIcons()["tower"], self._panelRenderer.getTinyIcons(),
            )
            if soldierSelection is not None:
                sourceTower, soldier = soldierSelection
                if self._selectedSourceTower is None or self._selectedSourceTower == sourceTower.getVertexLabel():
                    self._selectedSourceTower = sourceTower.getVertexLabel()
                    if soldier in self._selectedTowerSoldiers:
                        self._selectedTowerSoldiers.remove(soldier)
                        if not self._selectedTowerSoldiers:
                            self._selectedSourceTower = None
                    else:
                        self._selectedTowerSoldiers.append(soldier)
                else:
                    self._selectedSourceTower = sourceTower.getVertexLabel()
                    self._selectedTowerSoldiers = [soldier]
                self._selectedSoldiers = []
                self._selectedTower = None
                self._orchestrator.setErrorMessage("")
                return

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

        panel = self._panelRect()
        inventory = self._orchestrator.getResourceManager().getInventory()
        # Only the soldiers with their own slot can be clicked; the last slot may count the rest
        for index in range(self._panelRenderer.selectableInventoryCount(len(inventory))):
            slotRect = self._panelRenderer.inventorySlotRect(panel, self._inventoryTop, index)
            if slotRect.collidepoint(event.pos):
                if index in self._selectedSoldiers:
                    self._selectedSoldiers.remove(index)
                else:
                    self._selectedSoldiers.append(index)
                self._selectedTowerSoldiers = []
                self._selectedSourceTower = None
                break

    # Open the dialog of an elevated bridge, which asks for its resistance.
    def _openEdge(self, origin, destination):
        self._edgeEndpoints = (origin, destination)
        existing = self._orchestrator.getMapEdge(origin, destination)
        text = ""
        self._edgeType = "bridge"
        if existing is not None:
            self._edgeType = existing.getType()
            if existing.getType() == "bridge":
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
            orderTransports = {"orderFeet": "feet", "orderMotorcycle": "motorcycle", "orderHelicopter": "helicopter"}

            if buttonId == "finishMap":
                # A new deployment starts without the selection of a previous game
                if self._orchestrator.finishMap():
                    self._selectedSoldiers = []
                    self._selectedTowerSoldiers = []
                    self._selectedSourceTower = None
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
            elif buttonId == "sellSoldiers":
                if self._orchestrator.sellSoldier(self._selectedSoldiers):
                    self._selectedSoldiers = []
                    self._selectedTower = None
            elif buttonId in orderTransports:
                moved = False
                if self._selectedTowerSoldiers:
                    moved = self._orchestrator.moveTowerSoldiers(
                        self._selectedTowerSoldiers, self._selectedSourceTower, self._selectedTower,
                        orderTransports[buttonId],
                    )
                elif self._selectedSoldiers:
                    moved = self._orchestrator.orderTransport(
                        self._selectedSoldiers, self._selectedTower, orderTransports[buttonId])
                if moved:
                    self._selectedSoldiers = []
                    self._selectedTowerSoldiers = []
                    self._selectedSourceTower = None
                    self._selectedTower = None
            elif buttonId == "startMatch":
                if self._orchestrator.startMatch():
                    self._showLoading("Cargando convoy")
                    self._selectedSoldiers = []
                    self._selectedTowerSoldiers = []
                    self._selectedSourceTower = None
                    self._selectedTower = None

        elif self._currentScreen == "edge":
            if buttonId == "edgeBridge":
                self._edgeType = "bridge"
            elif buttonId == "edgePath":
                self._edgeType = "path"
            elif buttonId == "saveEdge":
                origin, destination = self._edgeEndpoints
                value = self._edgeInputs[0].toNumber()
                if self._edgeType == "path":
                    value = None
                if self._orchestrator.saveMapEdge(origin, destination, value=value,
                                                  edgeType=self._edgeType):
                    self._edgeEndpoints = None
                    self._orchestrator.setErrorMessage("")
                    self._currentScreen = "game"
                else:
                    return
            elif buttonId == "back":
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
            numberInput.setText(self._formatSetting(values[numberInput.getId()]))
            numberInput.setActive(False)
        layouts = self._createSettingsInputs()
        for field, layout in zip(self._settingsInputs, layouts):
            field.setRect(layout.getRect())
        self._currentScreen = "settings"

    # Text of a setting for its field: a decimal number keeps at most three decimals and no trailing
    # zeros (2.7777 -> "2.778", 0.086 -> "0.086", 30.0 -> "30"), so it fits inside the field.
    def _formatSetting(self, value):
        if isinstance(value, float):
            return format(value, ".3f").rstrip("0").rstrip(".")
        return str(value)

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
            self._drawMenuBackground()
            self._drawTitle("WarGraph", subtitle="Defiende las torres y detén al convoy enemigo")
            self._menuRenderer.drawVersus(self._pixelTraductor, self._font, (self._dimensions[0] // 2, 276))
        elif self._currentScreen == "loading":
            self._drawLoading()
        elif self._currentScreen == "result":
            self._drawResult()
        elif self._currentScreen == "newGame":
            self._drawMenuBackground()
            self._drawTitle("Nueva Partida")
            errorMessage = self._orchestrator.getErrorMessage()
            if errorMessage:
                # Under the card of the menu, with a small gap
                self._panelRenderer.drawMessageBox(self._pixelTraductor, errorMessage, top=514,
                                                   topRight=self._orchestrator.getScenarioSource() == "ai")
        elif self._currentScreen == "settings":
            self._drawMenuBackground()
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
        centerX, centerY = self._pixelTraductor.getRect().center
        title = self._font.render(self._loadingMessage, True, (248, 237, 208))
        self._pixelTraductor.blit(title, title.getRect(center=(centerX, centerY - 24)))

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

        self._pixelTraductor.blit(title, title.getRect(center=(centerX, 200)))
        convoy = self._orchestrator.getConvoy()
        elapsedTime = self._orchestrator.getElapsedMatchTime()
        timeText = self._panelRenderer.formatTime(elapsedTime)
        lines = [
            reason,
            "Tiempo de partida: " + timeText,
            "Máquinas vivas: " + str(convoy.getAliveCount()) + " de " + str(len(convoy.getMachines())),
        ]
        for index in range(len(lines)):
            text = self._messageFont.render(lines[index], True, (240, 230, 216))
            self._pixelTraductor.blit(text, text.getRect(center=(centerX, 280 + index * 40)))

    def _drawEdgeDialog(self):
        dialog = self._edgeDialogRect()
        self._pixelTraductor.rect((38, 36, 48), dialog, border_radius=8)
        self._pixelTraductor.rect((222, 190, 125), dialog, width=2, border_radius=8)

        origin, destination = self._edgeEndpoints
        title = self._font.render(f"Conexión {origin} – {destination}", True, (248, 237, 208))
        oldClip = self._pixelTraductor.getClip()
        self._pixelTraductor.setClip(dialog.inflate(-16, -8))
        self._pixelTraductor.blit(title, title.getRect(center=(dialog.centerx, dialog.y + 36)))
        if self._edgeType == "bridge":
            self._drawNumberInput(self._edgeInputs[0])

        error = self._orchestrator.getErrorMessage()
        if error:
            message = self._smallFont.render(error, True, (255, 152, 143))
            self._pixelTraductor.blit(message, message.getRect(center=(dialog.centerx, dialog.bottom - 27)))
        self._pixelTraductor.setClip(oldClip)

    def _drawMap(self):
        renderer = self._mapRenderer
        area = renderer.getMapArea()
        scale = renderer.getScale(self._orchestrator.getScenario())
        self._pixelTraductor.setClip(area)

        # RV only explains the tower planning: during the match the attacks use the Ref circle
        showWatchRadius = True
        if self._orchestrator.getPhase() in ("loading", "playing", "finished"):
            showWatchRadius = False

        self._orchestrator.renderMap(partial(renderer.drawTerrain, self._pixelTraductor),
                                     partial(
                                         renderer.drawGraph,
                                         self._pixelTraductor,
                                         scale=scale,
                                         movePreview=self._movePreview,
                                         showWatchRadius=showWatchRadius,
                                     ))

        # Layers: route of the convoy, towers with their soldiers, travellers, convoy and the attacks on top
        convoyPosition = self._orchestrator.getConvoyPosition()
        shots = self._orchestrator.getRecentShots(extraRealTime=self._resultDelay)

        # The plate and the panel card show the convoy as the player sees it: an attack changes them
        # when its animation reaches the convoy
        formation = None
        if convoyPosition is not None:
            formation = renderer.getVisibleFormation(self._orchestrator.getConvoyFormation(), shots)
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
            selectedSoldiers=self._selectedTowerSoldiers,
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
                formation=formation,
                icons=self._panelRenderer.getSmallIcons(),
                resistanceStyle=self._panelRenderer.getResistanceStyle,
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
        self._pixelTraductor.setClip(None)

        # Side panel: the editor while the map is built, the tower planning afterwards.
        # The edge dialog shows its own error, so the panel only shows it on the "game" screen.
        panel = self._panelRect()
        # Editor while the map is built; during deployment the planning legend over the map, during
        # play the notes of the convoy over the map, and in both the shop on the right
        phase = self._orchestrator.getPhase()
        if phase == "edit":
            self._panelRenderer.drawEditor(self._pixelTraductor, panel, self._orchestrator.getEditMode())
        elif phase == "finished":
            self._panelRenderer.drawMatch(
                self._pixelTraductor,
                panel,
                self._orchestrator.getElapsedMatchTime(),
                self._orchestrator.getTowers(),
                convoyFormation=formation,
                convoyDecision=self._orchestrator.getConvoyDecision(),
                lastAttack=self._orchestrator.getLastAttack(),
            )
        else:
            matchTime = None
            if phase == "playing":
                matchTime = self._orchestrator.getElapsedMatchTime()
                self._panelRenderer.drawMatchNotes(
                    self._pixelTraductor,
                    area,
                    convoyDecision=self._orchestrator.getConvoyDecision(),
                    lastAttack=self._orchestrator.getLastAttack(),
                )
            else:
                self._panelRenderer.drawPlanning(self._pixelTraductor, area, self._orchestrator.getTowerPlanner())

            self._panelRenderer.drawShop(
                self._pixelTraductor, panel, self._orchestrator.getResourceManager(),
                shopRows=self._shopRows, inventoryTop=self._inventoryTop,
                selectedSoldiers=self._selectedSoldiers, selectedTower=self._selectedTower,
                deploymentManager=self._orchestrator.getDeploymentManager(),
                helicopterInfoY=self._helicopterInfoY,
                matchTime=matchTime,
                selectedTowerSoldiers=self._selectedTowerSoldiers,
                selectedSourceTower=self._selectedSourceTower,
            )

        # The error of the last command, in every phase, at the bottom of the map: it never covers the
        # panel buttons. The edge dialog shows its own error, so only the "game" screen draws it here.
        if self._currentScreen == "game":
            errorMessage = self._orchestrator.getErrorMessage()
            if errorMessage:
                self._panelRenderer.drawMessageBox(self._pixelTraductor, errorMessage, area=area, alignBottom=True)

    # Title of a menu screen in the style of the backdrop, with an optional subtitle under its divider.
    def _drawTitle(self, text, subtitle=""):
        centerX = self._dimensions[0] // 2
        self._menuRenderer.drawTitle(self._pixelTraductor, self._titleFont, text, (centerX, 150))

        if subtitle:
            surface = self._messageFont.render(subtitle, True, (224, 221, 215))
            self._pixelTraductor.blit(surface, surface.getRect(center=(centerX, 222)))

    # Animated tactical map of the menus and the card that keeps the title and the controls readable.
    def _drawMenuBackground(self):
        self._menuRenderer.draw(self._pixelTraductor, pygame.time.get_ticks() / 1000)
        self._menuRenderer.drawPanel(self._pixelTraductor, self._menuPanelRect())

    # Card behind the title and the controls of the current menu screen: the title band joined with
    # its buttons and, on "settings", with every field and the label drawn to its left.
    def _menuPanelRect(self):
        panel = pygame.Rect(0, 88, 520, 128)
        panel.centerx = self._dimensions[0] // 2
        for button in self._buttons[self._currentScreen]:
            panel.union_ip(button.rect)

        if self._currentScreen == "settings":
            for numberInput in self._settingsInputs:
                rect = numberInput.getRect()
                labelWidth = self._messageFont.size(numberInput.getLabel())[0]
                labelLeft = rect.left - 20 - labelWidth
                panel.union_ip(pygame.Rect(labelLeft, rect.top, rect.right - labelLeft, rect.height))

        # Room around the content, and more under the last row of controls
        panel = panel.inflate(64, 0)
        panel.height += 28
        return panel

    # Draw an error message in red under the buttons.
    def _drawErrorMessage(self, text):
        surface = self._messageFont.render(text, True, (230, 90, 90))
        self._pixelTraductor.blit(surface, surface.getRect(center=(self._dimensions[0] // 2, 520)))

    def _drawButton(self, button):
        # Draw a button, lighter while the mouse is over it. The main action of a phase stands out in
        # amber and selling in dark red; every other button keeps the green style.
        styles = {
            "finishMap": "primary",
            "startMatch": "primary",
            "sellSoldiers": "danger",
        }
        style = styles.get(button.id, "default")
        hovered = button.rect.collidepoint(self._pixelTraductor.toLayout(pygame.mouse.get_pos()))

        if style == "primary":
            color = (168, 116, 36)
            borderColor = (246, 198, 98)
        elif style == "danger":
            color = (110, 48, 44)
            borderColor = (226, 120, 110)
        else:
            color = (60, 80, 60)
            borderColor = (200, 200, 200)

        # Hovered: the same colour, lighter
        if hovered:
            color = (min(255, color[0] + 30), min(255, color[1] + 30), min(255, color[2] + 30))

        self._pixelTraductor.rect(color, button.rect, border_radius=8)
        self._pixelTraductor.rect(borderColor, button.rect, width=2, border_radius=8)

        # The text follows the height of the button: menu buttons (60 px), panel buttons (44 px), shop buttons (30 px)
        font = self._font
        if button.rect.height < 36:
            font = self._smallFont
        elif button.rect.height < 50:
            font = self._messageFont

        label = font.render(button.name, True, (240, 240, 240))
        self._pixelTraductor.blit(label, label.getRect(center=button.rect.center))

    def _drawNumberInput(self, numberInput):
        # Draw the label on the left and the field on the right, highlighted while it is selected.
        rect = numberInput.getRect()
        label = self._messageFont.render(numberInput.getLabel(), True, (230, 230, 230))
        self._pixelTraductor.blit(label, label.getRect(midright=(rect.left - 20, rect.centery)))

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
        self._pixelTraductor.blit(surface, surface.getRect(midleft=(rect.left + 10, rect.centery)))
