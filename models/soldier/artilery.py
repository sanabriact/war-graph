from models.soldier.soldier import Soldier
class Artillery(Soldier):
    def __init__(self, coordinates):
        super().__init__(kind="artillery", cost=500, damage=100, frequency=0.2, range=15, coordinates=coordinates)
