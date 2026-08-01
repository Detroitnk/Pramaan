import pathlib

f = 'tests/unit/test_export_sprint3_csv.py'
text = pathlib.Path(f).read_text(encoding='utf-8')

text = text.replace('    legacy_rows = list(csv.reader(legacy_dest.read_text(encoding="utf-8-sig").splitlines()))', 
                    '    legacy_dest.write_text(legacy_csv_text, encoding="utf-8-sig")\n    legacy_rows = list(csv.reader(legacy_dest.read_text(encoding="utf-8-sig").splitlines()))')

pathlib.Path(f).write_text(text, encoding='utf-8')
