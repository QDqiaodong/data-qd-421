from collections import deque
import json
from socketserver import StreamRequestHandler, ThreadingTCPServer
from threading import Lock


def vector(values, limit):
    if not isinstance(values, list) or not 1 <= len(values) <= limit:
        raise ValueError('invalid vector length')
    if any(type(value) is not int or not -32768 <= value <= 32767 for value in values):
        raise ValueError('signed 16-bit values required')
    return tuple(values)


class Bank:
    def __init__(self):
        self.lock = Lock()
        self.kernel = (0, (1,), 1)

    def tune(self, expected, taps, divisor):
        coefficients = vector(taps, 64)
        if type(divisor) is not int or not 1 <= divisor <= 65536:
            raise ValueError('invalid divisor')
        with self.lock:
            if type(expected) is not int or self.kernel[0] != expected:
                raise ValueError('stale generation')
            self.kernel = (expected + 1, coefficients, divisor)
            return {'generation': expected + 1}

    def feed(self, history, values):
        samples = vector(values, 512)
        with self.lock:
            generation, taps, divisor = self.kernel
        output = []
        for sample in samples:
            history.appendleft(sample)
            total = sum(weight * raw for weight, raw in zip(taps, history))
            output.append(max(-32768, min(32767, total // divisor)))
        return {'generation': generation, 'samples': output}


class Channel(StreamRequestHandler):
    def handle(self):
        history = deque(maxlen=64)
        while line := self.rfile.readline(8193):
            if len(line) > 8192 or not line.endswith(b'\n'):
                self.wfile.write(b'{"error":"invalid frame"}\n')
                return
            try:
                request = json.loads(line)
                match request:
                    case {'op': 'feed', 'samples': values}:
                        response = self.server.bank.feed(history, values)
                    case {'op': 'tune', 'expected': expected, 'taps': taps, 'divisor': divisor}:
                        response = self.server.bank.tune(expected, taps, divisor)
                    case _:
                        raise ValueError('invalid request')
            except (ValueError, RecursionError) as error:
                response = {'error': str(error)}
            self.wfile.write(json.dumps(response).encode() + b'\n')


class Server(ThreadingTCPServer):
    daemon_threads = True

    def __init__(self, port=0):
        self.bank = Bank()
        super().__init__(('127.0.0.1', port), Channel)


if __name__ == '__main__':
    with Server(7700) as server:
        server.serve_forever()
