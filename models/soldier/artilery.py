from models.soldier.soldier import Soldier
class Artillery(Soldier):
    def __init__(self):
        # Rbase of the statement (15 m) times 1.6, the same factor for every kind, so it fits the map size
        super().__init__(kind="artillery", cost=500, damage=100, frequency=0.2, range=24)
