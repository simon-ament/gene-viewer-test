import D3GB
import os
from time import time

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





        # Create a D3GB instance and load the genome data
        if request.startswith("human"):
            gb = D3GB.genomebrowser(("../DATA/human/GCF_000001405.39_GRCh38.p13_genomic.fna.gz",), directory = f"output/{request}")
            gb.addSequence("../DATA/human/GCF_000001405.39_GRCh38.p13_genomic.fna.gz")
            gb.addTrack(f"../DATA/probes/{request}.bed", trackname="Probes", color="blue")
            gb.addGFF("../DATA/human/GCF_000001405.39_GRCh38.p13_genomic.gff.gz")
        elif request.startswith("mouse"):
            gb = D3GB.genomebrowser(("../DATA/mouse/GCF_000001635.26_GRCm38.p6_genomic.fna.gz",), directory = f"output/{request}")
            gb.addSequence("../DATA/mouse/GCF_000001635.26_GRCm38.p6_genomic.fna.gz")
            gb.addTrack(f"../DATA/probes/{request}.bed", trackname="Probes", color="blue")
            gb.addGFF("../DATA/mouse/GCF_000001635.26_GRCm38.p6_genomic.gff.gz")




        print(f"Request: {request} completed.")
        output_folder_size = 0
        for dirpath, dirnames, filenames in os.walk("output"):
            for f in filenames:
                fp = os.path.join(dirpath, f)
                output_folder_size += os.path.getsize(fp)
        results += f"{request},{i+1},{time() - start_time:.2f},{output_folder_size - start_output_folder_size}\n"
        
    
with open("performance_results.csv", "w") as f:
    f.write(results)
