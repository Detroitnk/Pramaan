import psutil
import time

def get_ram_mb():
    process = psutil.Process()
    return round(process.memory_info().rss / 1024 / 1024, 2)

def get_cpu_percent():
    process = psutil.Process()
    return process.cpu_percent(interval=0.1)

def run():
    return {
        "idle_ram_mb": get_ram_mb(),
        "idle_cpu_percent": get_cpu_percent()
    }

if __name__ == "__main__":
    print(run())
