from models.convoy.machine import Machine


class Truck(Machine):
    def __init__(self, machineId):
        super().__init__(kind="truck", machineId=machineId, maxResistance=100, reward=100)
