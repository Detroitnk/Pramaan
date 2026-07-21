import os
import tempfile
import time
import tracemalloc
from pathlib import Path

# Add the project root to sys.path so we can import folderhash
import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from folderhash.scanner import FolderScanner
from folderhash.hasher import HashEngine
from folderhash.algorithms import build_default_registry

def create_dataset(root_dir: Path, num_files: int, file_size_bytes: int):
    print(f"Generating {num_files} files of size {file_size_bytes} bytes in {root_dir}...")
    for i in range(num_files):
        file_path = root_dir / f"test_file_{i}.bin"
        # Write random bytes (or just zeros for speed)
        file_path.write_bytes(b"0" * file_size_bytes)
    print("Dataset generation complete.")

def run_benchmark(dataset_dir: Path, num_files: int, file_size_bytes: int):
    print("\n--- Starting Benchmark ---")
    
    scanner = FolderScanner(
        root=dataset_dir
    )
    registry = build_default_registry()
    algo = registry.get("SHA256")
    engine = HashEngine([algo], chunk_size=8192)

    tracemalloc.start()
    start_time = time.perf_counter()
    
    # Run synchronous scan and hash
    results = []
    for record in scanner.scan():
        result = engine.hash_file(record)
        results.append(result)
        
    end_time = time.perf_counter()
    current, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    elapsed = end_time - start_time
    files_per_sec = num_files / elapsed if elapsed > 0 else 0
    mb_per_sec = (num_files * file_size_bytes / (1024 * 1024)) / elapsed if elapsed > 0 else 0
    peak_mb = peak / (1024 * 1024)
    
    print(f"Elapsed Time: {elapsed:.4f} seconds")
    print(f"Files Processed: {len(results)}")
    print(f"Files/sec: {files_per_sec:.2f}")
    print(f"Throughput (MB/s): {mb_per_sec:.2f}")
    print(f"Peak Memory: {peak_mb:.2f} MB")
    
    return {
        "elapsed": elapsed,
        "files_per_sec": files_per_sec,
        "mb_per_sec": mb_per_sec,
        "peak_mb": peak_mb
    }

if __name__ == "__main__":
    num_files = 1000
    file_size = 4096 # 4KB files
    
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        create_dataset(tmp_path, num_files, file_size)
        
        # Warmup (optional)
        print("Running warmup...")
        scanner = FolderScanner(tmp_path)
        registry = build_default_registry()
        algo = registry.get("SHA256")
        engine = HashEngine([algo])
        for record in scanner.scan(): engine.hash_file(record)
        
        metrics = run_benchmark(tmp_path, num_files, file_size)
        
        # Output format easy to parse or write to markdown
        print("\n--- JSON OUTPUT ---")
        import json
        print(json.dumps(metrics, indent=2))
