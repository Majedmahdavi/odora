"""Scent-Matrix Synthesis — mathematical engine reference implementation.

Faithful, complete implementation of ``docs/01_ARCHITECTURE.md``:
spaces, matrices, operators, spectral decompositions and composition rules
for the data-driven fragrance personalization platform.

Section references in docstrings (e.g. "§7.3") point at the architecture
document.  Every block of ``F_total`` is its own class (Code-Lead modularity
requirement, §12.5), every numeric example of the document is reproduced in
the test-suite.
"""

from .spaces import FeatureSpace, minmax_normalize, denormalize
from .feature_matrix import FeatureMatrix
from .scoring import score, cosine_similarity, euclidean_distance, rank
from .projection import orthogonal_projection_matrix, project_user
from .spectral import SpectralEngine, matrix_completion
from .cross_modal import CrossModalMap, SensoryEmbedding, MetabolicEmbedding
from .integration import DirectSumSpace, vector_summation, feature_concatenation
from .temperature import TemperatureOperator, ExponentialEvaporation
from .context import (
    ContextVector,
    PhysicalOperator,
    PsychologicalMask,
    NullSpaceProjector,
    synthesis_equation,
)
from .conditional import ConditionalTraumaTable, choose_conditional_model
from .coupling import CouplingMap, PhysicalBlock, PsychologicalBlock, GeneticBlock, FTotal
from .tensor_layer import ContextTensor
from .chembio import Formulation, BiologicalState, AffinityMatrix, HormoneBridge
from .robustness import ridge_regularize, clip_outliers, Normalizer
from .genetics import GeneticConstraint
from .psychometrics import likert_mean, semantic_differential, qualitative_matrix
from .manifold import ChemPsychTranslator, paired_manifold_embedding
from .cost import WeightedEuclideanCost
from .calibration import GradientDescentCalibrator
from .interpret import explain_score
from .pipeline import OperatorChain, PipelineResult
from . import data_io
from .unification import BilinearUnification, readout_solvability, ambiguity_dimension
from .perceptual_basis import PerceptualBasis, VirtualCatalog, required_molecules
from .linearity import (
    REFUTATION_MAP, cone_classification, enantiomer_misfit_bound,
    factorial_power, factorial_additivity_test, projective_residual_test,
)

__version__ = "1.0.0"
