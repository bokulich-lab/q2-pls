# q2-pls

q2-pls is a Rachis plugin for multi-omics analysis with [mixOmics](https://mixomics.org/).
It provides three pipelines for [DIABLO block sparse PLS-DA](https://mixomics.org/methods/diablo/):

- `tune-components-block-splsda` tunes the number of components by cross-validation.
- `select-features-block-splsda` tunes the number of selected features per block and component.
- `fit-block-splsda` fits the final model and visualizes sample scores and feature correlations.
