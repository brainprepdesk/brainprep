##########################################################################
# NSAp - Copyright (C) CEA, 2026
# Distributed under the terms of the CeCILL-B license, as published by
# the CEA-CNRS-INRIA. Refer to the LICENSE file or to
# http://www.cecill.info/licences/Licence_CeCILL-B_V1-en.html
# for details.
##########################################################################

import os
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

import brainprep.interfaces as interfaces
from brainprep.config import Config


class FakeEvaluation:
    """ Reproduce where AMICO reads and writes files, without any fit.
    """

    def __init__(self, study_path=".", subject=".", output_path=None):
        self.config = {"study_path": study_path, "output_path": output_path}
        self.model = mock.Mock()

    def set_config(self, key, value):
        self.config[key] = value

    def load_data(self, **kwargs):
        pass

    def set_model(self, name):
        self.set_config(
            "ATOMS_path",
            os.path.join(self.config["study_path"], "kernels", name),
        )

    def generate_kernels(self, regenerate=False):
        kernels_dir = Path(self.config["ATOMS_path"])
        kernels_dir.mkdir(parents=True, exist_ok=True)
        (kernels_dir / "A_001.npy").touch()

    def load_kernels(self):
        pass

    def fit(self):
        pass

    def save_results(self):
        for name in ("config.pickle", "fit_NDI.nii.gz", "fit_FWF.nii.gz",
                     "fit_ODI.nii.gz"):
            (Path(self.config["output_path"]) / name).touch()


class TestNoddiKernels(unittest.TestCase):
    """ Location of the intermediate files written by AMICO.
    """

    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.root = Path(tmpdir.name).resolve()
        self.working_dir = self.root / "cwd"
        self.working_dir.mkdir()
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.working_dir)

    def test_kernels_in_workspace(self):
        amico = types.SimpleNamespace(
            Evaluation=FakeEvaluation,
            setup=mock.Mock(),
            util=mock.Mock(),
        )
        dwi_file = self.root / "sub-01_ses-01_dwi.nii.gz"
        mask_file = self.root / "sub-01_ses-01_mask.nii.gz"
        dwi_file.touch()
        mask_file.touch()
        workspace_dir = self.root / "workspace"
        with (
            mock.patch.dict("sys.modules", {"amico": amico}),
            mock.patch.dict(os.environ),
            Config(verbose=False, no_color=True),
        ):
            interfaces.noddifit(
                dwi_file,
                mask_file,
                workspace_dir,
                self.root / "output",
                {"sub": "01", "ses": "01"},
            )
        self.assertEqual(list(self.working_dir.iterdir()), [])
        self.assertTrue(
            (workspace_dir / "kernels" / "NODDI" / "A_001.npy").is_file()
        )


if __name__ == "__main__":
    unittest.main()
