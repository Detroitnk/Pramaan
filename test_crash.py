import os
import time

def crash_test():
    print(f"[PID {os.getpid()}] Acquiring lock...")
    from app.migrations.lock import MigrationLock
    lock = MigrationLock()
    lock.acquire()
    print(f"[PID {os.getpid()}] Lock acquired. Simulating hard crash (os._exit)...")
    os._exit(1)

if __name__ == "__main__":
    crash_test()
