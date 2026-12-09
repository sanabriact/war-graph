from models.soldier.soldier import Soldier
class Sniper(Soldier):
    def __init__(self):
        # Rbase of the statement (20 m) times 1.6, the same factor for every kind, so it fits the map size
        super().__init__(kind="sniper", cost=300, damage=50, frequency=0.5, range=32)
