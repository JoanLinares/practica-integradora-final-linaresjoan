from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.preprocessing import LabelEncoder


class LabelEncodedClassifier(BaseEstimator, ClassifierMixin):
    def __init__(self, estimator: ClassifierMixin):
        self.estimator = estimator

    def fit(self, x: np.ndarray, y: np.ndarray, sample_weight: np.ndarray | None = None):
        self.label_encoder_ = LabelEncoder()
        encoded_y = self.label_encoder_.fit_transform(y)
        self.estimator_ = clone(self.estimator)
        if sample_weight is None:
            self.estimator_.fit(x, encoded_y)
        else:
            self.estimator_.fit(x, encoded_y, sample_weight=sample_weight)
        self.classes_ = self.label_encoder_.classes_
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        encoded_predictions = self.estimator_.predict(x).astype(int)
        return self.label_encoder_.inverse_transform(encoded_predictions)

    def predict_proba(self, x: np.ndarray) -> np.ndarray:
        return self.estimator_.predict_proba(x)
