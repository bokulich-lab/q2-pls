# ----------------------------------------------------------------------------
# Copyright (c) 2026, Bokulich Laboratories.
#
# Distributed under the terms of the Modified BSD License.
#
# The full license is in the file LICENSE, distributed with this software.
# ----------------------------------------------------------------------------

from q2_types.feature_table import FeatureTable, Frequency
from rachis.plugin import Plugin

from q2_pls import __version__
from q2_pls._methods import duplicate_table

plugin = Plugin(
    name="pls",
    version=__version__,
    website="https://github.com/bokulich-lab/q2-pls",
    package="q2_pls",
    description="A Rachis plugin for multi-omics analyses with mixOmics",
    short_description="Multi-omics with mixOmics",
)

plugin.methods.register_function(
    function=duplicate_table,
    inputs={"table": FeatureTable[Frequency]},
    parameters={},
    outputs=[("new_table", FeatureTable[Frequency])],
    input_descriptions={"table": "The feature table to duplicate."},
    output_descriptions={"new_table": "The duplicated feature table."},
    name="Duplicate table",
    description="Create a copy of a feature table with a new UUID.",
)
