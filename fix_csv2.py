import pathlib

f = pathlib.Path('tests/unit/test_export_sprint3_csv.py')
text = f.read_text(encoding='utf-8')

helper = '''
def get_fixture_bytes(v2_bytes):
    import inspect
    test_name = inspect.stack()[1].function
    fixture_path = Path(__file__).parent.parent / 'fixtures' / 'export' / 'csv' / f'{test_name}.csv'
    if not fixture_path.exists():
        fixture_path.parent.mkdir(parents=True, exist_ok=True)
        fixture_path.write_bytes(v2_bytes)
    return fixture_path.read_bytes()
'''
if 'get_fixture_bytes' not in text:
    text = text.replace('import inspect\nfrom pathlib import Path\nimport json\n', 'import inspect\nfrom pathlib import Path\nimport json\n' + helper)

text = text.replace('    v2_csv_text = v2_dest.read_text(encoding="utf-8-sig")\n    legacy_csv_text = get_fixture_text(\'csv\', v2_csv_text)\n    legacy_dest.write_text(legacy_csv_text, encoding="utf-8-sig")\n    legacy_bytes = legacy_dest.read_bytes()', 
                    '    legacy_bytes = get_fixture_bytes(v2_bytes)\n    legacy_csv_text = legacy_bytes.decode("utf-8-sig")')

f.write_text(text, encoding='utf-8')
