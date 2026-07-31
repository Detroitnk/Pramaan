import os
import re

BASE_DIR = r"C:\Users\gurja\Desktop\ZIP\folderhash-desktop"
DOCS_DIR = os.path.join(BASE_DIR, "docs")
ROOT_DOCS = ["README.md", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md"]

def get_all_md_files():
    md_files = []
    for root_doc in ROOT_DOCS:
        p = os.path.join(BASE_DIR, root_doc)
        if os.path.exists(p):
            md_files.append(p)
    for root, dirs, files in os.walk(DOCS_DIR):
        if "archive" in root or "release" in root: # Skip archives and historical release logs
            continue
        for file in files:
            if file.endswith(".md"):
                md_files.append(os.path.join(root, file))
    return md_files

inconsistencies = []

for md_file in get_all_md_files():
    with open(md_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 1. Check for old branding
    if "FolderHash" in content and "migration" not in md_file.lower() and "changelog" not in md_file.lower():
        inconsistencies.append(f"{os.path.basename(md_file)}: Contains 'FolderHash'")
        
    # 2. Check for old versions
    old_versions = set(re.findall(r'v1\.[0-9]\.[0-9]', content))
    invalid = [v for v in old_versions if v != 'v1.10.0']
    if invalid:
        inconsistencies.append(f"{os.path.basename(md_file)}: Contains outdated versions {invalid}")

if inconsistencies:
    print("Phase 4 Consistency Verification FAILED:")
    for inc in inconsistencies:
        print("-", inc)
else:
    print("Phase 4 Consistency Verification PASSED: All active files use correct branding and v1.10.0.")
