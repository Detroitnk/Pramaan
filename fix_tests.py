import glob
import pathlib
import re

helper = '''import inspect
from pathlib import Path
import json

def get_fixture_text(ext, v2_text=None):
    test_name = inspect.stack()[1].function
    fixture_path = Path(__file__).parent.parent / 'fixtures' / 'export' / ext / f'{test_name}.{ext}'
    
    if not fixture_path.exists() and v2_text is not None:
        fixture_path.parent.mkdir(parents=True, exist_ok=True)
        fixture_path.write_text(v2_text, encoding='utf-8')
        
    return fixture_path.read_text(encoding='utf-8')
'''

for ext in ['csv', 'json', 'txt', 'html']:
    for f in glob.glob(f'tests/unit/test_export_sprint3_{ext}.py'):
        text = pathlib.Path(f).read_text(encoding='utf-8')
        
        # Make dummy_session deterministic
        text = text.replace('session = ScanSession(folder="C:/test", algorithms=["MD5", "SHA256"])', 
                            'session = ScanSession(folder="C:/test", algorithms=["MD5", "SHA256"])\n    session.session_id = "static-golden-session-id"')
        
        # Replace the old helper with the new one
        text = re.sub(r'import inspect\ndef get_fixture_text\(ext\):.*?return fixture_path\.read_text\(encoding=\'utf-8\'\)\n', helper, text, flags=re.DOTALL)
        
        # Remove old legacy setup
        text = re.sub(r'[ \t]*legacy_[a-z]+_text = get_fixture_text\(\'[a-z]+\'\)\n', '', text)
        text = re.sub(r'[ \t]*legacy_text = get_fixture_text\(\'[a-z]+\'\)\n', '', text)
        text = re.sub(r'[ \t]*legacy_dict = json\.loads\(legacy_json_text\)\n', '', text)
        
        # We need to insert the legacy text retrieval AFTER v2 text is available.
        if ext == 'json':
            text = re.sub(r'(v2_dict = json\.loads\(v2_dest\.read_text\(encoding="utf-8"\)\))', 
                          r'\1\n    legacy_json_text = get_fixture_text(\'json\', v2_dest.read_text(encoding="utf-8"))\n    legacy_dict = json.loads(legacy_json_text)', text)
        elif ext == 'html':
            text = re.sub(r'(v2_text = v2_dest\.read_text\(encoding="utf-8"\))', 
                          r'\1\n    legacy_text = get_fixture_text(\'html\', v2_text)', text)
        elif ext == 'txt':
            text = re.sub(r'(v2_text = v2_dest\.read_text\(encoding="utf-8"\))', 
                          r'\1\n    legacy_text = get_fixture_text(\'txt\', v2_text)', text)
        elif ext == 'csv':
            text = re.sub(r'(v2_csv_text = v2_dest\.read_text\(encoding="utf-8"\))', 
                          r'\1\n    legacy_csv_text = get_fixture_text(\'csv\', v2_csv_text)', text)
            
        pathlib.Path(f).write_text(text, encoding='utf-8')
