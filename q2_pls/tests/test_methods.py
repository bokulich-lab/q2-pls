# ----------------------------------------------------------------------------
# Copyright (c) 2026, Bokulich Laboratories.
#
# Distributed under the terms of the Modified BSD License.
#
# The full license is in the file LICENSE, distributed with this software.
# ----------------------------------------------------------------------------

import pandas as pd
from pandas.testing import assert_frame_equal
from q2_types.feature_table import BIOMV100Format
from rachis import Artifact
from rachis.plugin.testing import TestPluginBase


class DuplicateTableTests(TestPluginBase):
    package = "q2_pls.tests"

    def test_duplicate_table(self):
        table = Artifact.import_data(
            "FeatureTable[Frequency]",
            self.get_data_path("table-1.biom"),
            view_type=BIOMV100Format,
        )

        (duplicate,) = self.plugin.actions["duplicate_table"](table=table)

        self.assertNotEqual(table.uuid, duplicate.uuid)
        assert_frame_equal(table.view(pd.DataFrame), duplicate.view(pd.DataFrame))
