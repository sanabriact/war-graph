# Keeps the simulation events ordered by (time, priority, sequence).
# It only knows logical time: it never imports pygame, so it can be tested
# without opening a window.

from logic.event import Event
from structures.queue import PriorityQueue


class EventManager:
    def __init__(self):
        self._eventQueue = PriorityQueue()   # pending events, earliest first
        self._nextSequence = 0               # final tie-breaker, grows on every schedule

    def getEventQueue(self):
        return self._eventQueue

    def setEventQueue(self, eventQueue):
        self._eventQueue = eventQueue

    def getNextSequence(self):
        return self._nextSequence

    def setNextSequence(self, nextSequence):
        self._nextSequence = nextSequence

    def schedule(self, time, priority, eventType, data):
        # Create an event, store it and return it so it can be cancelled later.
        event = Event(time, priority, self._nextSequence, eventType, data)
        self._nextSequence += 1
        self._eventQueue.push(event)
        return event

    def cancel(self, event):
        # Lazy cancellation: the event stays in the heap and is skipped when popped.
        event.setCancelled(True)

    def popDueEvents(self, currentTime):
        # Remove and return, in order, every non-cancelled event with time <= currentTime.
        dueEvents = []
        while not self._eventQueue.isEmpty() and self._eventQueue.peek().getTime() <= currentTime:
            event = self._eventQueue.pop()
            if not event.getCancelled():
                dueEvents.append(event)
        return dueEvents

    def hasPendingEvents(self):
        return not self._eventQueue.isEmpty()
