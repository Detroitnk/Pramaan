import os, re
BASE_DIR = r"C:\Users\gurja\Desktop\ZIP\folderhash-desktop"
removed = ["docs/user-guide.md", "docs/architecture.md", "docs/build-instructions.md", "docs/faq.md", "docs/installation-guide.md", "docs/developer-setup.md", "docs/keyboard-shortcuts.md", "docs/known-issues.md", "docs/release-notes.md", "docs/RELEASE_PROCESS.md", "docs/ROADMAP.md"]
removed_basenames = [os.path.basename(p) for p in removed]

broken_links = []
docx_pdf_issues = []
version_issues = []

def check_file(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()
    rel = os.path.relpath(path, BASE_DIR)
    
    # Check broken links
    for r in removed_basenames:
        if r in content and "Documentation_Audit_Report" not in rel and "walkthrough" not in rel and "Final_QA_Report" not in rel and "task.md" not in rel and "implementation_plan" not in rel and "scaffold_" not in rel and ".py" not in rel and "PROJECT_SPECIFICATION" not in rel:
            # Simple check if it is part of a markdown link
            if f"({r})" in content or f"({r}#" in content or f"/{r}" in content or f" {r} " in content:
                broken_links.append(f"{rel} references deleted file {r}")

    # Check DOCX/PDF claims
    if ("DOCX" in content.upper() or "PDF" in content.upper()) and "export" in rel.lower():
        if "Repository evidence indicates support may exist" not in content and "inferred" not in content.lower():
            docx_pdf_issues.append(f"{rel} claims DOCX/PDF without pending maintainer confirmation.")
            
    if ("DOCX" in content.upper() or "PDF" in content.upper()) and "PROJECT_SPECIFICATION.md" in rel:
        if "Repository evidence indicates support may exist" not in content and "inferred" not in content.lower():
            docx_pdf_issues.append(f"{rel} claims DOCX/PDF without pending maintainer confirmation.")

    # Check historical files for 1.10.0
    if "release\\" in rel.lower() or "changelog" in rel.lower():
        if "1.10.0" in content:
            version_issues.append(f"{rel} contains 1.10.0 which might overwrite history.")

for root, dirs, files in os.walk(BASE_DIR):
    if ".git" in root or ".venv" in root or ".ai-docs" in root or "app" in root or "tests" in root:
        continue
    for file in files:
        if file.endswith(".md"):
            check_file(os.path.join(root, file))

print("Broken Links:", broken_links)
print("DOCX/PDF Issues:", docx_pdf_issues)
print("Version Issues:", version_issues)
