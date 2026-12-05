# Configurable values of a game. Each attribute matches one "params" key of
# data/scenario_schema.txt (shown next to it), except dimensions, towerHeight, watchRadius
# and corridorVelocity, which are not in "params".
class Settings:
    def __init__(self, dimensions, k, do, theta, hn, alpha, tp, budget, beta, helicopterCost,
                 helicopterSpeed, towerHeight, watchRadius, corridorVelocity):
        self._dimensions = dimensions            # [width, height] of the map
        self._k = k                              # config_towers: max number of towers
        self._do = do                            # config_score_time: D0, reference time in S(p)
        self._theta = theta                      # config_angle: angle in degrees (0 to 360)
        self._hn = hn                            # config_helicopter_uses: times the helicopter can be used
        self._alpha = alpha                      # config_evading_damage_time: time the convoy is willing to lose to avoid damage
        self._tp = tp                            # config_bridges_reconstruction_time: time to rebuild a bridge
        self._budget = budget                    # config_budget: coins at the start of the game
        self._beta = beta                        # config_beta: height factor of Ref = Rbase * (1 + beta * z)
        self._helicopterCost = helicopterCost    # config_helicopter_cost: coins paid for each flight
        self._helicopterSpeed = helicopterSpeed  # config_helicopter_speed: metres per second
        self._towerHeight = towerHeight          # z of an elevated vertex without "height" (metres)
        self._watchRadius = watchRadius          # RV of an elevated vertex without "watch_radius" (metres)
        self._corridorVelocity = corridorVelocity  # velocity (m/s) of the maze corridors made in the manual editor

    def getDimensions(self):
        return self._dimensions

    def setDimensions(self, dimensions):
        self._dimensions = dimensions

    def getK(self):
        return self._k

    def setK(self, k):
        self._k = k

    def getDo(self):
        return self._do

    def setDo(self, do):
        self._do = do

    def getTheta(self):
        return self._theta

    def setTheta(self, theta):
        self._theta = theta

    def getHn(self):
        return self._hn

    def setHn(self, hn):
        self._hn = hn

    def getAlpha(self):
        return self._alpha

    def setAlpha(self, alpha):
        self._alpha = alpha

    def getTp(self):
        return self._tp

    def setTp(self, tp):
        self._tp = tp

    def getBudget(self):
        return self._budget

    def setBudget(self, budget):
        self._budget = budget

    def getBeta(self):
        return self._beta

    def setBeta(self, beta):
        self._beta = beta

    def getHelicopterCost(self):
        return self._helicopterCost

    def setHelicopterCost(self, helicopterCost):
        self._helicopterCost = helicopterCost

    def getHelicopterSpeed(self):
        return self._helicopterSpeed

    def setHelicopterSpeed(self, helicopterSpeed):
        self._helicopterSpeed = helicopterSpeed

    def getTowerHeight(self):
        return self._towerHeight

    def setTowerHeight(self, towerHeight):
        self._towerHeight = towerHeight

    def getWatchRadius(self):
        return self._watchRadius

    def setWatchRadius(self, watchRadius):
        self._watchRadius = watchRadius

    def getCorridorVelocity(self):
        return self._corridorVelocity

    def setCorridorVelocity(self, corridorVelocity):
        self._corridorVelocity = corridorVelocity
