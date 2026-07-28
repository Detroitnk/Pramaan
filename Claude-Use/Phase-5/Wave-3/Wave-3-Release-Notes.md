# Phase 5 — Wave 3 Release Notes

## Performance & Optimization

Wave 3 introduces significant performance improvements under the hood, ensuring PRAMAAN remains lightning fast and perfectly responsive even when analyzing hundreds of thousands of files.

### ⚡ Efficient Progress Updates
The background scanning and verification engines have been upgraded to intelligently throttle their progress updates to the UI (~10 times per second). Previously, scanning thousands of tiny files could overwhelm the application with progress events; the interface now remains responsive, allowing you to cancel operations smoothly regardless of scan speed.

### 🧠 Improved Memory Management
The Dashboard history tables now actively recycle their internal rows when paginating through large scan histories. This reduces "memory thrashing" (repeated destruction and recreation of interface elements) and stabilizes RAM usage when browsing long logs.

### 🔍 Faster Search Filtering
Typing into the Results Table search bar is now significantly faster. We bypassed an expensive internal Python check inside the table formatters, reducing micro-stutters when filtering through massive reports.
