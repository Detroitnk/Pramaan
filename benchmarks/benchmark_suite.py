import os
import sys
import json
import time

# Ensure app is in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from PySide6.QtWidgets import QApplication

def run_suite():
    print("Starting Benchmark Suite...")
    app = QApplication.instance() or QApplication(sys.argv)
    
    # Run in order
    import benchmark_startup
    import benchmark_memory
    import benchmark_icons
    import benchmark_tables
    import benchmark_progress
    
    results = {}
    
    # 1. Base memory
    mem_stats = benchmark_memory.run()
    results.update(mem_stats)
    
    # 2. Startup
    print("Running Startup Benchmark...")
    start_stats = benchmark_startup.run()
    results.update(start_stats)
    
    # 3. Icons
    print("Running Icons Benchmark...")
    icon_stats = benchmark_icons.run()
    results.update(icon_stats)
    
    # 4. Tables
    print("Running Tables Benchmark...")
    table_stats = benchmark_tables.run(app)
    results.update(table_stats)
    
    # 5. Progress/Scan
    print("Running Progress Benchmark...")
    prog_stats = benchmark_progress.run()
    results.update(prog_stats)
    
    # Add version
    from app.constants import DESKTOP_VERSION
    results["version"] = DESKTOP_VERSION
    
    print("\nBenchmark Results:")
    print(json.dumps(results, indent=2))
    
    # Save to history
    history_dir = os.path.join(os.path.dirname(__file__), "history")
    os.makedirs(history_dir, exist_ok=True)
    out_file = os.path.join(history_dir, f"v{DESKTOP_VERSION}.json")
    with open(out_file, "w") as f:
        json.dump(results, f, indent=2)
    print(f"Saved to {out_file}")

if __name__ == "__main__":
    run_suite()
