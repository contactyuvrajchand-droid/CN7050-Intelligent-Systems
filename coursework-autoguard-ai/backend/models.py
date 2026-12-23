from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT / "data" / "autoguard_synthetic_dataset.csv"
FEATURES = ["engine_temperature", "oil_pressure", "rpm", "vibration", "coolant_temperature", "battery_voltage"]
FAULTS = ["Normal", "Overheating", "Low oil pressure", "Engine misfire", "Cooling system fault"]

def load_training_data():
    df = pd.read_csv(DATASET_PATH)
    required = FEATURES + ["fault_label"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing columns: {missing}")
    if df[required].isnull().any().any():
        raise ValueError("Dataset contains missing values")
    if df.duplicated(subset=required).any():
        raise ValueError("Dataset contains duplicate rows")
    if not set(df["fault_label"].unique()).issubset(set(FAULTS)):
        raise ValueError("Dataset contains unknown fault labels")
    X = df[FEATURES].to_numpy(dtype=float)
    y = df["fault_label"].map({name:i for i,name in enumerate(FAULTS)}).to_numpy()
    if not np.isfinite(X).all():
        raise ValueError("Dataset contains non-finite sensor values")
    return X, y

class ModelBundle:
    def __init__(self):
        self.classifier = RandomForestClassifier(n_estimators=180, max_depth=14, random_state=42, class_weight="balanced")
        self.anomaly = IsolationForest(contamination=0.08, random_state=42)
        self.scaler = StandardScaler()
        self.accuracy = None
        self.dataset_rows = 0

    def train(self):
        X, y = load_training_data()
        self.dataset_rows = len(X)
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
        self.scaler.fit(X_train)
        self.classifier.fit(X_train, y_train)
        self.anomaly.fit(self.scaler.transform(X_train))
        self.accuracy = accuracy_score(y_test, self.classifier.predict(X_test))
        return self.accuracy

    def predict(self, values):
        x = np.asarray(values, dtype=float).reshape(1, -1)
        pred = int(self.classifier.predict(x)[0])
        probs = self.classifier.predict_proba(x)[0]
        anomaly = int(self.anomaly.predict(self.scaler.transform(x))[0] == -1)
        return FAULTS[pred], float(probs[pred]), anomaly
