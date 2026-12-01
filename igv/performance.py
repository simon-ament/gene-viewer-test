import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from benchmark import run_benchmark


# if not annotation_sorted.exists():
#     # npx @jbrowse/cli sort-gff <gff> | bgzip > <sorted.gff.gz>
#     with annotation_sorted.open("wb") as out:
#         sort = subprocess.Popen(["npx", "@jbrowse/cli", "sort-gff", str(annotation_gff)], stdout=subprocess.PIPE)
#         bgzip = subprocess.Popen(["bgzip"], stdin=sort.stdout, stdout=out)
#         sort.stdout.close()
#         bgzip_rc, sort_rc = bgzip.wait(), sort.wait()
#         if sort_rc or bgzip_rc:
#             raise subprocess.CalledProcessError(sort_rc or bgzip_rc, "sort-gff | bgzip")
#     subprocess.run(["tabix", str(annotation_sorted)], check=True)

# if not Path(f"{assembly_file}.fai").exists() and shutil.which("samtools"):
#     # failures are tolerated, add-assembly can index the fasta itself
#     subprocess.run(["samtools", "faidx", str(assembly_file)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)