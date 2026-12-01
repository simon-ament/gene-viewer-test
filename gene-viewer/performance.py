import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

import pandas as pd
from gene_viewer import GeneViewer

from benchmark import run_benchmark

DATA_DIR = HERE.parent / "DATA"
OUTPUT_DIR = HERE / "output"

GENOMES = {
    "human": DATA_DIR / "human" / "GCF_000001405.39_GRCh38.p13_genomic",
    "mouse": DATA_DIR / "mouse" / "GCF_000001635.26_GRCm38.p6_genomic",
}


def run_request(request: str) -> None:
    is_human = request.startswith("human")
    genome = GENOMES["human" if is_human else "mouse"]

    # Create a GeneViewer instance
    viewer = GeneViewer(
        request,
        str(OUTPUT_DIR),
        genes_without_probes="cache",
        species="Homo sapiens" if is_human else "Mus musculus",
        source="NCBI",
    )

    # Load the sequences and regions
    viewer.load_sequences_Fasta(f"{genome}.fna")
    viewer.load_regions_GTF(f"{genome}.gtf")
    viewer.fill_gaps_with_introns()

    # Load probes by iterating over them
    probes = pd.read_csv(DATA_DIR / "probes" / f"{request}.csv")
    for _, probe in probes.iterrows():
        # input: "['transcript1', 'transcript2']"
        transcript_ids = probe["transcript_ids"].strip("[]").replace("'", "").split(", ")
        probe_dict = {
            "id": probe["id"],
            "start": probe["start"],
            "end": probe["end"],
            "transcript_ids": transcript_ids,
        }
        viewer.add_probe(probe["gene_id"], "Probes", probe_dict)

    viewer.save()


if __name__ == "__main__":
    run_benchmark(run_request, output_dir=OUTPUT_DIR, results_path=HERE / "performance_results.csv")
