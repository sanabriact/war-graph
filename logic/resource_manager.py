# Money and soldiers bought (section 10 of the statement). It never imports pygame.
# availableMoney can be spent now; reservedMoney is promised to an operation that has not
# finished yet (e.g. a helicopter flight). No operation may leave a negative balance.
class ResourceManager:
    def __init__(self, availableMoney, costs):
        self._availableMoney = availableMoney
        self._reservedMoney = 0        # money promised to operations still running
        self._costs = costs            # dict: resource name -> cost ("infantry", "sniper", "artillery", "helicopterFlight")
        self._inventory = []           # soldiers bought that wait at the base for a transport order
        self._errorMessage = ""        # why the last operation failed, "" if it did not

    def getAvailableMoney(self):
        return self._availableMoney

    def setAvailableMoney(self, availableMoney):
        self._availableMoney = availableMoney

    def getReservedMoney(self):
        return self._reservedMoney

    def setReservedMoney(self, reservedMoney):
        self._reservedMoney = reservedMoney

    def getCosts(self):
        return self._costs

    def setCosts(self, costs):
        self._costs = costs

    def getInventory(self):
        return self._inventory

    def setInventory(self, inventory):
        self._inventory = inventory

    def getErrorMessage(self):
        return self._errorMessage

    def setErrorMessage(self, errorMessage):
        self._errorMessage = errorMessage

    # Pay for a soldier and keep it in the inventory.
    # Return True, or False with errorMessage and nothing changed when the money is not enough.
    def purchase(self, soldier):
        cost = soldier.getCost()
        if cost > self._availableMoney:
            self._errorMessage = ("Saldo insuficiente: la compra cuesta " + str(cost) +
                                  " y hay " + str(self._availableMoney) + " disponibles.")
            return False

        self._availableMoney -= cost
        self._inventory.append(soldier)
        self._errorMessage = ""
        return True

    # Sell selected soldiers still waiting in the inventory and refund their full price.
    # Validate the complete selection before changing money or inventory.
    def sell(self, inventoryIndexes):
        if not isinstance(inventoryIndexes, list) or not inventoryIndexes:
            self._errorMessage = "Selecciona al menos un soldado disponible para vender."
            return False

        inventory = self._inventory
        selectedIndexes = set()
        refund = 0
        for index in inventoryIndexes:
            if type(index) is not int or index < 0 or index >= len(inventory):
                self._errorMessage = "La selección contiene un soldado que ya no está disponible."
                return False
            if index in selectedIndexes:
                self._errorMessage = "No se puede vender dos veces el mismo soldado."
                return False
            selectedIndexes.add(index)
            refund += inventory[index].getCost()

        remainingInventory = []
        for index in range(len(inventory)):
            if index not in selectedIndexes:
                remainingInventory.append(inventory[index])

        self._inventory = remainingInventory
        self._availableMoney += refund
        self._errorMessage = ""
        return True

    # Promise amount to an operation that has just started (e.g. a helicopter flight): it moves
    # from available to reserved. Return True, or False with errorMessage and nothing changed.
    def reserve(self, amount):
        if amount > self._availableMoney:
            self._errorMessage = ("Saldo insuficiente: la operación cuesta " + str(amount) +
                                  " y hay " + str(self._availableMoney) + " disponibles.")
            return False

        self._availableMoney -= amount
        self._reservedMoney += amount
        self._errorMessage = ""
        return True

    # The operation finished: the money reserved for it is spent.
    def chargeReserved(self, amount):
        self._reservedMoney -= amount

    # Reward of a destroyed machine (section 10): Machine.takeDamage gives it only once,
    # and it is added to the available money.
    def addReward(self, amount):
        if amount > 0:
            self._availableMoney += amount
