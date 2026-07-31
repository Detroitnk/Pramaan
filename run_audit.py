import os
import re
import json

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
        if "archive" in root: # Skip archives
            continue
        for file in files:
            if file.endswith(".md"):
                md_files.append(os.path.join(root, file))
    return md_files

def audit_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    issues = []
    
    # Check for old branding
    if "FolderHash" in content:
        # Ignore known historical references like in migration or changelogs
        if "CHANGELOG" not in filepath and "migration" not in filepath.lower():
            count = content.count("FolderHash")
            issues.append(f"Found {count} instances of legacy 'FolderHash' branding.")
            
    # Check for wrong versions
    old_versions = re.findall(r'v1\.[0-9]\.[0-9]|1\.[0-9]\.[0-9]', content)
    invalid_versions = [v for v in old_versions if v != "v1.10.0" and v != "1.10.0"]
    if invalid_versions:
        if "changelog" not in filepath.lower() and "release-notes" not in filepath.lower() and "versioning" not in filepath.lower():
            issues.append(f"Found outdated version references: {set(invalid_versions)}")
            
    # Check for empty screenshots
    if "![" in content and "()" in content:
        issues.append("Found empty image placeholders.")
        
    return issues

results = {}
for md_file in get_all_md_files():
    rel_path = os.path.relpath(md_file, BASE_DIR)
    issues = audit_file(md_file)
    if issues:
        results[rel_path] = issues

with open(os.path.join(BASE_DIR, "audit_results.json"), "w") as f:
    json.dump(results, f, indent=4)

print(f"Audited {len(get_all_md_files())} files. Issues found in {len(results)} files.")
