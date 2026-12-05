from models.convoy.machine import Machine


class Tank(Machine):
    def __init__(self, machineId):
        super().__init__(kind="tank", machineId=machineId, maxResistance=200, reward=150)
