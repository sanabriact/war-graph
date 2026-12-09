from models.soldier.soldier import Soldier
class Infantry(Soldier):
    def __init__(self):
        # Rbase of the statement (5 m) times 1.6, the same factor for every kind, so it fits the map size
        super().__init__(kind="infantry", cost=100, damage=10, frequency=1, range=8)

