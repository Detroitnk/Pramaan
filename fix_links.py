import os, re

BASE_DIR = r"C:\Users\gurja\Desktop\ZIP\folderhash-desktop"

LINK_MAPPINGS = {
    "user-guide.md": "user-guide/README.md",
    "architecture.md": "technical/architecture.md",
    "build-instructions.md": "developer/setup.md",
    "faq.md": "user-guide/faq.md",
    "installation-guide.md": "getting-started/installation.md",
    "developer-setup.md": "developer/setup.md",
    "keyboard-shortcuts.md": "user-guide/README.md",
    "known-issues.md": "reference/known-limitations.md",
    "release-notes.md": "reference/release-notes.md",
    "RELEASE_PROCESS.md": "developer/release-process.md",
    "ROADMAP.md": "reference/roadmap.md"
}

modified_files = 0

for root, dirs, files in os.walk(BASE_DIR):
    if ".git" in root or ".venv" in root or ".ai-docs" in root or "app" in root or "tests" in root:
        continue
        
    for file in files:
        if file.endswith(".md"):
            filepath = os.path.join(root, file)
            
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
            new_content = content
            changed = False
            
            for old, new in LINK_MAPPINGS.items():
                if f"({old})" in new_content:
                    new_content = new_content.replace(f"({old})", f"({new})")
                    changed = True
                if f"(docs/{old})" in new_content:
                    new_content = new_content.replace(f"(docs/{old})", f"(docs/{new})")
                    changed = True
                if f"({old}#" in new_content:
                    new_content = re.sub(r'\(' + re.escape(old) + r'#.*?\)', f"({new})", new_content)
                    changed = True
                if f"(docs/{old}#" in new_content:
                    new_content = re.sub(r'\(docs/' + re.escape(old) + r'#.*?\)', f"(docs/{new})", new_content)
                    changed = True
                    
            if changed:
                with open(filepath, "w", encoding="utf-8") as f:
                    f.write(new_content)
                print(f"Fixed links in: {os.path.relpath(filepath, BASE_DIR)}")
                modified_files += 1

print(f"Total files updated with fixed links: {modified_files}")
