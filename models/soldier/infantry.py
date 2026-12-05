from models.soldier.soldier import Soldier
class Infantry(Soldier):
    def __init__(self, coordinates):
        super().__init__(kind="infantry", cost=100, damage=10, frequency=1, range=5, coordinates=coordinates)

