##########################################################################
# NSAp - Copyright (C) CEA, 2021 - 2026
# Distributed under the terms of the CeCILL-B license, as published by
# the CEA-CNRS-INRIA. Refer to the LICENSE file or to
# http://www.cecill.info/licences/Licence_CeCILL-B_V1-en.html
# for details.
##########################################################################

import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pandas as pd

from brainprep import interfaces
from brainprep.config import Config
from brainprep.workflow import brainprep_group_sbm


class TestGroupSBM(unittest.TestCase):
    """ Check the Euler number quality control of the group-level SBM.
    """

    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.output_dir = Path(tmpdir.name) / "derivatives"
        for subject, number in (("a", -20), ("b", -100), ("c", -300)):
            log_file = (
                self.output_dir / "sbm" / "subjects" / f"sub-{subject}" /
                "ses-01" / "run-01" / "scripts" / "recon-all.log"
            )
            log_file.parent.mkdir(parents=True)
            log_file.write_text(
                f"orig.nofix lheno = {number}, rheno = {number}\n"
            )

    def run_group_sbm(self, **kwargs):
        # The summary step requires FreeSurfer.
        with (mock.patch.object(
                interfaces, "reconall_summary", return_value=[]),
              Config(verbose=False)):
            outputs = brainprep_group_sbm(
                output_dir=self.output_dir.parent, **kwargs
            )
        scores = pd.read_csv(outputs.euler_numbers_file, sep="\t")
        return dict(zip(scores["participant_id"], scores["qc"]))

    def test_default_threshold(self):
        self.assertEqual(self.run_group_sbm(), {"a": 1, "b": 1, "c": 0})

    def test_user_threshold(self):
        self.assertEqual(
            self.run_group_sbm(euler_threshold=-50), {"a": 1, "b": 0, "c": 0}
        )
        self.assertEqual(
            self.run_group_sbm(euler_threshold=-400), {"a": 1, "b": 1, "c": 1}
        )


if __name__ == "__main__":
    unittest.main()
