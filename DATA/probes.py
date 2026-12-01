# Reads in probes.xlsx and converts it into csv and bed files
# 1. loads "human" and "mouse" tables from probes.xlsx
# 2. filters out rows with missing values in the "GenomicPosition" column
# 3. does the following 5 times:
    # 1. selects a random set of 1000 probes per species
    # 2. explodes probes on "GenomicPosition" column (column G, split by ",")
    # 3. stores all associated probes in csv and bed (file names: human1 to human5 and mouse1 to mouse5)

# chromosome -> RefSeq accession, must match the sequence IDs in the genome FASTA/GFF files (see sources.txt)
# GRCh38.p13 (GCF_000001405.39)
human_chrom_map = {
    "1": "NC_000001.11",
    "2": "NC_000002.12",
    "3": "NC_000003.12",
    "4": "NC_000004.12",
    "5": "NC_000005.10",
    "6": "NC_000006.12",
    "7": "NC_000007.14",
    "8": "NC_000008.11",
    "9": "NC_000009.12",
    "10": "NC_000010.11",
    "11": "NC_000011.10",
    "12": "NC_000012.12",
    "13": "NC_000013.11",
    "14": "NC_000014.9",
    "15": "NC_000015.10",
    "16": "NC_000016.10",
    "17": "NC_000017.11",
    "18": "NC_000018.10",
    "19": "NC_000019.10",
    "20": "NC_000020.11",
    "21": "NC_000021.9",
    "22": "NC_000022.11",
    "X": "NC_000023.11",
    "Y": "NC_000024.10",
    # Add more mappings as needed
}

# GRCm38.p6 (GCF_000001635.26)
mouse_chrom_map = {
    "1": "NC_000067.6",
    "2": "NC_000068.7",
    "3": "NC_000069.6",
    "4": "NC_000070.6",
    "5": "NC_000071.6",
    "6": "NC_000072.6",
    "7": "NC_000073.6",
    "8": "NC_000074.6",
    "9": "NC_000075.6",
    "10": "NC_000076.6",
    "11": "NC_000077.6",
    "12": "NC_000078.6",
    "13": "NC_000079.6",
    "14": "NC_000080.6",
    "15": "NC_000081.6",
    "16": "NC_000082.6",
    "17": "NC_000083.6",
    "18": "NC_000084.6",
    "19": "NC_000085.6",
    "X": "NC_000086.7",
    "Y": "NC_000087.7",
    # Add more mappings as needed
}


def to_ncbi_chroms(chroms, chrom_map):
    """Map chromosome names to RefSeq accessions; fail instead of silently writing empty chromosomes."""
    mapped = chroms.map(chrom_map)
    unmapped = sorted(chroms[mapped.isna()].unique())
    if unmapped:
        raise ValueError(f"No RefSeq accession for chromosomes {unmapped}, extend the chromosome map")
    return mapped

import pandas as pd

if __name__ == "__main__":
    # Load the "human" and "mouse" tables from probes.xlsx
    human_df = pd.read_excel("probes.xlsx", sheet_name="human")
    mouse_df = pd.read_excel("probes.xlsx", sheet_name="mouse")

    # Filter out rows with missing values in the "GenomicPosition" column
    human_df = human_df.dropna(subset=["GenomicPosition"])
    mouse_df = mouse_df.dropna(subset=["GenomicPosition"])

    for i in range(1, 6):
        # Select a random set of 1000 probes per species
        human_sample = human_df.sample(n=1000, random_state=i)
        mouse_sample = mouse_df.sample(n=1000, random_state=i)

        # Explode probes on "GenomicPosition" column (column G, split by ",")
        human_exploded = human_sample.assign(GenomicPosition=human_sample["GenomicPosition"].str.split(",")).explode("GenomicPosition")
        mouse_exploded = mouse_sample.assign(GenomicPosition=mouse_sample["GenomicPosition"].str.split(",")).explode("GenomicPosition")

        # Transform data
        # ProbeDisplayName -> name
        # GenomicPosition -> chrom, start, end
        # TargetName -> gene_id
        # Accessions -> transcript_ids (list separated by ",")

        human_exploded["chrom"] = human_exploded["GenomicPosition"].str.extract(r'chr(\w+)')
        human_exploded["start"] = human_exploded["GenomicPosition"].str.extract(r':(\d+)-').astype(int)
        human_exploded["end"] = human_exploded["GenomicPosition"].str.extract(r'-(\d+)').astype(int)
        human_exploded["id"] = human_exploded["ProbeDisplayName"]
        human_exploded["gene_id"] = human_exploded["TargetName"]
        human_exploded["transcript_ids"] = human_exploded["Accessions"].str.split(",")

        mouse_exploded["chrom"] = mouse_exploded["GenomicPosition"].str.extract(r'chr(\w+)')
        mouse_exploded["start"] = mouse_exploded["GenomicPosition"].str.extract(r':(\d+)-').astype(int)
        mouse_exploded["end"] = mouse_exploded["GenomicPosition"].str.extract(r'-(\d+)').astype(int)
        mouse_exploded["id"] = mouse_exploded["ProbeDisplayName"]
        mouse_exploded["gene_id"] = mouse_exploded["TargetName"]
        mouse_exploded["transcript_ids"] = mouse_exploded["Accessions"].str.split(",")

        # Store all associated probes in csv and bed6
        human_exploded[["chrom", "start", "end", "id", "gene_id", "transcript_ids"]].to_csv(f"probes/human{i}.csv", index=False)
        human_bed6 = human_exploded[["chrom", "start", "end", "id"]].copy()
        for _ in range(2):
            human_bed6[_] = "."
        human_bed6["chrom"] = to_ncbi_chroms(human_bed6["chrom"], human_chrom_map)
        human_bed6.to_csv(f"probes/human{i}.bed", sep="\t", header=False, index=False)

        mouse_exploded[["chrom", "start", "end", "id", "gene_id", "transcript_ids"]].to_csv(f"probes/mouse{i}.csv", index=False)
        mouse_bed6 = mouse_exploded[["chrom", "start", "end", "id"]].copy()
        for _ in range(2):
            mouse_bed6[_] = "."
        mouse_bed6["chrom"] = to_ncbi_chroms(mouse_bed6["chrom"], mouse_chrom_map)
        mouse_bed6.to_csv(f"probes/mouse{i}.bed", sep="\t", header=False, index=False)
        