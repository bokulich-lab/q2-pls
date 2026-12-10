# ----------------------------------------------------------------------------
# Copyright (c) 2026, Bokulich Laboratories.
#
# Distributed under the terms of the Modified BSD License.
#
# The full license is in the file LICENSE, distributed with this software.
# ----------------------------------------------------------------------------
from q2_types.feature_table import FeatureTable, Unconstrained
from rachis import Citations
from rachis.core.type import (
    Bool,
    Categorical,
    Choices,
    Collection,
    Float,
    Int,
    MetadataColumn,
    Range,
    Str,
)
from rachis.plugin import Plugin, Threads, Visualization

from q2_pls import __version__
from q2_pls import (
    AssociationMatrix,
    AssociationMatrixDirFmt,
    PLSComponentSelection,
    PLSComponentSelectionDirFmt,
    PLSFeatureSelection,
    PLSFeatureSelectionDirFmt,
    PLSFit,
    PLSFitDirFmt,
    _fit_block_splsda,
    _fit_block_splsda_visualiser,
    _select_features_block_splsda,
    _select_features_block_splsda_visualiser,
    _tune_components_block_splsda,
    _tune_components_block_visualisation,
    fit_block_splsda,
    select_features_block_splsda,
    tune_components_block_splsda,
)
from q2_pls.examples import (
    fit_block_splsda_nutrimouse,
    select_features_block_splsda_nutrimouse,
    tune_components_block_splsda_nutrimouse,
)

citations = Citations.load("citations.bib", package="q2_pls")

plugin = Plugin(
    name="pls",
    version=__version__,
    website="https://github.com/bokulich-lab/q2-pls",
    package="q2_pls",
    description="A Rachis plugin for multi-omics analyses with mixOmics.",
    short_description="Multi-omics with mixOmics",
    citations=[],
)


component_tuning_parameters = {
    "y": MetadataColumn[Categorical],
    "design_weight": Float % Range(0, 1),
    "ncomp": Int % Range(2, None),
    "scale": Bool,
    "tol": Float % Range(0, None, inclusive_start=False),
    "max_iter": Int % Range(1, None),
    "near_zero_var": Bool,
    "validation": Str % Choices("Mfold", "loo"),
    "folds": Int % Range(2, None),
    "nrepeat": Int % Range(3, None),
    "signif_threshold": Float % Range(0, 1),
    "seed": Int % Range(0, 2**31 - 1),
    "threads": Threads,
}

component_tuning_parameter_descriptions = {
    "y": "Categorical response variable to predict.",
    "design_weight": (
        "Single block-relationship weight. Provide exactly one of "
        "`design-weight` or `design-matrix`. A value from 0 to 1 creates a "
        "fully connected design matrix with this value in every off-diagonal cell; "
        "0 means no modeled block relationships and 1 is the maximum."
    ),
    "ncomp": "Number of components to fit and evaluate by cross-validation.",
    "scale": (
        "Whether to standardize every feature within each input block to zero "
        "mean and unit variance before fitting."
    ),
    "tol": (
        "Positive convergence tolerance for the iterative sPLS-DA fit. The "
        "algorithm stops updating a component when successive estimates differ "
        "by less than this value."
    ),
    "max_iter": (
        "Maximum iterative updates allowed while fitting each latent component. "
        "This limits fitting time when the convergence tolerance is not reached."
    ),
    "near_zero_var": (
        "Whether to remove predictors with zero or near-zero variance before "
        "fitting. Enable this for blocks with many zero-valued features; leave "
        "it disabled when that filtering is unnecessary to reduce computation."
    ),
    "validation": (
        "Internal cross-validation strategy used to estimate classification "
        "error rates: `Mfold` repeatedly holds out folds, while `loo` leaves out "
        "one sample at a time."
    ),
    "folds": (
        "Number of sample folds for M-fold cross-validation. Ignored when "
        "`validation` is `loo`. Each fold should contain enough samples from "
        "every response class for model fitting and evaluation."
    ),
    "nrepeat": (
        "Number of independent M-fold cross-validation repetitions. More "
        "repetitions reduce sensitivity to random fold assignments but increase "
        "runtime; it is not needed when `validation` is `loo`."
    ),
    "signif_threshold": (
        "Minimum improvement in cross-validated error rate required before an "
        "additional latent component is considered beneficial."
    ),
    "seed": "Random seed used for reproducible cross-validation fold assignments.",
    "threads": (
        "Number of BiocParallel workers used for cross-validation model fits. "
        "Use 1 for serial execution. The Rachis/QIIME value `auto` is "
        "converted to 0; both 0 and `auto` omit `workers` and let "
        "BiocParallel select its default."
    ),
}

