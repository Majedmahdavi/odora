"""Generate and verify a local CQL migration from reference catalog IDs."""

import csv
from pathlib import Path
import re
import subprocess
import shutil


here = Path(__file__).resolve().parent
reference = here.parent / "ROBO_reference_2026-11-10"
with (reference / "data/ds_a1_catalog.csv").open(encoding="utf-8-sig", newline="") as source:
    reader = csv.DictReader(source)
    ids = [str(int(next(reader)["perfume_id"])) for _ in range(5)]
symbols = " ".join("p" + number for number in ids)
program = f"""
typeside Labels = literal {{
    types Key
    constants {symbols} : Key
}}
schema Raw = literal : Labels {{
    entities SourcePerfume
    attributes sourceKey : SourcePerfume -> Key
}}
schema Catalog = literal : Labels {{
    entities Fragrance
    attributes catalogKey : Fragrance -> Key
}}
mapping ImportCatalog = literal : Raw -> Catalog {{
    entity SourcePerfume -> Fragrance
    attributes sourceKey -> catalogKey
}}
instance Snapshot = literal : Raw {{
    generators {' '.join('r' + i for i in ids)} : SourcePerfume
    equations {' '.join('sourceKey(r' + i + ') = p' + i for i in ids)}
}}
instance Migrated = sigma ImportCatalog Snapshot
command WriteResult = export_csv_instance Migrated "migration-output"
"""
path = here / "catalog_migration.cql"
path.write_text(program, encoding="utf-8")
java = here.parent / ".robo-preview-deps/jdk4py/java-runtime/bin/java.exe"
command = [str(java) if java.exists() else shutil.which("java"), "-Djava.awt.headless=true",
           "-cp", str(reference / "tools/cql.jar"), "catdata.cql.AqlCmdLine", str(path)]
from tempfile import TemporaryDirectory
with TemporaryDirectory() as sandbox:
    output = subprocess.run(command, cwd=sandbox, capture_output=True, text=True, timeout=90)
    result_file = Path(sandbox) / "migration-output/Fragrance.csv"
    rows = list(csv.DictReader(result_file.read_text().splitlines())) if result_file.exists() else []
report = output.stdout + output.stderr
if output.returncode or re.search(r"ERROR|Exception|Error:", report) or {r["catalogKey"] for r in rows} != {"p"+i for i in ids}:
    raise RuntimeError(report[:4000])
print(f"PASS: CQL sigma migration preserved {len(rows)} real catalog keys: {ids}")
