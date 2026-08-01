import pathlib

f = pathlib.Path('tests/unit/test_export_sprint3_csv.py')
text = f.read_text(encoding='utf-8')

# Ensure we aren't duplicating get_fixture_text calls
text = text.replace('    legacy_csv_text = get_fixture_text(\'csv\', v2_csv_text)\n    legacy_dest.write_text(legacy_csv_text, encoding="utf-8-sig")\n', '')

# Replace the read_bytes call to first generate the text file
text = text.replace('    legacy_bytes = legacy_dest.read_bytes()', 
                    '    v2_csv_text = v2_dest.read_text(encoding="utf-8-sig")\n    legacy_csv_text = get_fixture_text(\'csv\', v2_csv_text)\n    legacy_dest.write_text(legacy_csv_text, encoding="utf-8-sig")\n    legacy_bytes = legacy_dest.read_bytes()')

f.write_text(text, encoding='utf-8')
