from models.soldier.soldier import Soldier
class Sniper(Soldier):
    def __init__(self, coordinates):
        super().__init__(kind="sniper", cost=300, damage=50, frequency=0.5, range=20, coordinates=coordinates)
