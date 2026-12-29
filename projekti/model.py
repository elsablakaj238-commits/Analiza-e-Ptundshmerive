"""Machine Learning: trajnon dy modele dhe e zgjedh me te sakten."""
import numpy as np
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

FEATURES = ["country", "total_area", "rooms"]


def build(model):
    prepare = ColumnTransformer([
        ("country", OneHotEncoder(handle_unknown="ignore"), ["country"]),
        ("numbers", SimpleImputer(strategy="median"), ["total_area", "rooms"]),
    ])
    steps = Pipeline([("prepare", prepare), ("model", model)])
    # cmimet ndryshojne shume, prandaj modeli meson logaritmin e tyre
    return TransformedTargetRegressor(steps, func=np.log, inverse_func=np.exp)


def train(data):
    """80% per mesim, 20% per testim. Kthen modelin me te mire dhe rezultatet."""
    x_train, x_test, y_train, y_test = train_test_split(
        data[FEATURES], data["price"], test_size=0.2, random_state=42)
    models = {
        "Regresion linear": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=200, min_samples_leaf=3, random_state=42),
    }
    results, fitted = {}, {}
    for name, model in models.items():
        fitted[name] = build(model).fit(x_train, y_train)
        guess = fitted[name].predict(x_test)
        results[name] = {
            "Gabimi mesatar (USD)": round(mean_absolute_error(y_test, guess)),
            "Gabimi median (%)": round(float(np.median(abs(guess - y_test) / y_test)) * 100, 1),
        }
    best = min(results, key=lambda n: results[n]["Gabimi median (%)"])
    return fitted[best], best, results
