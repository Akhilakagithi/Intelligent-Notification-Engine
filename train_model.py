import pandas as pd
import numpy as np
from sklearn.linear_model import LogisticRegression
import joblib

# Generate synthetic training data
np.random.seed(42)

data_size = 1000

data = pd.DataFrame({
    "notifications_last_hour": np.random.randint(0, 10, data_size),
    "is_promotion": np.random.randint(0, 2, data_size),
    "priority_high": np.random.randint(0, 2, data_size)
})

# Engagement logic (fake but realistic pattern)
data["engaged"] = (
    0.6 * (1 - data["notifications_last_hour"] / 10)
    + 0.3 * data["priority_high"]
    - 0.2 * data["is_promotion"]
    + np.random.normal(0, 0.05, data_size)
)

data["engaged"] = (data["engaged"] > 0.5).astype(int)

# Train model
X = data[["notifications_last_hour", "is_promotion", "priority_high"]]
y = data["engaged"]

model = LogisticRegression()
model.fit(X, y)

# Save model
joblib.dump(model, "model.pkl")

print("Model trained and saved as model.pkl")