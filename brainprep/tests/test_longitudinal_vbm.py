##########################################################################
# NSAp - Copyright (C) CEA, 2026
# Distributed under the terms of the CeCILL-B license, as published by
# the CEA-CNRS-INRIA. Refer to the LICENSE file or to
# http://www.cecill.info/licences/Licence_CeCILL-B_V1-en.html
# for details.
##########################################################################

import tempfile
import unittest
from pathlib import Path

import pandas as pd
from scipy.io import savemat

import brainprep.interfaces as interfaces
from brainprep.config import Config

ATLASES = [
    *[f"Schaefer2018_{size}Parcels_17Networks_order"
      for size in (100, 200, 400, 600)],
    "aal3", "cobra", "hammers", "ibsr", "julichbrain", "lpba40", "mori",
    "neuromorphometrics", "suit", "thalamic_nuclei", "thalamus",
]


class TestGroupVBMReports(unittest.TestCase):
    """ Group level VBM tables built from synthetic CAT12 outputs.
    """

    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.root = Path(tmpdir.name)

    def write_report(self, session, name, tiv):
        report_dir = (
            self.root / "subjects" / "sub-01" / f"ses-{session}" / "report"
        )
        report_dir.mkdir(parents=True, exist_ok=True)
        # The volumes are read from the eighth child of the CAT12 report.
        padding = "".join(f"<item{idx}><x>1</x></item{idx}>"
                          for idx in range(6))
        (report_dir / f"cat_{name}.xml").write_text(
            f"<S>{padding}"
            "<qualityratings><ICR>2</ICR><NCR>2</NCR><IQR>2</IQR>"
            "</qualityratings>"
            f"<subjectmeasures><vol_TIV>{tiv}</vol_TIV>"
            "<vol_abs_CGW>[300 600 500 0]</vol_abs_CGW></subjectmeasures>"
            "</S>"
        )

    def write_rois(self, session, name):
        label_dir = (
            self.root / "subjects" / "sub-01" / f"ses-{session}" / "label"
        )
        label_dir.mkdir(parents=True, exist_ok=True)
        atlas = {
            "ids": [1, 2],
            "names": ["A", "B"],
            "data": {key: [1., 2.] for key in ("Vgm", "Vwm", "Vcsf")},
        }
        savemat(
            label_dir / f"catROI_{name}.mat",
            {"S": dict.fromkeys(ATLASES, atlas)},
            long_field_names=True,
        )

    def write_dataset(self, prefix):
        for session, tiv in (("01", 1401), ("02", 1402)):
            name = f"{prefix}sub-01_ses-{session}_run-01_T1w"
            self.write_report(session, name, tiv)
            self.write_rois(session, name)

    def check_tables(self):
        with Config(verbose=False, no_color=True):
            stats_file = interfaces.vbm_metrics(self.root)
            volume_file = interfaces.cat12vbm_morphometry(self.root)[-1]
        stats = pd.read_csv(stats_file, sep="\t", dtype=str)
        volumes = pd.read_csv(volume_file, sep="\t", dtype=str)
        self.assertEqual(sorted(stats["session"]), ["01", "02"])
        self.assertEqual(volumes["session"].tolist(), ["01", "02"])
        self.assertEqual(volumes["TIV"].astype(float).tolist(), [1401, 1402])

    def test_cross_sectional(self):
        self.write_dataset(prefix="")
        self.check_tables()

    def test_longitudinal_ignores_average(self):
        self.write_dataset(prefix="r")
        self.write_report("01", "avg_sub-01_ses-01_run-01_T1w", 9999)
        self.check_tables()


if __name__ == "__main__":
    unittest.main()
