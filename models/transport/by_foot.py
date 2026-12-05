from models.transport.transport import Transport
class ByFoot(Transport):
    def __init__(self, velocity):
        super().__init__(capacity=1, velocity=velocity)