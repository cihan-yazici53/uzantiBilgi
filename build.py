from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
import ast
import shutil
import tests
root=Path('addon')
target=Path('uzantiBilgi-0.4.1.nvda-addon')
with ZipFile(target,'w',ZIP_DEFLATED) as z:
    for file in sorted(root.rglob('*')):
        if file.is_file() and file.suffix in {'.ini','.py','.html','.json','.txt'}:
            if file.suffix=='.py':
                ast.parse(file.read_text('utf8'))
            z.write(file,file.relative_to(root).as_posix())
with ZipFile(target) as z:
    assert z.testzip() is None and 'manifest.ini' in z.namelist()
    print(len(z.namelist()),"files")
print(target.stat().st_size,sha256(target.read_bytes()).hexdigest())
