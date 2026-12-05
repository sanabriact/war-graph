from math import dist


# Tower planning (section 4 of the statement). It never imports pygame.
# 1. Minimum spanning tree TE of the elevated graph GE, from the base, weighted by the time on foot.
# 2. DT(B, p): time on foot from the base to each vertex p following TE.
# 3. Rounds: every remaining candidate is scored with S(p) = C(p) / (1 + DT(B, p) / D0), where C(p)
#    is the length of the maze corridors watched by p that are still uncovered. The best candidate
#    of the round becomes a tower and leaves the candidates; its corridors become covered.
#    It stops after K towers or when the best candidate of a round adds no coverage.
# Ties: higher score, then lower DT(B, p), then lexicographic label.
class TowerPlanner:
    def __init__(self, elevatedGraph, mazeGraph, scoreTime, maxTowers):
        self._elevatedGraph = elevatedGraph   # GE: positions of the human forces
        self._mazeGraph = mazeGraph           # GM: corridors of the convoy
        self._scoreTime = scoreTime           # D0, reference time of S(p)
        self._maxTowers = maxTowers           # K, maximum number of towers
        self._baseLabel = ""                  # label of the BASE vertex of GE
        self._supplyTree = []                 # edges of TE
        self._treeTimes = {}                  # label -> DT(B, label), only vertexes reachable from the base
        self._watchedCorridors = {}           # candidate label -> list of GM edges it watches
        self._towerLabels = []                # chosen towers, in the order of the rounds
        self._coveredCorridors = set()        # GM edges watched by the chosen towers
        self._rounds = []                     # one dictionary per round: label, score, coverage, treeTime
        self._totalLength = 0.0               # length of every corridor of GM
        self._totalCoverage = 0.0             # length of the corridors watched by the chosen towers

    def getElevatedGraph(self):
        return self._elevatedGraph

    def setElevatedGraph(self, elevatedGraph):
        self._elevatedGraph = elevatedGraph

    def getMazeGraph(self):
        return self._mazeGraph

    def setMazeGraph(self, mazeGraph):
        self._mazeGraph = mazeGraph

    def getScoreTime(self):
        return self._scoreTime

    def setScoreTime(self, scoreTime):
        self._scoreTime = scoreTime

    def getMaxTowers(self):
        return self._maxTowers

    def setMaxTowers(self, maxTowers):
        self._maxTowers = maxTowers

    def getBaseLabel(self):
        return self._baseLabel

    def setBaseLabel(self, baseLabel):
        self._baseLabel = baseLabel

    def getSupplyTree(self):
        return self._supplyTree

    def setSupplyTree(self, supplyTree):
        self._supplyTree = supplyTree

    def getTreeTimes(self):
        return self._treeTimes

    def setTreeTimes(self, treeTimes):
        self._treeTimes = treeTimes

    def getWatchedCorridors(self):
        return self._watchedCorridors

    def setWatchedCorridors(self, watchedCorridors):
        self._watchedCorridors = watchedCorridors

    def getTowerLabels(self):
        return self._towerLabels

    def setTowerLabels(self, towerLabels):
        self._towerLabels = towerLabels

    def getCoveredCorridors(self):
        return self._coveredCorridors

    def setCoveredCorridors(self, coveredCorridors):
        self._coveredCorridors = coveredCorridors

    def getRounds(self):
        return self._rounds

    def setRounds(self, rounds):
        self._rounds = rounds

    def getTotalLength(self):
        return self._totalLength

    def setTotalLength(self, totalLength):
        self._totalLength = totalLength

    def getTotalCoverage(self):
        return self._totalCoverage

    def setTotalCoverage(self, totalCoverage):
        self._totalCoverage = totalCoverage

    # Run the whole planning. Return "" if it worked, otherwise the error message.
    def plan(self):
        self._towerLabels = []
        self._coveredCorridors = set()
        self._rounds = []
        self._totalCoverage = 0.0

        self._baseLabel = self._findBase()
        if not self._baseLabel:
            return "El grafo elevado necesita una base (BASE) para planear las torres."

        self._supplyTree = self._elevatedGraph.prim(self._baseLabel, weightKey="feet")
        self._treeTimes = self._computeTreeTimes()

        corridors = self._collectCorridors()
        self._totalLength = 0.0
        for corridor in corridors:
            self._totalLength += corridor.getLength()

        self._watchedCorridors = self._computeWatchedCorridors(corridors)
        self._chooseTowers()
        return ""

    def _findBase(self):
        for vertex in self._elevatedGraph.getVertexes().values():
            if vertex.getType() == "BASE":
                return vertex.getLabel()
        return ""

    # DT(B, p) for every vertex of TE: a walk of the tree from the base adding times on foot.
    def _computeTreeTimes(self):
        adjacency = {}
        for edge in self._supplyTree:
            firstLabel, secondLabel = edge.getLabels()
            weight = edge.getTimes()["feet"]
            adjacency.setdefault(firstLabel, []).append((secondLabel, weight))
            adjacency.setdefault(secondLabel, []).append((firstLabel, weight))

        treeTimes = {self._baseLabel: 0.0}
        pending = [self._baseLabel]
        while pending:
            label = pending.pop()
            for neighbourLabel, weight in adjacency.get(label, []):
                if neighbourLabel not in treeTimes:
                    treeTimes[neighbourLabel] = treeTimes[label] + weight
                    pending.append(neighbourLabel)
        return treeTimes

    # Every corridor of GM once (each edge is shared by its two endpoints).
    def _collectCorridors(self):
        corridors = []
        seen = set()
        for vertex in self._mazeGraph.getVertexes().values():
            for edge in vertex.getEdges():
                if edge not in seen:
                    seen.add(edge)
                    corridors.append(edge)
        return corridors

    # Candidates are the vertexes of TE except the base (positions outside TE cannot be chosen).
    # A corridor is watched when the horizontal distance to its midpoint does not exceed RV.
    def _computeWatchedCorridors(self, corridors):
        mazeVertexes = self._mazeGraph.getVertexes()
        midpoints = []
        for corridor in corridors:
            firstLabel, secondLabel = corridor.getLabels()
            first = mazeVertexes[firstLabel].getCoordinates()
            second = mazeVertexes[secondLabel].getCoordinates()
            midpoints.append(((first[0] + second[0]) / 2, (first[1] + second[1]) / 2))

        elevatedVertexes = self._elevatedGraph.getVertexes()
        watchedCorridors = {}
        for label in self._treeTimes:
            if label != self._baseLabel:
                vertex = elevatedVertexes[label]
                watched = []
                for position in range(len(corridors)):
                    if dist(vertex.getCoordinates(), midpoints[position]) <= vertex.getWatchRadius():
                        watched.append(corridors[position])
                watchedCorridors[label] = watched
        return watchedCorridors

    # Rounds of S(p) over the remaining candidates until K towers or no new coverage.
    def _chooseTowers(self):
        candidates = sorted(self._watchedCorridors)

        while len(self._towerLabels) < self._maxTowers:
            bestLabel = ""
            bestScore = 0.0
            bestCoverage = 0.0
            for label in candidates:
                if label not in self._towerLabels:
                    coverage = self._pendingCoverage(label)
                    score = coverage / (1 + self._treeTimes[label] / self._scoreTime)
                    if self._isBetter(label, score, bestLabel, bestScore):
                        bestLabel = label
                        bestScore = score
                        bestCoverage = coverage

            # The best candidate of this round adds no new coverage
            if not bestLabel:
                break

            self._towerLabels.append(bestLabel)
            for corridor in self._watchedCorridors[bestLabel]:
                self._coveredCorridors.add(corridor)
            self._totalCoverage += bestCoverage
            self._rounds.append({
                "label": bestLabel,
                "score": bestScore,
                "coverage": bestCoverage,
                "treeTime": self._treeTimes[bestLabel],
            })

    # C(p): length of the corridors watched by label that no chosen tower covers yet.
    def _pendingCoverage(self, label):
        coverage = 0.0
        for corridor in self._watchedCorridors[label]:
            if corridor not in self._coveredCorridors:
                coverage += corridor.getLength()
        return coverage

    # Only a positive score can win; ties go to the lower DT(B, p) and then to the smaller label.
    def _isBetter(self, label, score, bestLabel, bestScore):
        if score <= 0:
            return False

        if not bestLabel:
            return True

        if score != bestScore:
            return score > bestScore

        if self._treeTimes[label] != self._treeTimes[bestLabel]:
            return self._treeTimes[label] < self._treeTimes[bestLabel]

        return label < bestLabel