component_tuning_input_descriptions = {
    "tables": (
        "Named feature tables used as sPLS-DA blocks. Before fitting, every "
        "block and the response are restricted to their shared sample IDs; a "
        "sample missing from one or more blocks is dropped. Table names identify "
        "the corresponding design-matrix rows and columns."
    ),
    "design_matrix": (
        "Block-relationship matrix. Provide exactly one of `design-matrix` or "
        "`design-weight`. This square table must have rows and columns named "
        "exactly as the feature-table collection, zeroes on its diagonal, and "
        "symmetric numeric off-diagonal values from 0 (no modeled relationship) "
        "to 1 (maximum modeled relationship)."
    ),
}

feature_selection_parameters = {
    **component_tuning_parameters,
    "ncomp": Int % Range(1, None),
    "keepx": Collection[Str],
    "already_tested_x": Collection[Str],
    "distance": Str % Choices("max.dist", "centroids.dist", "mahalanobis.dist"),
    "measure": Str % Choices("overall", "BER"),
    "weighted": Bool,
}

feature_selection_parameter_descriptions = {
    **component_tuning_parameter_descriptions,
    "ncomp": (
        "Number of components to tune. Provide exactly one of this value or a "
        "tuned-ncomp artifact."
    ),
    "keepx": (
        "Named comma-separated candidate feature counts for every input "
        'block. For example, microbiome="5,10" and '
        'metabolomics="20,40" test all four count pairs (5,20), '
        "(5,40), (10,20), and (10,40) for each component. Every block must "
        "provide at least one positive integer."
    ),
    "already_tested_x": (
        "Named comma-separated selected keepX counts for previously tuned "
        'components. For example, microbiome="10,8" and '
        'metabolomics="40,30" fix component 1 at (10,40) and component '
        "2 at (8,30), then tune the next component using keepx. Every block "
        "must provide the same number of selections and the block names must "
        "match the input tables."
    ),
    "distance": (
        "Prediction distance used to calculate cross-validated classification "
        "error rates and select keepX values."
    ),
    "measure": (
        "Classification error measure used to select keepX values: overall "
        "error rate or balanced error rate (BER)."
    ),
    "weighted": (
        "Whether to select keepX values using weighted voting. Disable to use "
        "majority voting."
    ),
}

feature_selection_input_descriptions = {
    **component_tuning_input_descriptions,
    "tuned_ncomp": (
        "Component-tuning artifact used to determine ncomp. Provide exactly "
        "one of this artifact or ncomp."
    ),
}

plugin.methods.register_function(
    function=_tune_components_block_splsda,
    inputs={
        "tables": Collection[FeatureTable[Unconstrained]],
        "design_matrix": AssociationMatrix,
    },
    parameters=component_tuning_parameters,
    outputs=[("tune_components", PLSComponentSelection)],
    input_descriptions=component_tuning_input_descriptions,
    parameter_descriptions=component_tuning_parameter_descriptions,
    output_descriptions={
        "tune_components": (
            "sPLS-DA weighted- and majority-vote component-tuning metrics."
        )
    },
    name="Tune block sPLS-DA (DIABLO) components",
    description=(
        "Tunes the number of components for a block sPLS-DA (DIABLO) model with the "
        "mixOmics package. The action fits a dense model across component "
        "counts and uses cross-validation to report weighted- and "
        "majority-vote classification error rates, allowing users to identify "
        "a suitable component count. For questions about the implementation or "
        "parameters, consult the mixOmics documentation: "
        "https://mixomics.org/methods/diablo/"
    ),
    citations=[
        citations["rohart2017mixomics"],
    ],
)

