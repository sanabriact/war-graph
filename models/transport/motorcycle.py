from models.transport.transport import Transport
class Motorcycle(Transport):
    def __init__(self, velocity):
        super().__init__(capacity=2, velocity=velocity)