class Queue:
    def __init__(self, isPriority):
        self._isPriority = isPriority
        self._items = []
        self._front = 0
        self._sequence = 0

    def queue(self, item, priority=None):
        if self._isPriority:
            self._insertByPriority(item, priority)
        else:
            self._items.append(item)

    def _insertByPriority(self, item, priority):
        if priority is None:
            raise ValueError("A priority is required for this queue")

        # The unique sequence breaks ties before the items themselves are compared.
        self._items.append((priority, self._sequence, item))
        self._sequence += 1
        self._siftUp(len(self._items) - 1)

    def dequeue(self):
        if self.isEmpty():
            return None

        item = self.next()
        if self._isPriority:
            last = self._items.pop()
            if self._items:
                self._items[0] = last
                self._siftDown(0)
        else:
            self._front += 1
            # Reclaim consumed slots while keeping FIFO removal amortized O(1).
            if self._front >= self.size():
                self._items = self._items[self._front:]
                self._front = 0
        return item

    def next(self):
        if self.isEmpty():
            return None
        if self._isPriority:
            return self._items[0][2]
        return self._items[self._front]

    def size(self):
        return len(self._items) - self._front

    def isEmpty(self):
        return self.size() == 0

    def _siftUp(self, index):
        while index > 0:
            parent = (index - 1) // 2
            if self._items[parent] <= self._items[index]:
                break
            self._swap(index, parent)
            index = parent

    def _siftDown(self, index):
        while True:
            left = 2 * index + 1
            right = left + 1
            smallest = index
            if left < len(self._items) and self._items[left] < self._items[smallest]:
                smallest = left
            if right < len(self._items) and self._items[right] < self._items[smallest]:
                smallest = right
            if smallest == index:
                break
            self._swap(index, smallest)
            index = smallest

    def _swap(self, first, second):
        self._items[first], self._items[second] = self._items[second], self._items[first]