plugin.pipelines.register_function(
    function=_tune_components_block_visualisation,
    inputs={"tune_components": PLSComponentSelection},
    parameters={},
    outputs=[("visualization", Visualization)],
    input_descriptions={
        "tune_components": (
            "sPLS-DA weighted- and majority-vote component-tuning metrics."
        )
    },
    parameter_descriptions={},
    output_descriptions={
        "visualization": (
            "Report containing weighted and majority-vote error-rate plots "
            "and component-choice matrices."
        ),
    },
    name="Visualize block sPLS-DA (DIABLO) component tuning",
    description=(
        "Creates a report of weighted and majority-vote component-tuning "
        "diagnostics for block sPLS-DA (DIABLO)."
    ),
    citations=[
        citations["rohart2017mixomics"],
    ],
)

plugin.pipelines.register_function(
    function=tune_components_block_splsda,
    examples={"nutrimouse": tune_components_block_splsda_nutrimouse},
    inputs={
        "tables": Collection[FeatureTable[Unconstrained]],
        "design_matrix": AssociationMatrix,
    },
    parameters=component_tuning_parameters,
    outputs=[
        ("tune_components", PLSComponentSelection),
        ("visualization", Visualization),
    ],
    input_descriptions=component_tuning_input_descriptions,
    parameter_descriptions=component_tuning_parameter_descriptions,
    output_descriptions={
        "tune_components": (
            "sPLS-DA weighted- and majority-vote component-tuning metrics."
        ),
        "visualization": (
            "Report containing weighted and majority-vote error-rate plots "
            "and component-choice matrices."
        ),
    },
    name="Tune block sPLS-DA (DIABLO) components",
    description=(
        "Tunes the number of components for a block sPLS-DA (DIABLO) model with the "
        "mixOmics package. The pipeline fits a dense model across component "
        "counts, uses cross-validation to calculate weighted- and "
        "majority-vote classification error rates, and creates visualizations "
        "of the component-tuning diagnostics. For questions about the "
        "implementation or parameters, consult the mixOmics documentation: "
        "https://mixomics.org/methods/diablo/"
    ),
    citations=[
        citations["rohart2017mixomics"],
    ],
)

plugin.methods.register_function(
    function=_select_features_block_splsda,
    inputs={
        "tables": Collection[FeatureTable[Unconstrained]],
        "tuned_ncomp": PLSComponentSelection,
        "design_matrix": AssociationMatrix,
    },
    parameters=feature_selection_parameters,
    outputs=[("feature_selection", PLSFeatureSelection)],
    input_descriptions=feature_selection_input_descriptions,
    parameter_descriptions=feature_selection_parameter_descriptions,
    output_descriptions={
        "feature_selection": (
            "Cross-validated keepX error rates and selected feature counts for "
            "block sPLS-DA (DIABLO) feature selection."
        )
    },
    name="Internal block sPLS-DA (DIABLO) feature selection",
    description=(
        "Internal feature-selection action used by the public block sPLS-DA "
        "(DIABLO) feature-selection pipeline."
    ),
    citations=[citations["rohart2017mixomics"]],
)

