import pathlib

# Facade cleanup
facade_path = pathlib.Path('app/services/export/facade.py')
facade_text = facade_path.read_text(encoding='utf-8')
facade_text = facade_text.replace('import threading\n', '')
facade_text = facade_text.replace('from typing import Callable\n', '')
facade_path.write_text(facade_text, encoding='utf-8')

# Docx Renderer cleanup
docx_path = pathlib.Path('app/services/export/renderers/docx_renderer.py')
docx_text = docx_path.read_text(encoding='utf-8')
docx_text = docx_text.replace('            from docx.oxml.ns import qn, nsmap\n', '            from docx.oxml.ns import qn\n')
docx_text = docx_text.replace('            from docx.shared import Emu\n', '')
docx_path.write_text(docx_text, encoding='utf-8')

# Theme cleanup
theme_path = pathlib.Path('app/services/export/theme.py')
theme_text = theme_path.read_text(encoding='utf-8')
theme_text = theme_text.replace(
'''GOVERNMENT_THEME = Theme(
    primary=Color(33, 33, 33),          # Material Grey 900
    secondary=Color(66, 66, 66),        # Material Grey 800
    text_primary=Color(0, 0, 0),        # Pure Black
    text_muted=Color(97, 97, 97),       # Material Grey 700
    surface=Color(245, 245, 245),       # Material Grey 100
    background=Color(255, 255, 255),    # Pure White
    error=Color(183, 28, 28)            # Material Red 900
)
''', '')
theme_path.write_text(theme_text, encoding='utf-8')

# Docs update
doc_path = pathlib.Path('docs/PROJECT_ARCHITECTURE.md')
doc_text = doc_path.read_text(encoding='utf-8')
doc_text = doc_text.replace('- `ExportService`: Background thread orchestrator for generating PDF, DOCX, CSV, JSON, HTML, and TXT evidence reports.',
                            '- `V2 ExportEngine`: Core orchestration pipeline for generating PDF, DOCX, CSV, JSON, HTML, and TXT evidence reports.')
doc_path.write_text(doc_text, encoding='utf-8')
