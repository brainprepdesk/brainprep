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

import nibabel
import numpy as np
import pandas as pd

from brainprep.config import Config
from brainprep.interfaces import meancorr


class TestMeanCorrelation(unittest.TestCase):
    """ Check the correlation-based quality control on synthetic images.
    """

    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.root = Path(tmpdir.name)
        self.output_dir = self.root / "output"
        self.output_dir.mkdir()
        self.rng = np.random.default_rng(42)
        self.affine = np.diag([1.5, 1.5, 1.5, 1.])
        self.reference = self.rng.random((12, 13, 14))
        self.reference_file = self.save(self.reference, "reference.nii.gz")

    def save(self, arr, name, affine=None):
        path = self.root / name
        im = nibabel.Nifti1Image(
            arr.astype(np.float32),
            self.affine if affine is None else affine,
        )
        nibabel.save(im, path)
        return path

    def save_subject(self, arr, subject, affine=None):
        return self.save(
            arr, f"sub-{subject}_ses-01_run-01_T1w.nii.gz", affine
        )

    def run_meancorr(self, reference_file):
        with Config(verbose=False):
            scores_file = meancorr(
                str(self.root / "sub-*_T1w.nii.gz"),
                reference_file,
                self.output_dir,
                correlation_threshold=0.5,
            )
        return pd.read_csv(
            scores_file, sep="\t", dtype={"participant_id": str}
        ).set_index("participant_id")

    def test_scores_depend_on_the_subject_image(self):
        images = {
            "same": self.reference,
            "noisy": self.reference + self.rng.normal(
                scale=0.1, size=self.reference.shape),
            "inverted": 1 - self.reference,
            "random": self.rng.random(self.reference.shape),
        }
        for subject, arr in images.items():
            self.save_subject(arr, subject)
        scores = self.run_meancorr(self.reference_file)
        for subject, arr in images.items():
            expected = np.corrcoef(self.reference.ravel(), arr.ravel())[0, 1]
            self.assertAlmostEqual(
                scores.loc[subject, "mean_correlation"], expected, places=5
            )
        self.assertEqual(
            scores["qc"].to_dict(),
            {"same": 1, "noisy": 1, "inverted": 0, "random": 0},
        )

    def test_incompatible_shape(self):
        self.save_subject(self.reference[:-1], "a")
        with self.assertRaisesRegex(ValueError, "incompatible shape"):
            self.run_meancorr(self.reference_file)

    def test_incompatible_orientation(self):
        self.save_subject(self.reference, "a", affine=np.eye(4))
        with self.assertRaisesRegex(ValueError, "incompatible orientation"):
            self.run_meancorr(self.reference_file)

    def test_multi_volume_reference(self):
        # Same layout as the DARTEL template: one tissue map per volume.
        tissues = self.rng.random((*self.reference.shape, 2)) / 2
        template_file = self.save(tissues, "template.nii.gz")
        self.save_subject(tissues.sum(axis=-1), "brain")
        self.save_subject(self.rng.random(self.reference.shape), "random")
        scores = self.run_meancorr(template_file)
        self.assertAlmostEqual(
            scores.loc["brain", "mean_correlation"], 1, places=5
        )
        self.assertEqual(scores["qc"].to_dict(), {"brain": 1, "random": 0})


if __name__ == "__main__":
    unittest.main()
