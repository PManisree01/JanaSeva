"""Baseline training script for the English synthetic department-classification dataset."""
from pathlib import Path
import joblib
import pandas as pd
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

csv_path = Path("data/synthetic_grievances.csv")
if not csv_path.exists():
    raise SystemExit("Run: python data/generate_dataset.py")
df = pd.read_csv(csv_path)
X_train, X_test, y_train, y_test = train_test_split(
    df.text, df.department, test_size=0.3, random_state=42, stratify=df.department
)
model = Pipeline([
    ("tfidf", TfidfVectorizer(ngram_range=(1,2), min_df=1)),
    ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))
])
model.fit(X_train, y_train)
print(classification_report(y_test, model.predict(X_test), zero_division=0))
Path("models").mkdir(exist_ok=True)
joblib.dump(model, "models/department_baseline.joblib")
print("Saved models/department_baseline.joblib")
print("Caution: tiny synthetic dataset; metrics are illustrative only.")
