import socket
import sys
import time

output = sys.argv[1]
with socket.create_connection(('127.0.0.1', 4444), timeout=5) as monitor:
    monitor.settimeout(10)
    monitor.recv(4096)
    monitor.sendall(f'screendump {output}\n'.encode())
    time.sleep(1)
    print(monitor.recv(4096).decode(errors='replace'))
