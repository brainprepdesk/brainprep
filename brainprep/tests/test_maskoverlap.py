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
from brainprep.interfaces import maskdiff, maskoverlap


class TestMaskOverlap(unittest.TestCase):
    """ Check the overlap-based quality control on synthetic masks.
    """

    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.root = Path(tmpdir.name)
        self.output_dir = self.root / "output"
        self.output_dir.mkdir()
        self.affine = np.diag([2., 2., 2., 1.])
        self.shape = (10, 10, 10)

    def make_mask(self, name, start, stop, shape=None):
        arr = np.zeros(shape or self.shape, dtype=np.uint8)
        arr[start:stop] = 1
        path = self.root / f"{name}.nii.gz"
        nibabel.save(nibabel.Nifti1Image(arr, self.affine), path)
        return path

    def run_maskdiff(self, mask1_file, mask2_file, subject="a", **kwargs):
        entities = {"sub": subject, "ses": "01", "run": "01", "mod": "T1w"}
        with Config(verbose=False):
            return maskdiff(
                mask1_file, mask2_file, self.output_dir, entities, **kwargs
            )

    def test_mask_inversion(self):
        # mask1 covers slices 0-5 and mask2 slices 4-9 (100 voxels per slice).
        mask1_file = self.make_mask("mask1", 0, 6)
        mask2_file = self.make_mask("mask2", 4, 10)
        expected = {
            (False, False): [600, 600, 200],
            (True, False): [400, 600, 400],
            (False, True): [600, 400, 400],
            (True, True): [400, 400, 0],
        }
        for (inv_mask1, inv_mask2), voxels in expected.items():
            with self.subTest(inv_mask1=inv_mask1, inv_mask2=inv_mask2):
                summary_file = self.run_maskdiff(
                    mask1_file,
                    mask2_file,
                    inv_mask1=inv_mask1,
                    inv_mask2=inv_mask2,
                )
                df = pd.read_csv(summary_file, sep="\t")
                self.assertEqual(
                    df["mask"].to_list(), ["mask1", "mask2", "intersection"]
                )
                self.assertEqual(df["voxels"].to_list(), voxels)
                np.testing.assert_allclose(
                    df["volume_mm3"], 8 * np.array(voxels)
                )

    def test_incompatible_shape(self):
        mask1_file = self.make_mask("mask1", 0, 6)
        mask2_file = self.make_mask("mask2", 0, 6, shape=(10, 10, 9))
        for inv_mask2 in (False, True):
            with (self.subTest(inv_mask2=inv_mask2),
                  self.assertRaisesRegex(ValueError, "Mask shapes differ")):
                self.run_maskdiff(mask1_file, mask2_file, inv_mask2=inv_mask2)

    def test_defacing_overlap(self):
        # The defacing mask is 1 where voxels are kept, 0 where removed.
        brain_file = self.make_mask("brain", 3, 10)
        masks = {
            "safe": self.make_mask("safe", 2, 10),
            "cut": self.make_mask("cut", 5, 10),
        }
        for subject, mask_file in masks.items():
            summary_file = self.run_maskdiff(
                brain_file, mask_file, subject=subject, inv_mask2=True
            )
        with Config(verbose=False):
            overlap_file = maskoverlap(
                str(summary_file.parent / "*_maskdiff.tsv"),
                self.output_dir,
                overlap_threshold=0.05,
            )
        scores = pd.read_csv(overlap_file, sep="\t").set_index(
            "participant_id"
        )
        columns = ["mask_size", "intersection_size", "overlap", "qc"]
        self.assertEqual(
            scores.loc["safe", columns].to_list(), [200, 0, 0, 1]
        )
        self.assertEqual(
            scores.loc["cut", columns].to_list(), [500, 200, 0.4, 0]
        )


if __name__ == "__main__":
    unittest.main()
