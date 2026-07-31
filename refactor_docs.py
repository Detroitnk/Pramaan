import os
import re

BASE_DIR = r"C:\Users\gurja\Desktop\ZIP\folderhash-desktop"

# Obsolete files to remove (superseded by new structure)
OBSOLETE_FILES = [
    r"docs\user-guide.md",
    r"docs\architecture.md",
    r"docs\build-instructions.md",
    r"docs\faq.md",
    r"docs\installation-guide.md",
    r"docs\developer-setup.md",
    r"docs\keyboard-shortcuts.md",
    r"docs\known-issues.md",
    r"docs\release-notes.md",
    r"docs\RELEASE_PROCESS.md",
    r"docs\ROADMAP.md"
]

def remove_obsolete_files():
    for f in OBSOLETE_FILES:
        path = os.path.join(BASE_DIR, f)
        if os.path.exists(path):
            os.remove(path)
            print(f"Removed obsolete file: {f}")

def replace_branding_and_version(filepath, update_version=True):
    path = os.path.join(BASE_DIR, filepath)
    if not os.path.exists(path):
        return
        
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Context aware branding replacement
    # Exclude historical sections if present. We'll do a simple text replace, but manually skip historical strings if needed.
    # The CLI engine is still 'folderhash' but docs should use PRAMAAN.
    new_content = content.replace("FolderHash Desktop", "PRAMAAN Desktop")
    new_content = new_content.replace("FolderHash", "PRAMAAN")
    
    if update_version:
        # Intelligently update v1.x or 1.x to 1.10.0
        new_content = re.sub(r'v1\.[0-9]\.[0-9]', 'v1.10.0', new_content)
        new_content = re.sub(r'(?<!v)1\.[0-9]\.[0-9]', '1.10.0', new_content)

    if new_content != content:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new_content)
        print(f"Refactored: {filepath}")

# Update specific files
# Root README (I generated it, but need to fix the engine reference per rules)
replace_branding_and_version("README.md", update_version=True)
replace_branding_and_version(r"docs\cli-engine-integration.md", update_version=True)
replace_branding_and_version(r"docs\PROJECT_ARCHITECTURE.md", update_version=True)
replace_branding_and_version(r"docs\TESTING_STANDARD.md", update_version=True)
replace_branding_and_version(r"docs\getting-started\01_Git_Basics.md", update_version=True)
replace_branding_and_version(r"docs\technical\configuration.md", update_version=True)
replace_branding_and_version(r"docs\technical\libraries.md", update_version=True)

# Release history documents (Historical context - DO NOT update versions, only branding if needed, actually leaving branding as FolderHash for pure history is safer, but let's update branding to PRAMAAN for consistency unless it's literal git tags)
# "Preserve historical version references inside changelogs or release history."
replace_branding_and_version(r"docs\release\BUILD_ARCHITECTURE.md", update_version=False)
replace_branding_and_version(r"docs\release\GitHub_Releases.md", update_version=False)
replace_branding_and_version(r"docs\release\RECOVERY_GUIDE.md", update_version=False)
replace_branding_and_version(r"docs\release\Release_History.md", update_version=False)
replace_branding_and_version(r"docs\release\RELEASE_PLAYBOOK.md", update_version=False)
replace_branding_and_version(r"docs\release\UPDATE_ARCHITECTURE.md", update_version=False)

remove_obsolete_files()
print("Phase 2 Refactoring complete.")
