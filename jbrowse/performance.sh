#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
DATA_DIR="${ROOT_DIR}/DATA"
OUTPUT_DIR="${ROOT_DIR}/jbrowse/output"
RESULTS="request,iteration,time_taken,storage_diff\n"

mkdir -p "${OUTPUT_DIR}"
rm -rf "${ROOT_DIR}/jbrowse/template"
npx @jbrowse/cli create "${ROOT_DIR}/jbrowse/template" --force >/dev/null

REQUESTS=(
  "human1"
  "mouse1"
  "human2"
  "mouse2"
  "human3"
  "mouse3"
  "human4"
  "mouse4"
  "human5"
  "mouse5"
)

get_size_bytes() {
  if [[ -d "$1" ]]; then
    du -sb "$1" 2>/dev/null | awk '{print $1}'
  else
    echo 0
  fi
}

format_mb() {
  python3 - "$1" <<'PY'
import sys
value = int(sys.argv[1])
print(f"{value / (1024 * 1024):.2f}")
PY
}

seconds_between() {
  python3 - "$1" "$2" <<'PY'
import sys
start = float(sys.argv[1])
end = float(sys.argv[2])
print(f"{end - start:.3f}")
PY
}

for i in {1..10}; do
  echo "Iteration: ${i}"

  # empty output folder before each iteration
  if [[ -d "${OUTPUT_DIR}" ]]; then
    rm -rf "${OUTPUT_DIR}"
  fi
  
  for request in "${REQUESTS[@]}"; do
    project_dir="${OUTPUT_DIR}/${request}"
    mkdir -p "${project_dir}"
    if [[ -d "${project_dir}" ]]; then
      rm -rf "${project_dir}"
    fi
    cp -r "${ROOT_DIR}/jbrowse/template" "${project_dir}"

    if [[ "${request}" == human* ]]; then
      assembly_file="${OUTPUT_DIR}/data/GCF_000001405.39_GRCh38.p13_genomic.fna"
      annotation_file="${OUTPUT_DIR}/data/GCF_000001405.39_GRCh38.p13_genomic"
      probe_file="${DATA_DIR}/probes/${request}.bed"
      assembly_name="GRCh38"
      display_name="GRCh38"
    else
      assembly_file="${OUTPUT_DIR}/data/GCF_000001635.26_GRCm38.p6_genomic.fna"
      annotation_file="${OUTPUT_DIR}/data/GCF_000001635.26_GRCm38.p6_genomic"
      probe_file="${DATA_DIR}/probes/${request}.bed"
      assembly_name="GRCm38"
      display_name="GRCm38"
    fi

    start_output_size=$(get_size_bytes "${OUTPUT_DIR}")
    start_time=$(python3 - <<'PY'
import time
print(time.time())
PY
)

    # copy the assembly and annotation files to the output directory if they don't exist
    if [[ ! -f "${assembly_file}" ]]; then
      mkdir -p "${OUTPUT_DIR}/data"
      if [[ "${request}" == human* ]]; then
        cp "${DATA_DIR}/human/GCF_000001405.39_GRCh38.p13_genomic.fna" "${assembly_file}"
        cp "${DATA_DIR}/human/GCF_000001405.39_GRCh38.p13_genomic.gff" "${annotation_file}.gff"
      else
        cp "${DATA_DIR}/mouse/GCF_000001635.26_GRCm38.p6_genomic.fna" "${assembly_file}"
        cp "${DATA_DIR}/mouse/GCF_000001635.26_GRCm38.p6_genomic.gff" "${annotation_file}.gff"
      fi
    fi

    if [[ ! -f "${assembly_file}.fai" ]] && command -v samtools >/dev/null 2>&1; then
      samtools faidx "${assembly_file}" >/dev/null 2>&1 || true
    fi

    if [[ ! -f "${annotation_file}.sorted.gff.gz" ]]; then
      npx @jbrowse/cli sort-gff "${annotation_file}.gff" | bgzip > "${annotation_file}.sorted.gff.gz"
      tabix "${annotation_file}.sorted.gff.gz"
    fi

    npx @jbrowse/cli add-assembly "${assembly_file}" \
      --target "${project_dir}/config.json" \
      --load copy \
      --force > /dev/null
      # BUG: symlink not served

    npx @jbrowse/cli add-track "${annotation_file}.sorted.gff.gz" \
      --target "${project_dir}/config.json" \
      --load copy \
      --force > /dev/null
      # BUG: symlink not served

    npx @jbrowse/cli add-track "${probe_file}" \
      --target "${project_dir}/config.json" \
      --load copy \
      --force > /dev/null

    npx @jbrowse/cli text-index --target "${project_dir}/config.json" \
      --force > /dev/null

    end_time=$(python3 - <<'PY'
import time
print(time.time())
PY
)

    end_output_size=$(get_size_bytes "${OUTPUT_DIR}")
    elapsed=$(seconds_between "${start_time}" "${end_time}")
    storage_delta=$(python3 - "${end_output_size}" "${start_output_size}" <<'PY'
import sys
end_size = int(sys.argv[1])
start_size = int(sys.argv[2])
print(end_size - start_size)
PY
)

    storage_mb=$(format_mb "${storage_delta}")

    echo "Request: ${request} completed."
    RESULTS+="${request},${i},${elapsed},${storage_delta}\n"
  done
done

echo -e "${RESULTS}" > "performance_results.csv"
