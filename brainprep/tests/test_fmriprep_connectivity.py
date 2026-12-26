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

from brainprep.config import Config
from brainprep.workflow import brainprep_fmriprep


class TestFmriprepConnectivity(unittest.TestCase):
    """ Check the names of the connectivity files of the fMRI workflow.
    """

    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.root_dir = Path(tmpdir.name)
        rawdata_dir = self.root_dir / "rawdata"
        self.session_dir = rawdata_dir / "sub-01" / "ses-01"
        for dirname in ("anat", "func"):
            (self.session_dir / dirname).mkdir(parents=True)
        (rawdata_dir / "dataset_description.json").write_text("{}")
        self.t1_file = self.create_image("anat", "run-01_T1w")

    def create_image(self, dirname, suffix):
        image_file = (
            self.session_dir / dirname / f"sub-01_ses-01_{suffix}.nii.gz"
        )
        image_file.touch()
        image_file.with_name(
            image_file.name.replace(".nii.gz", ".json")
        ).write_text("{}")
        return image_file

    def run_fmriprep(self, *suffixes):
        func_files = [
            self.create_image("func", suffix) for suffix in suffixes
        ]
        with Config(dryrun=True, verbose=False):
            outputs = brainprep_fmriprep(
                t1_file=self.t1_file,
                func_files=func_files,
                freesurfer_dir=self.root_dir / "freesurfer",
                output_dir=self.root_dir,
            )
        return [path.name for path in outputs.connectivity_files]

    def test_unique_run(self):
        names = self.run_fmriprep(
            "task-rest_run-01_bold", "task-rest_run-02_bold"
        )
        self.assertEqual(len(names), 2)
        self.assertIn("_run-01_", names[0])
        self.assertIn("_run-02_", names[1])

    def test_shared_run(self):
        names = self.run_fmriprep(
            "task-rest_dir-AP_run-01_bold", "task-rest_dir-PA_run-01_bold"
        )
        self.assertEqual(len(names), 2)
        self.assertEqual(len(set(names)), 2)


if __name__ == "__main__":
    unittest.main()
