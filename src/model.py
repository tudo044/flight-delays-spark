import numpy as np
import pandas as pd
from pyspark.sql import functions as F
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder

SEED = 42
FOLDS = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
TARGET = "is_late"
CATEGORIES = ["carrier", "dep_hour", "weekday"]
AIRPORTS = ["origin", "dest"]
NUMBERS = ["distance", "departures_same_hour"]
FEATURES = CATEGORIES + AIRPORTS + NUMBERS

LAST_TRAIN_MONTH = 9
VALIDATION_MONTH = 10


def sample_months(flights, condition, fraction):
    return (
        flights.where(condition & F.col("arr_delay").isNotNull())
        .sample(fraction=fraction, seed=SEED)
        .select(*FEATURES, TARGET)
        .toPandas()
    )


def split_by_time(flights):
    month = F.col("month")
    train = sample_months(flights, month <= LAST_TRAIN_MONTH, 0.15)
    validation = sample_months(flights, month == VALIDATION_MONTH, 0.5)
    test = sample_months(flights, month > VALIDATION_MONTH, 0.5)
    return train, validation, test


def build_model(classifier):
    preprocessing = ColumnTransformer(
        [
            ("categories", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORIES),
            ("airports", TargetEncoder(target_type="binary", cv=FOLDS), AIRPORTS),
            ("numbers", StandardScaler(), NUMBERS),
        ]
    )
    return make_pipeline(preprocessing, classifier)


def train_models(train):
    models = {
        "Logistic regression": build_model(LogisticRegression(max_iter=1000)),
        "Gradient boosting": build_model(
            HistGradientBoostingClassifier(learning_rate=0.1, max_iter=300, random_state=SEED)
        ),
    }
    for model in models.values():
        model.fit(train[FEATURES], train[TARGET])
    return models


def predict(model, data):
    return model.predict_proba(data[FEATURES])[:, 1]


def best_threshold(actual, scores):
    precision, recall, thresholds = precision_recall_curve(actual, scores)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-9)
    return thresholds[f1[:-1].argmax()]


def late_share_by_decile(actual, scores):
    ranked = pd.DataFrame({"late": actual, "score": scores})
    ranked["decile"] = pd.qcut(ranked["score"].rank(method="first"), 10, labels=range(1, 11))
    return ranked.groupby("decile", observed=True)["late"].mean()


def evaluate(models, validation, test):
    rows = []
    for name, model in models.items():
        threshold = best_threshold(validation[TARGET], predict(model, validation))
        scores = predict(model, test)
        flagged = scores >= threshold
        rows.append(
            {
                "model": name,
                "roc_auc": roc_auc_score(test[TARGET], scores),
                "average_precision": average_precision_score(test[TARGET], scores),
                "threshold": threshold,
                "precision": precision_score(test[TARGET], flagged),
                "recall": recall_score(test[TARGET], flagged),
                "flagged_share": flagged.mean(),
                "top_decile_late_share": late_share_by_decile(test[TARGET], scores).iloc[-1],
            }
        )
    return pd.DataFrame(rows).set_index("model")


def feature_importance(model, test):
    sample = test.sample(50_000, random_state=SEED)
    result = permutation_importance(
        model, sample[FEATURES], sample[TARGET], scoring="roc_auc", n_repeats=3, random_state=SEED
    )
    return pd.Series(result.importances_mean, index=FEATURES).sort_values()
