from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
from src.features import CATEGORICAL, NUMERIC, WeatherFeatures

# skops (formato con el que MLflow 3 guarda sklearn) pide declarar estos tipos para cargar el modelo
SKOPS_TRUSTED_TYPES = [
    "numpy.dtype",
    "src.features.WeatherFeatures",
    "sklearn.tree._tree.Tree",
    "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
    "sklearn.neural_network._stochastic_optimizers.AdamOptimizer",
]


def build_preprocessor():
    # add_indicator porque varias estaciones no tienen sensor de sol/evaporación/nubes
    numeric = Pipeline([
        ("impute", SimpleImputer(strategy="median", add_indicator=True)),
        ("scale", StandardScaler()),
    ])
    categorical = Pipeline([
        ("impute", SimpleImputer(strategy="constant", fill_value="missing")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ])
    return ColumnTransformer([("num", numeric, NUMERIC), ("cat", categorical, CATEGORICAL)])


def make_model(algorithm, params=None):
    params = dict(params or {})
    if algorithm == "logreg":
        return LogisticRegression(max_iter=2000, random_state=SEED, **params)
    if algorithm == "random_forest":
        return RandomForestClassifier(n_jobs=-1, random_state=SEED, **params)
    if algorithm == "hist_gb":
        return HistGradientBoostingClassifier(random_state=SEED, **params)
    if algorithm == "mlp":
        hidden = tuple(params.pop("hidden_layer_sizes", (64,)))
        return MLPClassifier(hidden_layer_sizes=hidden, early_stopping=True, max_iter=200, random_state=SEED, **params)
    raise ValueError(algorithm)


def build_pipeline(algorithm, params=None):
    return Pipeline([
        ("features", WeatherFeatures()),
        ("preprocess", build_preprocessor()),
        ("model", make_model(algorithm, params)),
    ])
