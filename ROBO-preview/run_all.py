"""Run the isolated ROBO checks and preserve process output for review."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
dependencies = ROOT / ".robo-preview-deps"
environment = dict(os.environ, PYTHONPATH=os.pathsep.join([
    str(dependencies), str(ROOT / "ROBO_reference_2026-11-10/src"), str(HERE)]),
    PYTHONIOENCODING="utf-8")
commands = [
    ["-m","pytest","-q","-p","no:cacheprovider","ROBO_reference_2026-11-10/tests","--tb=line"],
    ["ROBO-preview/smoke.py"],
    ["ROBO-preview/verify_study.py"],
    ["ROBO-preview/molecular_ml.py"],
    ["ROBO-preview/predict_molecule.py","CCO"],
    ["ROBO-preview/virtual_profiles.py"],
    ["ROBO-preview/design_analysis.py"],
    ["ROBO-preview/catalog_migration.py"],
    ["ROBO-preview/algebra_checks.py"],
    ["ROBO-preview/data-audit/build.py"],
]
results = []
for arguments in commands:
    completed = subprocess.run([sys.executable,"-B",*arguments], cwd=ROOT, env=environment,
                               capture_output=True, text=True, encoding="utf-8", timeout=240)
    result = {"command":arguments,"exit_code":completed.returncode,
              "stdout":completed.stdout,"stderr":completed.stderr}
    results.append(result)
    print(arguments[0], "PASS" if not completed.returncode else "FAIL", flush=True)
manifest = {"checks":results, "website_data_sha256":{
    str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()
    for path in (ROOT/"src/js/data").glob("*") if path.is_file()}}
(HERE/"execution-results.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
if any(result["exit_code"] for result in results):
    raise SystemExit(1)
