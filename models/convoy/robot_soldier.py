from models.convoy.machine import Machine


class RobotSoldier(Machine):
    def __init__(self, machineId):
        super().__init__(kind="robot", machineId=machineId, maxResistance=50, reward=50)
