import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import D3GB

from benchmark import run_benchmark

DATA_DIR = HERE.parent / "DATA"
OUTPUT_DIR = HERE / "output"

GENOMES = {
    "human": DATA_DIR / "human" / "GCF_000001405.39_GRCh38.p13_genomic",
    "mouse": DATA_DIR / "mouse" / "GCF_000001635.26_GRCm38.p6_genomic",
}


def run_request(request: str) -> None:
    genome = GENOMES["human" if request.startswith("human") else "mouse"]
    fasta = f"{genome}.fna.gz"

    # Create a D3GB instance and load the genome data
    gb = D3GB.genomebrowser((fasta,), directory=str(OUTPUT_DIR / request))
    gb.addSequence(fasta)
    gb.addTrack(str(DATA_DIR / "probes" / f"{request}.bed"), trackname="Probes", color="blue")
    gb.addGFF(f"{genome}.gff.gz")


if __name__ == "__main__":
    run_benchmark(run_request, output_dir=OUTPUT_DIR, results_path=HERE / "performance_results.csv")
