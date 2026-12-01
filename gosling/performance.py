"""Gosling/HiGlass preprocessing benchmark.

Prepares everything HiGlass needs to serve a request to Gosling (serving itself is not measured):

* per species (converted on the first request, reused afterwards like JBrowse's shared data):
  FASTA -> HDF5 one-hot arrays (fasta_to_hdf5.py) -> multivec (clodius aggregate multivec)
* per request: probe BED -> beddb (clodius aggregate bedfile)
"""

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
FASTA_TO_HDF5 = HERE / "fasta_to_hdf5.py"
FASTA_TO_HDF5_OUTPUT = "aggregated_dict.hdf5"  # hard-coded in fasta_to_hdf5.py, written to its working directory

# column order produced by fasta_to_hdf5.py
ROW_INFOS = ["A", "T", "G", "C", "N", "Other"]

GENOMES = {
    "human": "GCF_000001405.39_GRCh38.p13_genomic",
    "mouse": "GCF_000001635.26_GRCm38.p6_genomic",
}

def write_chrom_sizes(fasta: Path, chrom_sizes: Path) -> None:
    """Write ``<sequence id>\\t<length>`` for every FASTA record, in file order (same keys as fasta_to_hdf5.py)."""
    with fasta.open("rb") as f_in, chrom_sizes.open("w") as f_out:
        name, length = None, 0
        for line in f_in:
            if line.startswith(b">"):
                if name is not None:
                    f_out.write(f"{name}\t{length}\n")
                name, length = line[1:].split(None, 1)[0].decode(), 0
            else:
                length += len(line.rstrip())
        if name is not None:
            f_out.write(f"{name}\t{length}\n")


def ensure_multivec(species: str) -> Path:
    """Make sure the genome sequence of ``species`` is available as multivec; returns the chrom sizes file."""
    genome = GENOMES[species]
    fasta = DATA_DIR / species / f"{genome}.fna"
    chrom_sizes = SHARED_DATA_DIR / f"{genome}.chrom.sizes"
    row_infos = SHARED_DATA_DIR / "bases.txt"
    multivec = SHARED_DATA_DIR / f"{genome}.multires.mv5"

    if multivec.exists():
        return chrom_sizes

    work_dir = SHARED_DATA_DIR / f"{species}_tmp"
    work_dir.mkdir(parents=True, exist_ok=True)

    write_chrom_sizes(fasta, chrom_sizes)
    row_infos.write_text("\n".join(ROW_INFOS) + "\n")

    # FASTA -> HDF5 (one dataset per sequence, n x 6 one-hot)
    subprocess.run(["python", str(FASTA_TO_HDF5), str(fasta)], cwd=work_dir, check=True, stdout=subprocess.DEVNULL)

    # HDF5 -> multi-resolution multivec; written under a temporary name so an aborted run is never reused
    partial = work_dir / multivec.name
    subprocess.run(
        [
            "clodius", "aggregate", "multivec",
            "--chromsizes-filename", str(chrom_sizes),
            "--starting-resolution", "1",
            "--row-infos-filename", str(row_infos),
            "--output-file", str(partial),
            str(work_dir / FASTA_TO_HDF5_OUTPUT),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    partial.rename(multivec)

    # the intermediate HDF5 file is not served by HiGlass, so it doesn't count towards the storage footprint
    shutil.rmtree(work_dir)
    return chrom_sizes


def run_request(request: str) -> None:
    species = "human" if request.startswith("human") else "mouse"
    chrom_sizes = ensure_multivec(species)

    # probes BED -> beddb
    request_dir = OUTPUT_DIR / request
    request_dir.mkdir(parents=True, exist_ok=True)
    beddb = request_dir / "probes.beddb"
    subprocess.run(
        [
            "clodius", "aggregate", "bedfile",
            "--chromsizes-filename", str(chrom_sizes),
            "--output-file", str(beddb),
            str(DATA_DIR / "probes" / f"{request}.bed"),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
    )
    # clodius exits with 0 without writing anything if the first BED chromosome is not in the chrom sizes
    if not beddb.exists():
        raise RuntimeError(f"clodius did not create {beddb}; do the BED chromosome names match {chrom_sizes.name}?")


if __name__ == "__main__":
    run_benchmark(
        run_request,
        output_dir=OUTPUT_DIR,
        results_path=HERE / "performance_results.csv",
    )
