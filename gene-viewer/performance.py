import pandas as pd
from time import time
import os

from gene_viewer import GeneViewer

requests = ["human1", "mouse1", "human2", "mouse2", "human3", "mouse3", "human4", "mouse4", "human5", "mouse5"]
results = "request,iteration,time_taken,storage_diff\n"

for i in range(10):
    # empty output folder before each iteration
    os.system("rm -rf output/*")
    for request in requests:
        print(f"Request: {request}, Iteration: {i+1}")
        # caputure time and storage for every request
        start_output_folder_size = 0
        for dirpath, dirnames, filenames in os.walk("output"):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                start_output_folder_size += os.path.getsize(fp)
        start_time = time()





        # Create a GeneViewer instance
        viewer = GeneViewer(request, "output", genes_without_probes="cache", species="Homo sapiens" if request.startswith("human") else "Mus musculus", source="NCBI")

        # Load the sequences and regions
        if request.startswith("human"):
            viewer.load_sequences_Fasta("../DATA/human/GCF_000001405.39_GRCh38.p13_genomic.fna")
            viewer.load_regions_GTF("../DATA/human/GCF_000001405.39_GRCh38.p13_genomic.gtf")
        elif request.startswith("mouse"):
            viewer.load_sequences_Fasta("../DATA/mouse/GCF_000001635.26_GRCm38.p6_genomic.fna")
            viewer.load_regions_GTF("../DATA/mouse/GCF_000001635.26_GRCm38.p6_genomic.gtf")
        viewer.fill_gaps_with_introns()

        # Load probes by iterating over them
        probes = pd.read_csv(f"../DATA/probes/{request}.csv")
        for _, probe in probes.iterrows():
            # input: "['transcript1', 'transcript2']"
            transcript_ids = probe['transcript_ids'].strip("[]").replace("'", "").split(", ")
            probe_dict = {
                "id": probe['id'],
                "start": probe['start'],
                "end": probe['end'],
                "transcript_ids": transcript_ids
            }
            viewer.add_probe(probe['gene_id'], "Probes", probe_dict)
        
        viewer.save()





        print(f"Request: {request} completed.")
        output_folder_size = 0
        for dirpath, dirnames, filenames in os.walk("output"):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                output_folder_size += os.path.getsize(fp)
        results += f"{request},{i+1},{time() - start_time:.2f},{output_folder_size - start_output_folder_size}\n"

with open("performance_results.csv", "w") as f:
    f.write(results)
    