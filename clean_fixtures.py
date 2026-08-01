import pathlib
import shutil

# Delete fixtures
fixtures_dir = pathlib.Path('tests/fixtures/export')
if fixtures_dir.exists():
    shutil.rmtree(fixtures_dir)
    print("Deleted fixtures")

# Fix CSV tests
f = pathlib.Path('tests/unit/test_export_sprint3_csv.py')
text = f.read_text(encoding='utf-8')
text = text.replace('    legacy_dest = tmp_path / "legacy.csv"\n    legacy_dest.write_text(legacy_csv_text, encoding="utf-8-sig")\n', '    legacy_dest = tmp_path / "legacy.csv"\n')
text = text.replace('    legacy_csv_text = legacy_dest.read_text(encoding="utf-8-sig")\n', '')
f.write_text(text, encoding='utf-8')
print("Fixed CSV tests")