plugin.pipelines.register_function(
    function=_select_features_block_splsda_visualiser,
    inputs={"feature_selection": PLSFeatureSelection},
    parameters={},
    outputs=[("visualization", Visualization)],
    input_descriptions={
        "feature_selection": (
            "Cross-validated keepX error rates and selected feature counts "
            "for block sPLS-DA (DIABLO) feature selection."
        )
    },
    parameter_descriptions={},
    output_descriptions={
        "visualization": (
            "Tabulated feature-selection error rates and selected feature "
            "counts and, for exactly two blocks, one mean-error heatmap per "
            "component."
        )
    },
    name="Visualize block sPLS-DA (DIABLO) feature selection",
    description=(
        "Creates tables of block sPLS-DA (DIABLO) feature-selection error "
        "rates and selected feature counts and adds per-component heatmaps "
        "when exactly two input blocks were tuned."
    ),
    citations=[citations["rohart2017mixomics"]],
)

plugin.pipelines.register_function(
    function=select_features_block_splsda,
    inputs={
        "tables": Collection[FeatureTable[Unconstrained]],
        "tuned_ncomp": PLSComponentSelection,
        "design_matrix": AssociationMatrix,
    },
    parameters=feature_selection_parameters,
    outputs=[
        ("feature_selection", PLSFeatureSelection),
        ("visualization", Visualization),
    ],
    input_descriptions=feature_selection_input_descriptions,
    parameter_descriptions=feature_selection_parameter_descriptions,
    output_descriptions={
        "feature_selection": (
            "Cross-validated keepX error rates and selected feature counts for "
            "block sPLS-DA (DIABLO) feature selection."
        ),
        "visualization": (
            "Tabulated feature-selection error rates and selected feature "
            "counts and, for exactly two blocks, one mean-error heatmap per "
            "component."
        ),
    },
    name="Select features with block sPLS-DA (DIABLO)",
    examples={"nutrimouse": select_features_block_splsda_nutrimouse},
    description=(
        "Selects feature counts for a block sPLS-DA (DIABLO) model using the "
        "mixOmics function tune.block.splsda. Aligns input blocks and the "
        "response and creates diagnostic visualizations. Reported error rates "
        "use weighted voting when weighted is enabled and majority voting "
        "otherwise. For questions about the implementation or parameters, consult "
        "the mixOmics documentation: https://mixomics.org/methods/diablo/"
    ),
    citations=[citations["rohart2017mixomics"]],
)

fit_block_splsda_parameters = {
    **component_tuning_parameters,
    "ncomp": Int % Range(1, None),
    "keepx": Collection[Str],
    "distance": Str % Choices("max.dist", "centroids.dist", "mahalanobis.dist"),
    "measure": Str % Choices("overall", "BER"),
    "weighted": Bool,
}
fit_block_splsda_parameter_descriptions = {
    **component_tuning_parameter_descriptions,
    "ncomp": "Manual component count. Provide this value or tuned-components.",
    "keepx": (
        "One comma-separated feature-count string per named input block. "
        "Each string must provide one count per fitted component, in component "
        "order. Provide keepx or feature-selection."
    ),
    "distance": (
        "Prediction-distance column used only to resolve ncomp from "
        "tuned-components. Has no effect when ncomp is supplied manually. "
        "Performance evaluation always uses all prediction distances."
    ),
    "measure": (
        "Error-measure row used only to resolve ncomp from tuned-components: "
        "overall error rate or balanced error rate (BER). Has no effect when "
        "ncomp is supplied manually. Does not restrict the reported error measures."
    ),
    "weighted": (
        "Whether to use the weighted-vote component-choice matrix to resolve "
        "ncomp from tuned-components. Disable to use the majority-vote matrix. "
        "Has no effect when ncomp is supplied manually. Performance evaluation "
        "always reports both voting schemes."
    ),
}

