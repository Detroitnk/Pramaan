import glob
import pathlib

for ext in ['csv', 'json', 'txt', 'html']:
    for f in glob.glob(f'tests/unit/test_export_sprint3_{ext}.py'):
        path = pathlib.Path(f)
        text = path.read_text(encoding='utf-8')
        
        # Text fixture helper
        old_text_gen = '''    if not fixture_path.exists() and v2_text is not None:
        fixture_path.parent.mkdir(parents=True, exist_ok=True)
        fixture_path.write_text(v2_text, encoding='utf-8')'''
        
        new_text_gen = '''    assert fixture_path.exists(), f"Missing golden fixture: {fixture_path}"'''
        
        text = text.replace(old_text_gen, new_text_gen)
        
        # Bytes fixture helper (only in CSV right now, but good to be safe)
        old_bytes_gen = '''    if not fixture_path.exists():
        fixture_path.parent.mkdir(parents=True, exist_ok=True)
        fixture_path.write_bytes(v2_bytes)'''
        
        new_bytes_gen = '''    assert fixture_path.exists(), f"Missing golden fixture: {fixture_path}"'''
        
        text = text.replace(old_bytes_gen, new_bytes_gen)
        
        path.write_text(text, encoding='utf-8')
