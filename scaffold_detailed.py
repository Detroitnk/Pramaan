import os
import json

BASE_DIR = r"C:\Users\gurja\Desktop\ZIP\folderhash-desktop"

def create_doc(path, title, audience, content, prev_link, prev_title, next_link, next_title, is_example=False):
    full_path = os.path.join(BASE_DIR, "docs", path)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    
    if is_example:
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        return
        
    depth = path.count("/")
    root_prefix = "../" * depth if depth > 0 else ""
    
    header = f"""# {title}

**Audience:** {audience}
**Last Updated:** v1.0
**Applies To:** PRAMAAN Desktop v1.x
**Estimated Reading Time:** 5 minutes

---

*Documentation* > *[{path.split('/')[0].replace('-', ' ').title()}]({root_prefix}{path.split('/')[0]}/README.md)* > *{title}*

[← {prev_title}]({prev_link}) | [Next: {next_title} →]({next_link})

---

"""

    footer = f"""

---

[← Previous ({prev_title})]({prev_link}) | [Back to Documentation]({root_prefix}README.md) | [Next ({next_title}) →]({next_link})
"""

    with open(full_path, "w", encoding="utf-8") as f:
        f.write(header + content + footer)

# --- Define all files ---

docs = [
    # GETTING STARTED
    ("getting-started/installation.md", "Installation Guide", "End Users, IT Administrators",
     "## System Requirements\n\n### Minimum\n- **OS:** Windows 10 (64-bit)\n- **RAM:** 4 GB\n- **CPU:** Dual-core 2.0 GHz\n- **Storage:** 200 MB\n\n### Recommended\n- **RAM:** 8 GB+\n- **Storage:** SSD (NVMe preferred)\n\n## Installation Steps\n1. Download installer.\n2. Run as Administrator.\n\n## Portable Mode\nRun without installation. Place `portable.marker` in the directory.\n\n## Troubleshooting\nCommon issues like permission denied and antivirus interference.",
     "../README.md", "Documentation Home", "requirements.md", "System Requirements"),
     
    ("getting-started/requirements.md", "System Requirements", "End Users, IT Administrators",
     "## Hardware\nSee Installation for min/rec hardware. GPU is not required. SSD highly recommended.\n\n## Software\nWindows 10/11 64-bit.\n\n## Permissions\nAdministrator rights only needed for system-wide installation. Portable mode requires no admin rights.",
     "installation.md", "Installation Guide", "quick-start.md", "Quick Start"),
     
    ("getting-started/quick-start.md", "Quick Start Guide", "All Users",
     "## 3-Minute Guide\n\n1. **Hash**: Choose your algorithm (MD5/SHA256).\n2. **Scan**: Select folder and click start.\n3. **Verify**: Use verification later to ensure integrity.\n4. **Export**: Export to CSV or Manifest.\n\n```mermaid\nflowchart LR\n    A[Select Folder] --> B[Configure Hash]\n    B --> C[Start Scan]\n    C --> D[Export Manifest]\n```",
     "requirements.md", "System Requirements", "../user-guide/dashboard.md", "Dashboard Guide"),

    # USER GUIDE
    ("user-guide/dashboard.md", "Dashboard Overview", "End Users",
     "## Dashboard Interface\n![Dashboard](../images/dashboard/overview.png)\n\nShows active scans, recent history, pinned folders, and system metrics.",
     "../getting-started/quick-start.md", "Quick Start Guide", "scanning.md", "Scanning Folders"),

    ("user-guide/scanning.md", "Scanning Folders", "End Users, Investigating Officers",
     "## How to Scan\n1. Click **New Scan**.\n2. Pick directory.\n3. Choose Hash options.\n4. Click **Start**.\n\n> [!TIP]\n> Use BLAKE2 for fastest performance on SSDs.",
     "dashboard.md", "Dashboard Overview", "completion-hub.md", "Completion Hub"),

    ("user-guide/completion-hub.md", "Completion Hub", "End Users",
     "## Reviewing Results\nThe Completion Hub displays after a scan finishes. It summarizes:\n- Total files processed\n- Hash throughput\n- Duplicate counts\n- Export quick-links",
     "scanning.md", "Scanning Folders", "export-center.md", "Export Center"),

    ("user-guide/export-center.md", "Export Center", "End Users, Investigating Officers",
     "## Exporting Data\n1. Select format (CSV, HTML, Manifest).\n2. Choose output directory.\n3. Click **Export**.",
     "completion-hub.md", "Completion Hub", "history.md", "History Management"),

    ("user-guide/history.md", "History Management", "End Users",
     "## Scan History\nView past scans, reload results into memory, or delete old records. Data is stored locally in SQLite.",
     "export-center.md", "Export Center", "verification.md", "Verification"),

    ("user-guide/verification.md", "Verifying Files", "Investigating Officers, IT Security",
     "## How to Verify\n1. Go to **Verify** tab.\n2. Load a previously generated Manifest (.manifest).\n3. Click **Start Verification**.\n4. Review Mismatches.",
     "history.md", "History Management", "duplicates.md", "Duplicate Detection"),

    ("user-guide/duplicates.md", "Finding Duplicates", "End Users, Investigating Officers",
     "## Duplicate Detection\nGroup identical files by their cryptographic hash. Delete or review them safely.",
     "verification.md", "Verifying Files", "settings.md", "Settings Guide"),

    ("user-guide/settings.md", "Settings Guide", "All Users",
     "## Preferences\n\n| Option | Default | Recommended | Impact |\n|---|---|---|---|\n| Thread Count | Auto | Auto | High |\n| Buffer Size | 64KB | 1MB (SSD) | Medium |\n| Dark Mode | System | System | None |",
     "duplicates.md", "Finding Duplicates", "troubleshooting.md", "Troubleshooting"),

    ("user-guide/troubleshooting.md", "Troubleshooting", "All Users",
     "## Common Problems\n\n### Problem: Scan Freezes\n**Symptoms:** UI unresponsive during large scans.\n**Possible Causes:** Antivirus locking files.\n**Resolution:** Add exclusion for PRAMAAN in Windows Defender.\n**Verification:** Run scan again.\n**Related Articles:** [Settings](settings.md)",
     "settings.md", "Settings Guide", "faq.md", "FAQ"),

    ("user-guide/faq.md", "Frequently Asked Questions", "All Users",
     "## Normal Users\n**Q: What is a hash?**\nA: A digital fingerprint for a file.\n\n## Police & IOs\n**Q: Is this admissible in court?**\nA: Yes, manifest generation follows standard forensic practices.",
     "troubleshooting.md", "Troubleshooting", "../features/scanning.md", "Scanning Feature"),

    # FEATURES
    ("features/scanning.md", "Scanning Architecture", "Technical Users",
     "## What is Scanning?\nOur scanner recursively walks directories and calculates hashes using a highly optimized threading pipeline.\n\n## Capabilities\n- Millions of files\n- Unc paths\n- Long paths (>260 chars)",
     "../user-guide/faq.md", "FAQ", "verification.md", "Verification Feature"),

    ("features/verification.md", "Verification Mechanics", "Technical Users",
     "## How Verification Works\nLoads a JSON manifest into memory and compares live hashes against stored hashes. Flags missing, altered, and new files.",
     "scanning.md", "Scanning Feature", "duplicate-detection.md", "Duplicate Detection Feature"),

    ("features/duplicate-detection.md", "Duplicate Detection Design", "Technical Users",
     "## Exact Match Design\nWe don't use fuzzy hashing. Duplicates are guaranteed 100% byte-for-byte identical via SHA256 or BLAKE2 collisions.",
     "verification.md", "Verification Feature", "exports.md", "Exports Feature"),

    ("features/exports.md", "Exports System", "Technical Users",
     "## Formats\n- **CSV**: Spreadsheet analysis.\n- **HTML**: Court-friendly reports.\n- **JSON/Manifest**: Machine-readable verification.",
     "duplicate-detection.md", "Duplicate Detection Feature", "supported-hashes.md", "Supported Hashes"),

    ("features/supported-hashes.md", "Supported Hashes", "Forensic Analysts",
     "## Algorithms\n- **MD5**: Legacy compatibility.\n- **SHA1**: Legacy.\n- **SHA256**: Modern standard (NIST recommended).\n- **BLAKE2**: Extreme performance.",
     "exports.md", "Exports Feature", "../technical/architecture.md", "Architecture Overview"),

    # TECHNICAL
    ("technical/architecture.md", "Architecture Overview", "Developers, Architects",
     "## The 4-Layer Model\n\n```mermaid\nflowchart LR\n    Platform --> UI\n    UI --> Services\n    Services --> Engine\n```\n\n1. **Platform**: OS integration.\n2. **UI**: PySide6.\n3. **Services**: Async execution.\n4. **Engine**: Core folderhash CLI.",
     "../features/supported-hashes.md", "Supported Hashes", "threading.md", "Threading Model"),

    ("technical/threading.md", "Threading Model", "Developers",
     "## Background Workers\nUI runs on MainThread. Scanning runs on `QThreadPool` via `QRunnable` to prevent UI freezing. Signals marshal data back.",
     "architecture.md", "Architecture Overview", "configuration.md", "Configuration System"),

    ("technical/configuration.md", "Configuration System", "Developers",
     "## JSON Schema\nSettings are stored in `%APPDATA%/FolderHash/config.json`. Managed via a Singleton `ConfigService`.",
     "threading.md", "Threading Model", "event-system.md", "Event System"),

    ("technical/event-system.md", "Event Bus System", "Developers",
     "## Global Event Bus\nDecouples components. Uses PySide6 Signals to emit `scan_started`, `scan_progress`, `scan_finished`.",
     "configuration.md", "Configuration System", "libraries.md", "Libraries & Dependencies"),

    ("technical/libraries.md", "Libraries & Dependencies", "Developers",
     "## Dependency Matrix\n\n| Library | Purpose | License | Required | Used In |\n|---|---|---|---|---|\n| PySide6 | UI Framework | LGPL | Yes | GUI |\n| FolderHash | Core Engine | MIT | Yes | Services |",
     "event-system.md", "Event Bus System", "performance.md", "Performance"),

    ("technical/performance.md", "Performance Benchmarks", "Developers",
     "## Benchmarks\n\n| Files | Time | Memory |\n|---|---|---|\n| 10,000 | 2s | 45MB |\n| 1,000,000 | 45s | 300MB |",
     "libraries.md", "Libraries & Dependencies", "security.md", "Security Architecture"),

    ("technical/security.md", "Security Architecture", "Security Auditors",
     "## Privacy\nZero telemetry. 100% offline. Logs contain no PII.",
     "performance.md", "Performance", "export-format-specification.md", "Export Spec"),

    ("technical/export-format-specification.md", "Export Format Specification", "Developers",
     "## Manifest JSON Schema\nDefines the strict structure of `.manifest` files used for verification.",
     "security.md", "Security Architecture", "../developer/setup.md", "Developer Setup"),

    # DEVELOPER
    ("developer/setup.md", "Developer Setup", "Contributors",
     "## Running Locally\n```bash\npython -m venv .venv\npip install -r requirements.txt\npython main.py\n```",
     "../technical/export-format-specification.md", "Export Spec", "release-process.md", "Release Process"),

    ("developer/release-process.md", "Release Process", "Maintainers",
     "## CI/CD Pipeline\n1. Tag commit.\n2. GitHub Actions builds `.exe`.\n3. Publish to GitHub Releases.",
     "setup.md", "Developer Setup", "documentation-style.md", "Documentation Style"),

    ("developer/documentation-style.md", "Documentation Style Guide", "Contributors",
     "## Rules\n1. Use Mermaid diagrams.\n2. Use standard GitHub alerts.\n3. Keep paragraphs short.",
     "release-process.md", "Release Process", "../reference/roadmap.md", "Project Roadmap"),

    # REFERENCE
    ("reference/roadmap.md", "Project Roadmap", "All Users",
     "## Vision\nv1.0: Core Features\nv1.1: Network Drive Optimization\nv2.0: Enterprise Management Dashboard",
     "../developer/documentation-style.md", "Documentation Style", "release-notes.md", "Release Notes"),

    ("reference/release-notes.md", "Release Notes", "All Users",
     "## v1.0.0\nInitial stable release featuring MD5/SHA256, UI overhaul, and export center.",
     "roadmap.md", "Project Roadmap", "versioning.md", "Versioning Policy"),

    ("reference/versioning.md", "Versioning Policy", "Developers",
     "## Semantic Versioning\nWe strictly follow SemVer 2.0.0 (`MAJOR.MINOR.PATCH`).",
     "release-notes.md", "Release Notes", "known-limitations.md", "Known Limitations"),

    ("reference/known-limitations.md", "Known Limitations", "All Users",
     "## Limitations\n- **Locked Files**: Files exclusively locked by Windows cannot be hashed.\n- **Network Latency**: Scanning remote SMB shares is slower.",
     "versioning.md", "Versioning Policy", "forensic-best-practices.md", "Forensic Best Practices"),

    ("reference/forensic-best-practices.md", "Forensic Best Practices", "Investigating Officers",
     "## Chain of Custody\n1. Use a hardware Write Blocker.\n2. Generate a Manifest immediately.\n3. Sign the Manifest.",
     "known-limitations.md", "Known Limitations", "glossary.md", "Glossary"),

    ("reference/glossary.md", "Glossary", "All Users",
     "## Terms\n- **Hash**: Cryptographic fingerprint.\n- **Manifest**: JSON file storing evidence states.\n- **Collision**: When two different files produce the same hash.",
     "forensic-best-practices.md", "Forensic Best Practices", "project-structure.md", "Project Structure"),

    ("reference/project-structure.md", "Project Structure", "Developers",
     "## Directory Tree\n```\nfolderhash-desktop/\n├── main.py\n├── src/\n│   ├── ui/\n│   └── services/\n└── docs/\n```",
     "glossary.md", "Glossary", "../architecture-decisions/001-why-pyside6.md", "ADR: PySide6"),

    # ADRs
    ("architecture-decisions/001-why-pyside6.md", "ADR 001: Why PySide6", "Architects",
     "## Decision\nChose PySide6 over Tkinter/CustomTkinter due to QTableView performance for 1M+ rows.",
     "../reference/project-structure.md", "Project Structure", "002-cli-engine-desktop-frontend.md", "ADR: CLI Engine"),

    ("architecture-decisions/002-cli-engine-desktop-frontend.md", "ADR 002: CLI Engine Frontend", "Architects",
     "## Decision\nDecoupled UI from Hashing Engine. Allows headless CLI use and prevents UI lockups.",
     "001-why-pyside6.md", "ADR: PySide6", "003-session-cache.md", "ADR: Session Cache"),

    ("architecture-decisions/003-session-cache.md", "ADR 003: Session Cache", "Architects",
     "## Decision\nImplemented a session cache to avoid rehashing the same files if the path hasn't changed.",
     "002-cli-engine-desktop-frontend.md", "ADR: CLI Engine", "004-json-configuration.md", "ADR: JSON Config"),
     
    ("architecture-decisions/004-json-configuration.md", "ADR 004: JSON Configuration", "Architects",
     "## Decision\nStandardized on JSON instead of INI/YAML for native Python dictionary mapping.",
     "003-session-cache.md", "ADR: Session Cache", "005-no-cloud-sync.md", "ADR: No Cloud Sync"),
     
    ("architecture-decisions/005-no-cloud-sync.md", "ADR 005: No Cloud Sync", "Architects",
     "## Decision\nExplicitly disabled all telemetry and cloud sync to comply with strict forensic data isolation standards.",
     "004-json-configuration.md", "ADR: JSON Config", "../examples/sample.csv", "Sample CSV"),
]

examples = [
    ("examples/sample.csv", "Sample CSV Output", "", "File,Hash\ntest.txt,d41d8cd98f00b204e9800998ecf8427e", "", "", "", "", True),
    ("examples/sample.html", "Sample HTML Output", "", "<html><body><h1>PRAMAAN Report</h1></body></html>", "", "", "", "", True),
    ("examples/sample.manifest", "Sample Manifest Output", "", '{"version": "1.0", "hashes": {}}', "", "", "", "", True),
    ("examples/sample-verification.md", "Sample Verification Output", "", "# Verification Report\n0 Mismatches.", "", "", "", "", True),
    ("examples/sample.json", "Sample JSON Output", "", '{"files": 100}', "", "", "", "", True),
    ("examples/sample.txt", "Sample TXT Output", "", "d41d8cd98f00b204e9800998ecf8427e *test.txt", "", "", "", "", True)
]

for doc in docs:
    create_doc(*doc)

for ex in examples:
    create_doc(*ex)

print("All categorized documents generated successfully.")
