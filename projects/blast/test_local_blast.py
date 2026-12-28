import os
import subprocess
import unittest

import pandas as pd
from src.service.local_blast import (
    build_command,
    database_name,
    filter_by_identity,
    is_local,
    search_blast,
)

PARAMS = {
    "program": "blastp",
    "database": "local:swissprot",
    "sequence": "MALWMRLLPLLALLALWGPD",
    "expect": 10.0,
    "hitlist_size": 50,
    "matrix_name": None,
    "perc_ident": 30,
    "entrez_query": "(none)",
}

XML = "<BlastOutput></BlastOutput>"


class FakeBlast:
    """Stands in for subprocess.run and records what it was asked to do."""

    def __init__(self, returncode=0, stdout=XML, stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.command = None
        self.query = None
        self.timeout = None

    def __call__(self, command, **kwargs):
        self.command = command
        self.timeout = kwargs.get("timeout")
        with open(command[command.index("-query") + 1]) as query_file:
            self.query = query_file.read()
        return subprocess.CompletedProcess(
            command, self.returncode, self.stdout, self.stderr
        )


class LocalBlastTest(unittest.TestCase):
    def test_only_the_prefix_selects_the_local_path(self):
        self.assertTrue(is_local("local:swissprot"))
        self.assertFalse(is_local("nr"))
        self.assertFalse(is_local("nr_cluster_seq"))
        self.assertFalse(is_local("swissprot"))

    def test_database_name_drops_the_prefix(self):
        self.assertEqual(database_name("local:swissprot"), "swissprot")
        self.assertEqual(database_name("local:nr_cluster_seq"), "nr_cluster_seq")

    def test_a_database_name_that_is_not_a_plain_alias_is_rejected(self):
        for database in ("local:", "local:../etc/passwd", "local:-db", "local:a b"):
            with self.assertRaises(ValueError):
                database_name(database)

    def test_command_carries_the_parameters_that_have_a_flag(self):
        command = build_command(PARAMS, "/tmp/query.fasta")
        self.assertEqual(command[0], "blastp")
        self.assertEqual(command[command.index("-db") + 1], "swissprot")
        self.assertEqual(command[command.index("-query") + 1], "/tmp/query.fasta")
        self.assertEqual(command[command.index("-outfmt") + 1], "5")
        self.assertEqual(command[command.index("-evalue") + 1], "10.0")
        self.assertEqual(command[command.index("-max_target_seqs") + 1], "50")

    def test_command_leaves_out_parameters_that_are_unset_or_web_only(self):
        command = build_command(PARAMS, "/tmp/query.fasta")
        for flag in ("-matrix", "-word_size", "-entrez_query", "-perc_ident"):
            self.assertNotIn(flag, command)

    def test_an_unsupported_program_is_rejected(self):
        with self.assertRaises(ValueError):
            build_command({**PARAMS, "program": "blastn"}, "/tmp/query.fasta")

    def test_search_writes_the_query_as_fasta_and_returns_the_xml(self):
        blast = FakeBlast()
        self.assertEqual(search_blast(PARAMS, "job1", run=blast), XML)
        self.assertEqual(blast.query, ">query\nMALWMRLLPLLALLALWGPD\n")
        self.assertIsNotNone(blast.timeout)

    def test_the_query_file_is_removed_once_the_search_is_over(self):
        blast = FakeBlast()
        search_blast(PARAMS, "job1", run=blast)
        self.assertFalse(
            os.path.exists(blast.command[blast.command.index("-query") + 1])
        )

    def test_an_empty_sequence_never_reaches_blastp(self):
        blast = FakeBlast()
        with self.assertRaises(ValueError):
            search_blast({**PARAMS, "sequence": "  "}, "job1", run=blast)
        self.assertIsNone(blast.command)

    def test_a_failed_search_raises_with_the_last_error_line(self):
        blast = FakeBlast(
            returncode=2, stdout="", stderr="warming up\nBLAST Database error"
        )
        with self.assertRaises(RuntimeError) as raised:
            search_blast(PARAMS, "job1", run=blast)
        self.assertIn("BLAST Database error", str(raised.exception))


class FilterByIdentityTest(unittest.TestCase):
    def frame(self):
        return pd.DataFrame({"percent_identity": [99.0, 30.0, 12.5]})

    def test_hits_below_the_threshold_are_dropped(self):
        kept, dropped = filter_by_identity(self.frame(), 30)
        self.assertEqual(list(kept["percent_identity"]), [99.0, 30.0])
        self.assertEqual(dropped, 1)

    def test_no_threshold_keeps_every_hit(self):
        for perc_ident in (None, 0):
            kept, dropped = filter_by_identity(self.frame(), perc_ident)
            self.assertEqual(len(kept), 3)
            self.assertEqual(dropped, 0)


if __name__ == "__main__":
    unittest.main()
