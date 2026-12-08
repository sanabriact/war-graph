import pygame

# Text field where the player types a number (settings screen).
# It only turns keyboard input into a number: the rules of each value are checked in logic/.
class NumberInput:
    # id: key of the value it edits ("params" name of the JSON schema), label: text shown next to it
    # rect: (x, y, width, height), allowDecimals: False for counts (towers, helicopter uses)
    def __init__(self, id, label, rect, allowDecimals):
        self._id = id
        self._label = label
        self._rect = pygame.Rect(rect)
        self._allowDecimals = allowDecimals
        self._text = ""          # what the player has typed
        self._active = False     # True while it receives the keyboard input
        self._maxLength = 8      # characters that fit inside the field; every limit of logic/ needs fewer

    def getId(self):
        return self._id

    def setId(self, id):
        self._id = id

    def getLabel(self):
        return self._label

    def setLabel(self, label):
        self._label = label

    def getRect(self):
        return self._rect

    def setRect(self, rect):
        self._rect = pygame.Rect(rect)

    def getAllowDecimals(self):
        return self._allowDecimals

    def setAllowDecimals(self, allowDecimals):
        self._allowDecimals = allowDecimals

    def getText(self):
        return self._text

    def setText(self, text):
        self._text = text

    def getActive(self):
        return self._active

    def setActive(self, active):
        self._active = active

    def getMaxLength(self):
        return self._maxLength

    def setMaxLength(self, maxLength):
        self._maxLength = maxLength

    # A click selects or deselects the field; while selected, it reads the typed keys.
    def handleInput(self, inputEvent):
        if inputEvent.type == pygame.MOUSEBUTTONDOWN and inputEvent.button == 1:
            self._active = self._rect.collidepoint(inputEvent.pos)
            
        elif self._active and inputEvent.type == pygame.KEYDOWN:
            if inputEvent.key == pygame.K_BACKSPACE:
                self._text = self._text[:-1]
                
            elif self._isAllowed(inputEvent.unicode):
                self._text += inputEvent.unicode

    # Digits always; the sign only at the start; one decimal point if decimals are allowed; nothing
    # once the text reaches maxLength. The sign is accepted so that logic/ can reject negative values
    # with a clear message.
    def _isAllowed(self, character):
        if len(self._text) >= self._maxLength:
            return False
        if character != "" and character in "0123456789":
            return True
        if character == "-":
            return self._text == ""
        if character == ".":
            return self._allowDecimals and "." not in self._text
        return False

    # Typed number (int or float), or None while the text is not a number ("", "-", ".").
    def toNumber(self):
        try:
            if self._allowDecimals:
                return float(self._text)
            return int(self._text)
        except ValueError:
            return None
