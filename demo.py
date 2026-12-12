from contextlib import contextmanager
import json
import socket
from threading import Thread
from filterbank import Server


@contextmanager
def running():
    with Server() as server:
        thread = Thread(target=server.serve_forever, args=(0.02,))
        thread.start()
        try:
            yield server.server_address
        finally:
            server.shutdown()
            thread.join()


@contextmanager
def client(address):
    with socket.create_connection(address, 3) as connection, connection.makefile('rwb') as stream:
        def send(**request):
            stream.write(json.dumps(request).encode() + b'\n')
            stream.flush()
            return json.loads(stream.readline())
        yield send


if __name__ == '__main__':
    with running() as address, client(address) as probe, client(address) as control:
        print(probe(op='feed', samples=[10, 13]))
        print(control(op='tune', expected=0, taps=[1, -1], divisor=1))
        print(control(op='tune', expected=0, taps=[0], divisor=1))
        print(probe(op='feed', samples=[20, 16]))
