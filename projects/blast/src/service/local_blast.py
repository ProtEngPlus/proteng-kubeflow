import logging
import os
import subprocess
import tempfile

import pandas as pd

logger = logging.getLogger("blast_service")

# Databases installed on the machine are chosen with this prefix, so every
# database name NCBI accepts keeps going to NCBI.
LOCAL_PREFIX = "local:"
PROGRAMS = {"blastp"}
TIMEOUT_SECONDS = int(os.getenv("LOCAL_BLAST_TIMEOUT_SECONDS") or 900)

# Parameters of the NCBI web service that have a command line flag. The rest of
# BlastParams is either specific to the web service (service, format_object,
# entrez_query) or applied after parsing: perc_ident has no blastp flag, and
# hsp_cov and seq_length are already handled by filter_hits.
FLAGS = {
    "expect": "-evalue",
    "hitlist_size": "-max_target_seqs",
    "matrix_name": "-matrix",
    "word_size": "-word_size",
    "threshold": "-threshold",
    "composition_based_statistics": "-comp_based_stats",
}


def is_local(database: str) -> bool:
    return str(database).startswith(LOCAL_PREFIX)


def database_name(database: str) -> str:
    name = str(database)[len(LOCAL_PREFIX) :]
    # the name reaches a command line, so keep it to one plain database alias
    if not name or name.startswith("-") or not name.replace("_", "").isalnum():
        raise ValueError(f"unsupported local BLAST database {database!r}")
    return name


def build_command(params: dict, query_path: str) -> list[str]:
    program = params.get("program")
    if program not in PROGRAMS:
        raise ValueError(f"unsupported local BLAST program {program!r}")
    command = [
        program,
        "-db",
        database_name(params.get("database", "")),
        "-query",
        query_path,
        "-outfmt",
        "5",
    ]
    for key, flag in FLAGS.items():
        value = params.get(key)
        if value is not None:
            command += [flag, str(value)]
    return command


def search_blast(params: dict, job_id: str, run=subprocess.run) -> str:
    sequence = (params.get("sequence") or "").strip()
    if not sequence:
        raise ValueError("the query sequence is empty")
    with tempfile.TemporaryDirectory(prefix=f"blast_{job_id}_") as work:
        query_path = os.path.join(work, "query.fasta")
        with open(query_path, "w") as query_file:
            query_file.write(f">query\n{sequence}\n")
        command = build_command(params, query_path)
        logger.info(f"job id {job_id}: running {' '.join(command[:5])}")
        result = run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=TIMEOUT_SECONDS,
        )
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        raise RuntimeError(
            f"{command[0]} exited {result.returncode}: "
            f"{detail[-1] if detail else 'no error output'}"
        )
    return result.stdout


def filter_by_identity(df: pd.DataFrame, perc_ident) -> tuple[pd.DataFrame, int]:
    # The NCBI web service applies PERC_IDENT itself; blastp has no such flag.
    if not perc_ident:
        return df, 0
    kept = df[df["percent_identity"] >= perc_ident]
    return kept, len(df) - len(kept)
