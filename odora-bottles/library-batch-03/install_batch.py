from pathlib import Path
from shutil import copy2
from datetime import datetime
source=Path(__file__).resolve().parent
target=Path(r'C:\Users\PCMOD\Desktop\test fork\odora-bottles')
assert target.is_dir()
names=['catalog-data.js','bottle-model.js','bottle-model.css','library-model.js','library-model.css']
backup=source/'backups'/datetime.now().strftime('%Y%m%d-%H%M%S')
backup.mkdir(parents=True)
for name in names:
    assert (source/name).is_file()
    if (target/name).exists():copy2(target/name,backup/name)
for name in names:copy2(source/name,target/name)
copy2(source/'review.html',target/'library-review.html')
print('Installed 200 models into test fork; previous files backed up at '+str(backup))
