# Own queues, no standard library. Queue is FIFO (tower reservations);
# PriorityQueue is a binary min-heap for events ordered by
# (time, priority, sequence).


class Queue:
    def __init__(self):
        self._items = []
        self._front = 0                # index of the first element (O(1) dequeue)

    def getItems(self):
        return self._items[self._front:]

    def setItems(self, items):
        self._items = list(items)
        self._front = 0

    def enqueue(self, item):
        self._items.append(item)

    def dequeue(self):
        if self.isEmpty():
            return None
        item = self._items[self._front]
        self._front += 1
        return item

    def peek(self):
        return None if self.isEmpty() else self._items[self._front]

    def size(self):
        return len(self._items) - self._front

    def isEmpty(self):
        return self.size() == 0


class PriorityQueue:
    def __init__(self):
        self._heap = []                # children of i are at 2i+1 and 2i+2

    def getHeap(self):
        return self._heap

    def setHeap(self, heap):
        self._heap = heap

    def push(self, event):
        self._heap.append(event)
        self._siftUp(len(self._heap) - 1)

    def pop(self):
        if not self._heap:
            return None
        top = self._heap[0]
        last = self._heap.pop()
        if self._heap:
            self._heap[0] = last
            self._siftDown(0)
        return top

    def peek(self):
        return self._heap[0] if self._heap else None

    def size(self):
        return len(self._heap)

    def isEmpty(self):
        return len(self._heap) == 0

    def _less(self, i, j):
        a, b = self._heap[i], self._heap[j]
        return (a.getTime(), a.getPriority(), a.getSequence()) < \
               (b.getTime(), b.getPriority(), b.getSequence())

    def _swap(self, i, j):
        self._heap[i], self._heap[j] = self._heap[j], self._heap[i]

    def _siftUp(self, i):
        while i > 0:
            parent = (i - 1) // 2
            if self._less(i, parent):
                self._swap(i, parent)
                i = parent
            else:
                break

    def _siftDown(self, i):
        n = len(self._heap)
        while True:
            left, right, smallest = 2 * i + 1, 2 * i + 2, i
            if left < n and self._less(left, smallest):
                smallest = left
            if right < n and self._less(right, smallest):
                smallest = right
            if smallest == i:
                break
            self._swap(i, smallest)
            i = smallest