plugin.methods.register_function(
    function=_fit_block_splsda,
    inputs={
        "tables": Collection[FeatureTable[Unconstrained]],
        "design_matrix": AssociationMatrix,
        "tuned_components": PLSComponentSelection,
        "feature_selection": PLSFeatureSelection,
    },
    parameters=fit_block_splsda_parameters,
    outputs=[("pls_results", PLSFit)],
    input_descriptions={
        **component_tuning_input_descriptions,
        "tables": (
            "Named feature tables used as DIABLO blocks. The tables and response "
            "are aligned to shared sample IDs before fitting."
        ),
        "tuned_components": "Optional artifact used to determine ncomp.",
        "feature_selection": "Optional artifact supplying selected keepX values.",
    },
    parameter_descriptions=fit_block_splsda_parameter_descriptions,
    output_descriptions={"pls_results": "Final DIABLO block sPLS-DA output tables."},
    name="Fit DIABLO block sparse PLS-DA",
    description=(
        "Fits a mixOmics block.splsda model, also known as DIABLO, from "
        "supplied or previously selected components and retained feature counts."
    ),
    citations=[citations["rohart2017mixomics"]],
)

plugin.pipelines.register_function(
    function=_fit_block_splsda_visualiser,
    inputs={"pls_results": PLSFit},
    parameters={"y": MetadataColumn[Categorical]},
    outputs=[("visualization", Visualization)],
    input_descriptions={"pls_results": "Fitted DIABLO output tables."},
    parameter_descriptions={"y": "Target classes used to color sample scores."},
    output_descriptions={
        "visualization": "Sample-score and feature-correlation plots."
    },
    name="Visualize fitted DIABLO block sparse PLS-DA",
    description="Plots sample scores and selected feature-component correlations.",
)

plugin.pipelines.register_function(
    function=fit_block_splsda,
    inputs={
        "tables": Collection[FeatureTable[Unconstrained]],
        "design_matrix": AssociationMatrix,
        "tuned_components": PLSComponentSelection,
        "feature_selection": PLSFeatureSelection,
    },
    parameters=fit_block_splsda_parameters,
    outputs=[("pls_results", PLSFit), ("visualization", Visualization)],
    input_descriptions={
        **component_tuning_input_descriptions,
        "tables": (
            "Named feature tables used as DIABLO blocks. The tables and response "
            "are aligned to shared sample IDs before fitting."
        ),
        "tuned_components": "Optional artifact used to determine ncomp.",
        "feature_selection": "Optional artifact supplying selected keepX values.",
    },
    parameter_descriptions=fit_block_splsda_parameter_descriptions,
    output_descriptions={
        "pls_results": "Final DIABLO block sPLS-DA output tables.",
        "visualization": "Sample-score and feature-correlation plots.",
    },
    name="Fit DIABLO block sparse PLS-DA",
    description=(
        "Fits DIABLO and creates interactive sample-score and selected "
        "feature-correlation plots corresponding to plotIndiv() and plotVar()."
    ),
    citations=[citations["rohart2017mixomics"]],
    examples={"nutrimouse": fit_block_splsda_nutrimouse},
)

plugin.register_formats(
    PLSFitDirFmt,
    PLSComponentSelectionDirFmt,
    AssociationMatrixDirFmt,
    PLSFeatureSelectionDirFmt,
)
plugin.register_semantic_types(
    PLSFit,
    PLSComponentSelection,
    AssociationMatrix,
    PLSFeatureSelection,
)
plugin.register_artifact_class(
    PLSComponentSelection,
    directory_format=PLSComponentSelectionDirFmt,
    description="Represents PLS component tuning results produced by mixOmics.",
)
plugin.register_artifact_class(
    AssociationMatrix,
    directory_format=AssociationMatrixDirFmt,
    description="Represents a matrix that denotes the association between multiple "
    "omics feature tables.",
)

plugin.register_artifact_class(
    PLSFeatureSelection,
    directory_format=PLSFeatureSelectionDirFmt,
    description="Represents PLS feature-selection results produced by mixOmics.",
)

plugin.register_artifact_class(
    PLSFit,
    directory_format=PLSFitDirFmt,
    description="Represents fitted PLS model result tables produced by mixOmics.",
)
