import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from benchmark import run_benchmark

DATA_DIR = HERE.parent / "DATA"
OUTPUT_DIR = HERE / "output"
SHARED_DATA_DIR = OUTPUT_DIR / "data"
TEMPLATE_DIR = HERE / "template"

GENOMES = {
    "human": "GCF_000001405.39_GRCh38.p13_genomic",
    "mouse": "GCF_000001635.26_GRCm38.p6_genomic",
}


def jbrowse(*args: str, stdout=subprocess.DEVNULL) -> None:
    subprocess.run(["npx", "@jbrowse/cli", *args], check=True, stdout=stdout)


def prepare_request(request: str) -> None:
    """Unmeasured: start every request from a fresh copy of the JBrowse template."""
    project_dir = OUTPUT_DIR / request
    if project_dir.exists():
        shutil.rmtree(project_dir)
    shutil.copytree(TEMPLATE_DIR, project_dir)


def run_request(request: str) -> None:
    species = "human" if request.startswith("human") else "mouse"
    genome = GENOMES[species]
    config = str(OUTPUT_DIR / request / "config.json")
    assembly_file = SHARED_DATA_DIR / f"{genome}.fna"
    annotation_gff = SHARED_DATA_DIR / f"{genome}.gff"
    annotation_sorted = SHARED_DATA_DIR / f"{genome}.sorted.gff.gz"
    probe_file = DATA_DIR / "probes" / f"{request}.bed"

    # copy the assembly and annotation files to the shared output data directory if they don't exist
    if not assembly_file.exists():
        SHARED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DATA_DIR / species / f"{genome}.fna", assembly_file)
        shutil.copyfile(DATA_DIR / species / f"{genome}.gff", annotation_gff)

    if not Path(f"{assembly_file}.fai").exists() and shutil.which("samtools"):
        # failures are tolerated, add-assembly can index the fasta itself
        subprocess.run(["samtools", "faidx", str(assembly_file)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    if not annotation_sorted.exists():
        # npx @jbrowse/cli sort-gff <gff> | bgzip > <sorted.gff.gz>
        with annotation_sorted.open("wb") as out:
            sort = subprocess.Popen(["npx", "@jbrowse/cli", "sort-gff", str(annotation_gff)], stdout=subprocess.PIPE)
            bgzip = subprocess.Popen(["bgzip"], stdin=sort.stdout, stdout=out)
            sort.stdout.close()
            bgzip_rc, sort_rc = bgzip.wait(), sort.wait()
            if sort_rc or bgzip_rc:
                raise subprocess.CalledProcessError(sort_rc or bgzip_rc, "sort-gff | bgzip")
        subprocess.run(["tabix", str(annotation_sorted)], check=True)

    # BUG: symlink not served, therefore --load copy
    jbrowse("add-assembly", str(assembly_file), "--target", config, "--load", "copy", "--force")
    jbrowse("add-track", str(annotation_sorted), "--target", config, "--load", "copy", "--force")
    jbrowse("add-track", str(probe_file), "--target", config, "--load", "copy", "--force")
    jbrowse("text-index", "--target", config, "--force")


if __name__ == "__main__":
    if TEMPLATE_DIR.exists():
        shutil.rmtree(TEMPLATE_DIR)
    jbrowse("create", str(TEMPLATE_DIR), "--force")

    run_benchmark(
        run_request,
        output_dir=OUTPUT_DIR,
        results_path=HERE / "performance_results.csv",
        prepare_request=prepare_request,
    )
