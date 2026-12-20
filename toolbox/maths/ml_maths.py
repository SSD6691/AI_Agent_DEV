"""
toolbox/maths/ml_maths.py

The mathematics of machine learning and AI, as small transparent
calculations (not a training library). Everything shows its formula.

    Neural-network building blocks
        activation_function   sigmoid, tanh, ReLU, leaky ReLU, ELU, GELU, softplus, swish (+ derivatives)
        softmax               softmax / log-softmax with temperature
        loss_function         MSE, MAE, RMSE, Huber, binary / categorical cross-entropy, hinge (+ gradient)
        attention             scaled dot-product attention softmax(QKᵀ/√d)·V
    Calculus and optimisation
        numeric_gradient      finite-difference gradient checked against the exact gradient
        optimiser_step        one update of SGD / momentum / RMSProp / Adam (with state)
        compare_optimisers    run SGD, momentum, RMSProp and Adam on the same function
    Linear algebra and statistics for data
        similarity_measures   cosine similarity, Euclidean / Manhattan / Chebyshev distance, dot product
        covariance_matrix     covariance and correlation matrices of data columns
        normalise_data        min-max, z-score, robust and L2 scaling
        pca                   principal component analysis (explained variance, projections)
    Models and evaluation
        logistic_regression   fitted by Newton's method (IRLS), with probabilities and accuracy
        k_means               Lloyd's clustering algorithm (k-means++ start)
        classification_metrics confusion matrix, accuracy, precision, recall, F1, MCC
        roc_auc               ROC curve points, area under the curve, best threshold

Data tables are lists of rows (samples), each a list of numbers (features).

Every public function is registered with @operation. All functions return
JSON-friendly values and raise ToolboxError on bad input.
"""

import math
import random

from ..errors import ToolboxError
from ._core import clean, integer, number, number_list, operation, parse_expression, sympy, text, time_limited


MAX_ROWS = 100_000
MAX_FEATURES = 1000


def _np():
    """
    Import NumPy only when needed.

    Inputs:
        None.

    Returns:
        module: numpy.
    """
    try:
        import numpy
    except ImportError:
        raise ToolboxError("This operation needs NumPy. Install it with: pip install numpy")
    return numpy


def _round(values, digits=10):
    """
    Turn a NumPy array or number into tidy JSON-friendly Python values.

    Inputs:
        values (numpy.ndarray | float): The values.
        digits (int):                   Decimal places kept.

    Returns:
        float | list: Rounded values.
    """
    np = _np()
    array = np.asarray(values, dtype=float)
    if array.ndim == 0:
        return clean(round(float(array), digits))
    return [_round(v, digits) for v in array]


def _table(data, name="data", min_rows=1):
    """
    Check a data table (list of rows of numbers) and return a NumPy array.

    Inputs:
        data (list[list[float]] | list[float]): Rows; a flat list is one column.
        name (str):                             Name for error messages.
        min_rows (int):                         Fewest rows allowed.

    Returns:
        numpy.ndarray: 2-D array (rows × features).
    """
    np = _np()
    if not isinstance(data, (list, tuple)) or not min_rows <= len(data) <= MAX_ROWS:
        raise ToolboxError(f"'{name}' must be a list of {min_rows} to {MAX_ROWS:,} rows.")
    if all(isinstance(r, (int, float)) and not isinstance(r, bool) for r in data):
        data = [[r] for r in data]
    width = len(data[0]) if isinstance(data[0], (list, tuple)) else 0
    if not 1 <= width <= MAX_FEATURES:
        raise ToolboxError(f"Each row of '{name}' must be a list of 1 to {MAX_FEATURES} numbers.")
    for i, row in enumerate(data):
        if not isinstance(row, (list, tuple)) or len(row) != width:
            raise ToolboxError(f"Row {i + 1} of '{name}' must have {width} numbers.")
        number_list(list(row), f"{name}[{i}]", width, width)
    return np.array(data, dtype=float)


def _vector(values, name, minimum=1):
    """
    Check a list of numbers and return a NumPy vector.

    Inputs:
        values (list[float]): The numbers.
        name (str):           Name for error messages.
        minimum (int):        Fewest values.

    Returns:
        numpy.ndarray: 1-D array.
    """
    return _np().array(number_list(values, name, minimum, 1_000_000), dtype=float)


# ---------------------------------------------------------------------------
# Neural-network building blocks
# ---------------------------------------------------------------------------

_ACTIVATIONS = {
    "sigmoid": "σ(x) = 1/(1 + e^(-x));  σ' = σ(1 - σ)",
    "tanh": "tanh(x);  tanh' = 1 - tanh²",
    "relu": "max(0, x);  derivative 1 for x > 0, else 0",
    "leaky_relu": "x if x > 0 else αx;  derivative 1 or α",
    "elu": "x if x > 0 else α(e^x - 1);  derivative 1 or αe^x",
    "gelu": "x·Φ(x) (Φ = standard normal CDF)",
    "softplus": "ln(1 + e^x);  derivative σ(x)",
    "swish": "x·σ(x) (also called SiLU);  derivative σ + xσ(1 - σ)",
    "linear": "x;  derivative 1",
}


@operation("ml", "Neural networks: activations", "activation_function('sigmoid', [-2, 0, 2])")
def activation_function(name, values, alpha=0.01):
    """
    Apply an activation function (and its derivative) element by element.

    Inputs:
        name (str):          sigmoid, tanh, relu, leaky_relu, elu, gelu, softplus, swish or linear.
        values (list[float]): Inputs x.
        alpha (float):       Slope/scale for leaky_relu (default 0.01) and elu (use 1.0 for ELU).

    Returns:
        dict: {"outputs", "derivatives", "formula"}
    """
    np = _np()
    key = text(name, "name").lower().replace("-", "_").replace(" ", "_")
    key = {"silu": "swish", "logistic": "sigmoid", "identity": "linear"}.get(key, key)
    if key not in _ACTIVATIONS:
        raise ToolboxError(f"Unknown activation. Choose from: {', '.join(_ACTIVATIONS)}.")
    number(alpha, "alpha")
    x = _vector(values, "values")
    sig = lambda z: np.where(z >= 0, 1 / (1 + np.exp(-np.abs(z))), np.exp(-np.abs(z)) / (1 + np.exp(-np.abs(z))))
    if key == "sigmoid":
        y = sig(x)
        d = y * (1 - y)
    elif key == "tanh":
        y = np.tanh(x)
        d = 1 - y ** 2
    elif key == "relu":
        y, d = np.maximum(0, x), (x > 0).astype(float)
    elif key == "leaky_relu":
        y, d = np.where(x > 0, x, alpha * x), np.where(x > 0, 1.0, alpha)
    elif key == "elu":
        y = np.where(x > 0, x, alpha * (np.exp(np.minimum(x, 0)) - 1))
        d = np.where(x > 0, 1.0, alpha * np.exp(np.minimum(x, 0)))
    elif key == "gelu":
        erf = np.vectorize(math.erf)
        phi = 0.5 * (1 + erf(x / math.sqrt(2)))
        y = x * phi
        d = phi + x * np.exp(-x ** 2 / 2) / math.sqrt(2 * math.pi)
    elif key == "softplus":
        y = np.logaddexp(0, x)
        d = sig(x)
    elif key == "swish":
        s = sig(x)
        y, d = x * s, s + x * s * (1 - s)
    else:
        y, d = x.copy(), np.ones_like(x)
    return {"activation": key, "formula": _ACTIVATIONS[key], "inputs": _round(x), "outputs": _round(y),
            "derivatives": _round(d)}


@operation("ml", "Neural networks: softmax", "softmax([2.0, 1.0, 0.1])")
def softmax(values, temperature=1.0):
    """
    Softmax turns scores (logits) into probabilities:
        softmax(z)_i = e^(z_i/T) / Σ_j e^(z_j/T)
    computed stably by subtracting the largest score first. A lower
    temperature T makes the distribution sharper; a higher one flatter.

    Inputs:
        values (list[float]): The scores z.
        temperature (float):  T > 0. Default 1.

    Returns:
        dict: {"probabilities", "log_probabilities", "predicted_index", "entropy_bits"}
    """
    np = _np()
    z = _vector(values, "values")
    if number(temperature, "temperature") <= 0:
        raise ToolboxError("'temperature' must be greater than zero.")
    scaled = z / temperature
    shifted = scaled - scaled.max()
    log_p = shifted - np.log(np.exp(shifted).sum())
    p = np.exp(log_p)
    entropy = float(-(p[p > 0] * np.log2(p[p > 0])).sum())
    return {"probabilities": _round(p), "log_probabilities": _round(log_p), "sum": clean(float(p.sum())),
            "predicted_index": int(np.argmax(p)), "entropy_bits": clean(entropy), "temperature": temperature}


@operation("ml", "Neural networks: loss functions", "loss_function('binary_cross_entropy', [1, 0, 1], [0.9, 0.2, 0.6])")
def loss_function(name, y_true, y_pred, delta=1.0):
    """
    Loss (error) functions used to train models, with the gradient of the
    mean loss with respect to each prediction.

        mse   mean (y - ŷ)²           mae   mean |y - ŷ|          rmse  √mse
        huber quadratic for |y - ŷ| ≤ δ, linear beyond
        binary_cross_entropy       -mean[y ln p + (1 - y) ln(1 - p)]   (p = predicted probability)
        categorical_cross_entropy  -mean Σ y_k ln p_k   (rows of probabilities; y as one-hot rows or class indices)
        hinge                      mean max(0, 1 - y·ŷ)   (labels y = ±1)

    Inputs:
        name (str):      The loss.
        y_true (list):   True values / labels.
        y_pred (list):   Predictions (probabilities for cross-entropy).
        delta (float):   δ for the Huber loss. Default 1.

    Returns:
        dict: {"loss", "per_sample", "gradient" (of the mean loss w.r.t. y_pred)}
    """
    np = _np()
    key = text(name, "name").lower().replace("-", "_").replace(" ", "_")
    key = {"bce": "binary_cross_entropy", "log_loss": "binary_cross_entropy", "cross_entropy": "categorical_cross_entropy",
           "cce": "categorical_cross_entropy"}.get(key, key)
    eps = 1e-12
    if key == "categorical_cross_entropy":
        P = _table(y_pred, "y_pred")
        if np.any(P < 0) or not np.allclose(P.sum(axis=1), 1, atol=1e-6):
            raise ToolboxError("Each row of 'y_pred' must be probabilities adding up to 1.")
        if isinstance(y_true, (list, tuple)) and y_true and all(isinstance(v, int) and not isinstance(v, bool)
                                                                 for v in y_true):
            if len(y_true) != len(P) or any(not 0 <= v < P.shape[1] for v in y_true):
                raise ToolboxError("Class indices in 'y_true' must match the rows and columns of 'y_pred'.")
            Y = np.eye(P.shape[1])[y_true]
        else:
            Y = _table(y_true, "y_true")
            if Y.shape != P.shape:
                raise ToolboxError("'y_true' and 'y_pred' must have the same shape.")
        per = -(Y * np.log(np.clip(P, eps, 1))).sum(axis=1)
        grad = -Y / np.clip(P, eps, 1) / len(P)
        return {"loss_name": key, "loss": _round(per.mean()), "per_sample": _round(per), "gradient": _round(grad)}
    y, p = _vector(y_true, "y_true"), _vector(y_pred, "y_pred")
    if len(y) != len(p):
        raise ToolboxError("'y_true' and 'y_pred' must have the same length.")
    n = len(y)
    r = p - y
    if key == "mse":
        per, grad = r ** 2, 2 * r / n
    elif key == "rmse":
        mse = float((r ** 2).mean())
        root = math.sqrt(mse)
        return {"loss_name": key, "loss": clean(root), "per_sample": _round(r ** 2),
                "gradient": _round(r / (n * root) if root else np.zeros(n))}
    elif key == "mae":
        per, grad = np.abs(r), np.sign(r) / n
    elif key == "huber":
        if number(delta, "delta") <= 0:
            raise ToolboxError("'delta' must be greater than zero.")
        small = np.abs(r) <= delta
        per = np.where(small, 0.5 * r ** 2, delta * (np.abs(r) - 0.5 * delta))
        grad = np.where(small, r, delta * np.sign(r)) / n
    elif key == "binary_cross_entropy":
        if np.any((y != 0) & (y != 1)) or np.any((p < 0) | (p > 1)):
            raise ToolboxError("Labels must be 0 or 1 and predictions probabilities between 0 and 1.")
        q = np.clip(p, eps, 1 - eps)
        per = -(y * np.log(q) + (1 - y) * np.log(1 - q))
        grad = (q - y) / (q * (1 - q)) / n
    elif key == "hinge":
        if np.any((y != 1) & (y != -1)):
            raise ToolboxError("Hinge loss labels must be +1 or -1.")
        per = np.maximum(0, 1 - y * p)
        grad = np.where(per > 0, -y, 0) / n
    else:
        raise ToolboxError("Unknown loss. Choose mse, mae, rmse, huber, binary_cross_entropy, "
                           "categorical_cross_entropy or hinge.")
    return {"loss_name": key, "loss": _round(per.mean()), "per_sample": _round(per), "gradient": _round(grad)}


@operation("ml", "Neural networks: attention", "attention([[1, 0], [0, 1]], [[1, 0], [0, 1]], [[1, 2], [3, 4]])")
def attention(queries, keys, values, mask=None):
    """
    Scaled dot-product attention (the core of transformers):
        Attention(Q, K, V) = softmax(Q·Kᵀ / √d_k) · V
    Each query row gets a weighted average of the value rows; the weights
    say how strongly it "attends" to each key.

    Inputs:
        queries (list[list[float]]): Q, one row per query (n × d_k).
        keys (list[list[float]]):    K, one row per key (m × d_k).
        values (list[list[float]]):  V, one row per key (m × d_v).
        mask (list[list[0/1]] | None): Optional n × m mask; 0 blocks attention (e.g. causal masks).

    Returns:
        dict: {"scores" (scaled), "weights" (rows sum to 1), "output" (n × d_v)}
    """
    np = _np()
    Q, K, V = _table(queries, "queries"), _table(keys, "keys"), _table(values, "values")
    if Q.shape[1] != K.shape[1]:
        raise ToolboxError("Queries and keys must have the same width d_k.")
    if K.shape[0] != V.shape[0]:
        raise ToolboxError("Keys and values must have the same number of rows.")
    scores = Q @ K.T / math.sqrt(Q.shape[1])
    if mask is not None:
        M = _table(mask, "mask")
        if M.shape != scores.shape:
            raise ToolboxError(f"'mask' must be {scores.shape[0]} × {scores.shape[1]}.")
        if np.any(M.sum(axis=1) == 0):
            raise ToolboxError("Every query must be allowed to attend to at least one key.")
        scores = np.where(M > 0, scores, -np.inf)
    shifted = scores - scores.max(axis=1, keepdims=True)
    weights = np.exp(shifted)
    weights /= weights.sum(axis=1, keepdims=True)
    output = weights @ V
    shown_scores = np.where(np.isfinite(scores), scores, np.nan)
    return {"scores": [[None if math.isnan(v) else clean(round(float(v), 10)) for v in row] for row in shown_scores],
            "weights": _round(weights), "output": _round(output), "d_k": int(Q.shape[1])}


# ---------------------------------------------------------------------------
# Calculus and optimisation
# ---------------------------------------------------------------------------

@operation("ml", "Optimisation: gradients", "numeric_gradient('x^2*y + sin(y)', [1, 2])")
@time_limited(20)
def numeric_gradient(expression, point, h=1e-5, variables=None):
    """
    Gradient checking: approximate ∇f by central differences
        ∂f/∂x_i ≈ (f(x + h·e_i) - f(x - h·e_i)) / (2h)
    and compare with the exact gradient (how ML engineers test backpropagation).

    Inputs:
        expression (str):        f, e.g. "x^2*y + sin(y)".
        point (list[float]):     Where to evaluate (one value per variable).
        h (float):               Step size (> 0). Default 1e-5.
        variables (list | None): Variable order (default: alphabetical).

    Returns:
        dict: {"numeric_gradient", "exact_gradient", "relative_error", "check_passed"}
    """
    sp = sympy()
    f = parse_expression(expression)
    if variables is None:
        xs = sorted(f.free_symbols, key=lambda s: s.name)
    else:
        if not isinstance(variables, (list, tuple)):
            raise ToolboxError("'variables' must be a list of names.")
        xs = [sp.Symbol(text(v, "variable")) for v in variables]
    if not xs or len(xs) > 50:
        raise ToolboxError("The function needs 1 to 50 variables.")
    p = number_list(point, "point", len(xs), len(xs))
    if number(h, "h") <= 0:
        raise ToolboxError("'h' must be greater than zero.")
    fn = sp.lambdify([xs], f, modules=["math"])
    exact_fns = [sp.lambdify([xs], sp.diff(f, x), modules=["math"]) for x in xs]
    numeric = []
    for i in range(len(xs)):
        up, down = list(p), list(p)
        up[i] += h
        down[i] -= h
        numeric.append((float(fn(up)) - float(fn(down))) / (2 * h))
    exact = [float(g(p)) for g in exact_fns]
    diff = math.sqrt(sum((a - b) ** 2 for a, b in zip(numeric, exact)))
    scale = math.sqrt(sum(a * a for a in numeric)) + math.sqrt(sum(b * b for b in exact))
    rel = diff / scale if scale else 0.0
    return {"variables": [x.name for x in xs], "point": p, "numeric_gradient": [clean(round(v, 10)) for v in numeric],
            "exact_gradient": [clean(round(v, 12)) for v in exact], "relative_error": float(f"{rel:.3e}"),
            "check_passed": rel < 1e-6}


def _update(optimiser, params, grads, state, lr, beta1, beta2, eps):
    """
    One optimiser update (shared by optimiser_step and compare_optimisers).

    Inputs:
        optimiser (str):     sgd, momentum, rmsprop or adam.
        params, grads (numpy.ndarray): Parameters and their gradients.
        state (dict):        {"m", "v", "t"} (modified in place).
        lr, beta1, beta2, eps (float): Hyper-parameters.

    Returns:
        numpy.ndarray: The new parameters.
    """
    np = _np()
    if optimiser == "sgd":
        return params - lr * grads
    if optimiser == "momentum":
        state["m"] = beta1 * state["m"] + grads
        return params - lr * state["m"]
    if optimiser == "rmsprop":
        state["v"] = beta2 * state["v"] + (1 - beta2) * grads ** 2
        return params - lr * grads / (np.sqrt(state["v"]) + eps)
    state["t"] += 1
    state["m"] = beta1 * state["m"] + (1 - beta1) * grads
    state["v"] = beta2 * state["v"] + (1 - beta2) * grads ** 2
    m_hat = state["m"] / (1 - beta1 ** state["t"])
    v_hat = state["v"] / (1 - beta2 ** state["t"])
    return params - lr * m_hat / (np.sqrt(v_hat) + eps)


def _optimiser_name(name):
    """
    Check an optimiser name.

    Inputs:
        name (str): The name.

    Returns:
        str: sgd, momentum, rmsprop or adam.
    """
    key = text(name, "optimiser").lower()
    if key not in ("sgd", "momentum", "rmsprop", "adam"):
        raise ToolboxError("'optimiser' must be sgd, momentum, rmsprop or adam.")
    return key


@operation("ml", "Optimisation: optimisers", "optimiser_step('adam', [1.0, -2.0], [0.5, -0.1])")
def optimiser_step(optimiser, params, gradients, state=None, learning_rate=0.001, beta1=0.9, beta2=0.999, eps=1e-8):
    """
    One parameter update of a deep-learning optimiser:
        sgd       θ ← θ - η·g
        momentum  m ← β₁m + g;  θ ← θ - η·m
        rmsprop   v ← β₂v + (1-β₂)g²;  θ ← θ - η·g/(√v + ε)
        adam      m ← β₁m + (1-β₁)g;  v ← β₂v + (1-β₂)g²;  bias-correct m̂, v̂;
                  θ ← θ - η·m̂/(√v̂ + ε)
    Pass the returned "state" into the next call to continue.

    Inputs:
        optimiser (str):       sgd, momentum, rmsprop or adam.
        params (list[float]):  Current parameters θ.
        gradients (list[float]): Gradients g (same length).
        state (dict | None):   {"m": [...], "v": [...], "t": int} from the previous step.
        learning_rate (float): η. Default 0.001.
        beta1, beta2 (float):  Decay rates. Defaults 0.9 and 0.999.
        eps (float):           Small constant. Default 1e-8.

    Returns:
        dict: {"new_params", "change", "state"}
    """
    np = _np()
    key = _optimiser_name(optimiser)
    theta, g = _vector(params, "params"), _vector(gradients, "gradients")
    if len(theta) != len(g):
        raise ToolboxError("'params' and 'gradients' must have the same length.")
    for value, name in ((learning_rate, "learning_rate"), (eps, "eps")):
        if number(value, name) <= 0:
            raise ToolboxError(f"'{name}' must be greater than zero.")
    for value, name in ((beta1, "beta1"), (beta2, "beta2")):
        if not 0 <= number(value, name) < 1:
            raise ToolboxError(f"'{name}' must be from 0 up to (not including) 1.")
    st = {"m": np.zeros_like(theta), "v": np.zeros_like(theta), "t": 0}
    if state:
        if not isinstance(state, dict):
            raise ToolboxError("'state' must be the dict returned by the previous step.")
        st["m"] = _vector(state.get("m", [0.0] * len(theta)), "state.m")
        st["v"] = _vector(state.get("v", [0.0] * len(theta)), "state.v")
        st["t"] = integer(state.get("t", 0), "state.t", 0)
        if len(st["m"]) != len(theta) or len(st["v"]) != len(theta):
            raise ToolboxError("The saved state does not match the number of parameters.")
    new = _update(key, theta, g, st, learning_rate, beta1, beta2, eps)
    return {"optimiser": key, "new_params": _round(new, 12), "change": _round(new - theta, 12),
            "state": {"m": _round(st["m"], 12), "v": _round(st["v"], 12), "t": st["t"]}}


@operation("ml", "Optimisation: optimisers", "compare_optimisers('x^2 + 10y^2', [3, 1], steps=100, learning_rate=0.05)")
@time_limited(30)
def compare_optimisers(expression, start, steps=100, learning_rate=0.01, optimisers=None):
    """
    Run several optimisers on the same function from the same start and
    compare how close each gets to a minimum.

    Inputs:
        expression (str):          f to minimise, e.g. "x^2 + 10y^2" (a narrow valley).
        start (list[float]):       Starting point (one value per variable, alphabetical order).
        steps (int):               Iterations for each optimiser (1 to 5000).
        learning_rate (float):     η shared by all. Default 0.01.
        optimisers (list | None):  Subset of ["sgd", "momentum", "rmsprop", "adam"].

    Returns:
        dict: {"results": {"adam": {"final_point", "final_value", "gradient_norm",
               "values_every_10_percent"}}, "best"}
    """
    sp = sympy()
    np = _np()
    f = parse_expression(expression)
    xs = sorted(f.free_symbols, key=lambda s: s.name)
    if not xs or len(xs) > 50:
        raise ToolboxError("The function needs 1 to 50 variables.")
    x0 = _vector(start, "start")
    if len(x0) != len(xs):
        raise ToolboxError(f"'start' must have {len(xs)} values ({', '.join(x.name for x in xs)}).")
    integer(steps, "steps", 1, 5000)
    if number(learning_rate, "learning_rate") <= 0:
        raise ToolboxError("'learning_rate' must be greater than zero.")
    names = [_optimiser_name(o) for o in (optimisers or ["sgd", "momentum", "rmsprop", "adam"])]
    fn = sp.lambdify([xs], f, modules=["math"])
    grad_fns = [sp.lambdify([xs], sp.diff(f, x), modules=["math"]) for x in xs]
    results = {}
    for name in names:
        theta = x0.copy()
        state = {"m": np.zeros_like(theta), "v": np.zeros_like(theta), "t": 0}
        history = []
        diverged = False
        for k in range(steps + 1):
            try:
                value = float(fn(list(theta)))
                g = np.array([float(gf(list(theta))) for gf in grad_fns])
            except (ValueError, ZeroDivisionError, OverflowError):
                diverged = True
                break
            if not math.isfinite(value) or abs(value) > 1e100 or not np.all(np.isfinite(g)):
                diverged = True
                break
            if k % max(1, steps // 10) == 0 or k == steps:
                history.append({"step": k, "f": clean(round(value, 10))})
            if k < steps:
                theta = _update(name, theta, g, state, learning_rate, 0.9, 0.999, 1e-8)
        results[name] = {"final_point": _round(theta), "final_value": None if diverged else clean(round(value, 12)),
                         "gradient_norm": None if diverged else clean(round(float(np.linalg.norm(g)), 12)),
                         "diverged": diverged, "values_every_10_percent": history}
    usable = {k: v for k, v in results.items() if not v["diverged"]}
    best = min(usable, key=lambda k: usable[k]["final_value"]) if usable else None
    return {"function": expression, "variables": [x.name for x in xs], "results": results, "best": best}


# ---------------------------------------------------------------------------
# Data: similarity, covariance, scaling, PCA
# ---------------------------------------------------------------------------

@operation("ml", "Vectors: similarity", "similarity_measures([1, 2, 3], [2, 4, 7])")
def similarity_measures(a, b):
    """
    How alike two vectors (e.g. embeddings) are.

        cosine similarity  a·b / (‖a‖‖b‖)  (1 = same direction, 0 = unrelated, -1 = opposite)
        Euclidean (L2), Manhattan (L1) and Chebyshev (L∞) distances, dot product, angle

    Inputs:
        a (list[float]): First vector.
        b (list[float]): Second vector (same length).

    Returns:
        dict: {"cosine_similarity", "cosine_distance", "angle_degrees", "dot_product",
               "euclidean", "manhattan", "chebyshev", "norms"}
    """
    np = _np()
    u, v = _vector(a, "a"), _vector(b, "b")
    if len(u) != len(v):
        raise ToolboxError("Both vectors must have the same length.")
    nu, nv = float(np.linalg.norm(u)), float(np.linalg.norm(v))
    result = {"dot_product": clean(float(u @ v)), "euclidean": clean(float(np.linalg.norm(u - v))),
              "manhattan": clean(float(np.abs(u - v).sum())), "chebyshev": clean(float(np.abs(u - v).max())),
              "norms": [clean(nu), clean(nv)]}
    if nu > 0 and nv > 0:
        cosine = max(-1.0, min(1.0, float(u @ v) / (nu * nv)))
        result.update({"cosine_similarity": clean(cosine), "cosine_distance": clean(1 - cosine),
                       "angle_degrees": clean(math.degrees(math.acos(cosine)))})
    else:
        result["note"] = "Cosine similarity is undefined for a zero vector."
    return result


@operation("ml", "Statistics for data: covariance", "covariance_matrix([[2.1, 8], [2.5, 10], [3.6, 12], [4.0, 14]])")
def covariance_matrix(data, sample=True):
    """
    Covariance and correlation matrices of the columns (features) of a data table.

        cov(X_i, X_j) = Σ (x_i - mean_i)(x_j - mean_j) / (n - 1)    (n for population)
        corr = cov / (sd_i · sd_j)

    Inputs:
        data (list[list[float]]): Rows = samples, columns = features.
        sample (bool):            True (default) divides by n - 1.

    Returns:
        dict: {"means", "covariance", "correlation", "standard_deviations"}
    """
    np = _np()
    X = _table(data, "data", min_rows=2)
    cov = np.atleast_2d(np.cov(X, rowvar=False, ddof=1 if sample else 0))
    sd = np.sqrt(np.diag(cov))
    with np.errstate(divide="ignore", invalid="ignore"):
        corr = cov / np.outer(sd, sd)
    corr = np.where(np.isfinite(corr), corr, np.nan)
    return {"means": _round(X.mean(axis=0)), "covariance": _round(cov), "standard_deviations": _round(sd),
            "correlation": [[None if math.isnan(v) else clean(round(float(v), 10)) for v in row] for row in corr],
            "divisor": "n - 1" if sample else "n"}


@operation("ml", "Statistics for data: scaling", "normalise_data([[1, 200], [2, 300], [3, 400]], 'zscore')")
def normalise_data(data, method="zscore"):
    """
    Scale each column (feature) of a data table, as done before training.

        minmax  (x - min)/(max - min)            → values in [0, 1]
        zscore  (x - mean)/sd                    → mean 0, sd 1 (standardisation)
        robust  (x - median)/IQR                 → resistant to outliers
        l2      each ROW divided by its length   → unit vectors

    Inputs:
        data (list[list[float]] | list[float]): The table (or one column).
        method (str): minmax, zscore (default), robust or l2.

    Returns:
        dict: {"scaled", "parameters" (per column, to apply to new data)}
    """
    np = _np()
    X = _table(data, "data")
    key = text(method, "method").lower().replace("-", "")
    if key in ("minmax", "min_max"):
        lo, hi = X.min(axis=0), X.max(axis=0)
        span = np.where(hi - lo == 0, 1, hi - lo)
        scaled, params = (X - lo) / span, {"min": _round(lo), "max": _round(hi)}
    elif key in ("zscore", "standard", "standardise", "standardize"):
        mean, sd = X.mean(axis=0), X.std(axis=0, ddof=0)
        scaled, params = (X - mean) / np.where(sd == 0, 1, sd), {"mean": _round(mean), "sd": _round(sd)}
    elif key == "robust":
        median = np.median(X, axis=0)
        iqr = np.percentile(X, 75, axis=0) - np.percentile(X, 25, axis=0)
        scaled, params = (X - median) / np.where(iqr == 0, 1, iqr), {"median": _round(median), "iqr": _round(iqr)}
    elif key == "l2":
        norms = np.linalg.norm(X, axis=1, keepdims=True)
        scaled, params = X / np.where(norms == 0, 1, norms), {"row_norms": _round(norms.ravel())}
    else:
        raise ToolboxError("'method' must be minmax, zscore, robust or l2.")
    shown = scaled if len(scaled) <= 1000 else scaled[:1000]
    return {"method": key, "scaled": _round(shown), "parameters": params, "rows": int(len(X))}


@operation("ml", "Linear algebra for data: principal component analysis (PCA)", "pca([[2.5, 2.4], [0.5, 0.7], [2.2, 2.9], [1.9, 2.2], [3.1, 3.0]], components=1)")
def pca(data, components=None, standardise=False):
    """
    Principal component analysis: find the orthogonal directions of greatest
    variance (eigenvectors of the covariance matrix) and project the data
    onto the first few. Used for dimensionality reduction and visualisation.

    Inputs:
        data (list[list[float]]): Rows = samples, columns = features (at least 2 rows).
        components (int | None):  How many components to keep (default: all).
        standardise (bool):       True to scale each feature to sd 1 first
                                  (use when features have different units).

    Returns:
        dict: {"components" (unit vectors), "explained_variance", "explained_variance_ratio",
               "cumulative_ratio", "projected" (first 200 rows), "mean"}
    """
    np = _np()
    X = _table(data, "data", min_rows=2)
    n, d = X.shape
    k = d if components is None else integer(components, "components", 1, d)
    mean = X.mean(axis=0)
    centred = X - mean
    if standardise:
        sd = X.std(axis=0, ddof=1)
        centred = centred / np.where(sd == 0, 1, sd)
    cov = np.atleast_2d(np.cov(centred, rowvar=False))
    values, vectors = np.linalg.eigh(cov)
    order = np.argsort(values)[::-1]
    values, vectors = np.clip(values[order], 0, None), vectors[:, order]
    for j in range(vectors.shape[1]):             # sign convention: largest entry positive
        if vectors[np.argmax(np.abs(vectors[:, j])), j] < 0:
            vectors[:, j] *= -1
    total = values.sum()
    ratio = values / total if total > 0 else np.zeros_like(values)
    projected = centred @ vectors[:, :k]
    return {"components": _round(vectors[:, :k].T), "explained_variance": _round(values[:k]),
            "explained_variance_ratio": _round(ratio[:k]), "cumulative_ratio": _round(np.cumsum(ratio)[:k]),
            "projected": _round(projected[:200]), "mean": _round(mean), "standardised": bool(standardise)}


# ---------------------------------------------------------------------------
# Models and evaluation
# ---------------------------------------------------------------------------

@operation("ml", "Models: logistic regression", "logistic_regression([[1], [2], [3], [4], [5], [6]], [0, 0, 1, 0, 1, 1])")
@time_limited(30)
def logistic_regression(features, labels, predict=None, regularisation=0.0):
    """
    Logistic regression for a yes/no outcome:
        P(y = 1 | x) = σ(b0 + b1·x1 + ... + bk·xk),  σ(z) = 1/(1 + e^(-z)),
    fitted by maximum likelihood with Newton's method (IRLS).

    Inputs:
        features (list[list[float]]): Rows of feature values (a flat list = one feature).
        labels (list[int]):           0/1 outcome for each row.
        predict (list[list[float]] | None): New rows to predict.
        regularisation (float):       L2 penalty λ ≥ 0 (helps when classes separate perfectly).

    Returns:
        dict: {"coefficients": {"intercept", "x1", ...}, "odds_ratios", "log_likelihood",
               "accuracy", "iterations", "predictions"}
    """
    np = _np()
    X = _table(features, "features", min_rows=2)
    y = _vector(labels, "labels")
    if len(y) != len(X):
        raise ToolboxError("'labels' must have one value per row of 'features'.")
    if np.any((y != 0) & (y != 1)):
        raise ToolboxError("'labels' must be 0 or 1.")
    if y.min() == y.max():
        raise ToolboxError("Both classes (0 and 1) must appear in 'labels'.")
    if number(regularisation, "regularisation") < 0:
        raise ToolboxError("'regularisation' cannot be negative.")
    A = np.hstack([np.ones((len(X), 1)), X])
    beta = np.zeros(A.shape[1])
    penalty = regularisation * np.eye(A.shape[1])
    penalty[0, 0] = 0
    note, iterations = None, 0
    for iterations in range(1, 101):
        p = 1 / (1 + np.exp(-np.clip(A @ beta, -500, 500)))
        W = p * (1 - p)
        H = A.T @ (A * W[:, None]) + penalty
        g = A.T @ (y - p) - penalty @ beta
        try:
            step = np.linalg.solve(H, g)
        except np.linalg.LinAlgError:
            raise ToolboxError("The features are perfectly correlated (singular matrix); remove a duplicate feature.")
        beta = beta + step
        if np.max(np.abs(step)) < 1e-10:
            break
        if np.max(np.abs(beta)) > 50:
            note = ("The classes are (almost) perfectly separable, so the coefficients grow without limit; "
                    "use 'regularisation', e.g. 0.1.")
            break
    p = 1 / (1 + np.exp(-np.clip(A @ beta, -500, 500)))
    q = np.clip(p, 1e-15, 1 - 1e-15)
    names = ["intercept"] + [f"x{i + 1}" for i in range(X.shape[1])]
    result = {"coefficients": dict(zip(names, _round(beta))),
              "odds_ratios": dict(zip(names[1:], _round(np.exp(np.clip(beta[1:], -700, 700))))),
              "log_likelihood": clean(round(float((y * np.log(q) + (1 - y) * np.log(1 - q)).sum()), 10)),
              "accuracy": clean(float(((p >= 0.5) == (y == 1)).mean())), "iterations": iterations,
              "fitted_probabilities": _round(p[:200])}
    if note:
        result["note"] = note
    if predict is not None:
        P = _table(predict, "predict")
        if P.shape[1] != X.shape[1]:
            raise ToolboxError(f"Each row of 'predict' must have {X.shape[1]} feature(s).")
        probs = 1 / (1 + np.exp(-np.clip(np.hstack([np.ones((len(P), 1)), P]) @ beta, -500, 500)))
        result["predictions"] = [{"probability": clean(round(float(v), 10)), "class": int(v >= 0.5)} for v in probs]
    return result


@operation("ml", "Models: clustering", "k_means([[1, 1], [1.5, 2], [3, 4], [5, 7], [3.5, 5], [4.5, 5], [3.5, 4.5]], 2)")
@time_limited(30)
def k_means(data, k, seed=0, max_iterations=300):
    """
    k-means clustering (Lloyd's algorithm with k-means++ starting centres):
    repeatedly assign each point to its nearest centre, then move each centre
    to the mean of its points, until nothing changes.

    Inputs:
        data (list[list[float]]): Points (rows).
        k (int):                  Number of clusters (1 to number of points, max 100).
        seed (int):               Random seed for the starting centres. Default 0.
        max_iterations (int):     Iteration limit (1 to 1000).

    Returns:
        dict: {"centroids", "labels", "cluster_sizes", "inertia" (sum of squared distances),
               "iterations", "converged"}
    """
    np = _np()
    X = _table(data, "data")
    integer(k, "k", 1, min(100, len(X)))
    integer(seed, "seed")
    integer(max_iterations, "max_iterations", 1, 1000)
    rng = random.Random(seed)
    centres = [X[rng.randrange(len(X))]]
    while len(centres) < k:                     # k-means++: far points are more likely
        d2 = np.min([((X - c) ** 2).sum(axis=1) for c in centres], axis=0)
        if d2.sum() == 0:
            centres.append(X[rng.randrange(len(X))])
            continue
        r, total = rng.random() * d2.sum(), 0.0
        for i, w in enumerate(d2):
            total += w
            if total >= r:
                centres.append(X[i])
                break
    C = np.array(centres, dtype=float)
    labels = np.zeros(len(X), dtype=int)
    converged = False
    for iteration in range(1, max_iterations + 1):
        distances = ((X[:, None, :] - C[None, :, :]) ** 2).sum(axis=2)
        new_labels = distances.argmin(axis=1)
        new_C = np.array([X[new_labels == j].mean(axis=0) if np.any(new_labels == j) else C[j] for j in range(k)])
        if iteration > 1 and np.array_equal(new_labels, labels) and np.allclose(new_C, C):
            converged = True
            break
        labels, C = new_labels, new_C
    inertia = float(((X - C[labels]) ** 2).sum())
    return {"k": k, "centroids": _round(C), "labels": [int(v) for v in labels[:10_000]],
            "cluster_sizes": [int((labels == j).sum()) for j in range(k)], "inertia": clean(round(inertia, 10)),
            "iterations": iteration, "converged": converged}


@operation("ml", "Evaluation: classification", "classification_metrics([1, 0, 1, 1, 0, 1], [1, 0, 0, 1, 1, 1])")
def classification_metrics(y_true, y_pred, positive=None):
    """
    Confusion matrix and the standard scores of a classifier.

        accuracy  = correct / total
        precision = TP / (TP + FP)     (of those predicted positive, how many were)
        recall    = TP / (TP + FN)     (of the real positives, how many were found)
        F1        = 2PR / (P + R)
        MCC       = Matthews correlation (binary), balanced even for skewed classes

    Inputs:
        y_true (list): True labels (numbers or text).
        y_pred (list): Predicted labels (same length).
        positive (str | int | None): The positive class for binary problems
                                     (default: 1 if present, else the second label in order).

    Returns:
        dict: {"labels", "confusion_matrix" (rows = true, columns = predicted),
               "accuracy", "per_class": {label: {precision, recall, f1, support}},
               "macro_f1", "weighted_f1", "binary": {...} (two classes only)}
    """
    if not isinstance(y_true, (list, tuple)) or not isinstance(y_pred, (list, tuple)):
        raise ToolboxError("'y_true' and 'y_pred' must be lists.")
    if not 1 <= len(y_true) <= MAX_ROWS or len(y_true) != len(y_pred):
        raise ToolboxError("'y_true' and 'y_pred' must have the same (non-zero) length.")
    t, p = [str(v) for v in y_true], [str(v) for v in y_pred]
    labels = sorted(set(t) | set(p), key=lambda s: (not s.lstrip("-").replace(".", "", 1).isdigit(),
                                                    float(s) if s.lstrip("-").replace(".", "", 1).isdigit() else 0, s))
    if len(labels) > 100:
        raise ToolboxError("At most 100 different classes are supported.")
    index = {label: i for i, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for a, b in zip(t, p):
        matrix[index[a]][index[b]] += 1
    n = len(t)
    per_class = {}
    for label in labels:
        i = index[label]
        tp = matrix[i][i]
        fp = sum(matrix[r][i] for r in range(len(labels))) - tp
        fn = sum(matrix[i]) - tp
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        per_class[label] = {"precision": clean(precision), "recall": clean(recall), "f1": clean(f1),
                            "support": sum(matrix[i])}
    accuracy = sum(matrix[i][i] for i in range(len(labels))) / n
    result = {"labels": labels, "confusion_matrix": matrix, "accuracy": clean(accuracy),
              "per_class": per_class,
              "macro_f1": clean(sum(c["f1"] for c in per_class.values()) / len(labels)),
              "weighted_f1": clean(sum(c["f1"] * c["support"] for c in per_class.values()) / n)}
    if len(labels) == 2:
        pos = str(positive) if positive is not None else ("1" if "1" in labels else labels[1])
        if pos not in index:
            raise ToolboxError(f"'positive' must be one of {labels}.")
        neg = labels[1 - index[pos]]
        tp, fn = matrix[index[pos]][index[pos]], matrix[index[pos]][index[neg]]
        fp, tn = matrix[index[neg]][index[pos]], matrix[index[neg]][index[neg]]
        denominator = math.sqrt((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
        result["binary"] = {"positive_class": pos, "TP": tp, "FP": fp, "TN": tn, "FN": fn,
                            "precision": per_class[pos]["precision"], "recall_sensitivity": per_class[pos]["recall"],
                            "specificity": clean(tn / (tn + fp)) if tn + fp else 0.0, "f1": per_class[pos]["f1"],
                            "mcc": clean((tp * tn - fp * fn) / denominator) if denominator else 0.0}
    return result


@operation("ml", "Evaluation: ROC and AUC", "roc_auc([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8])")
def roc_auc(y_true, scores):
    """
    ROC curve and AUC of a scoring classifier. The ROC curve plots the true
    positive rate against the false positive rate for every threshold; the
    AUC is the probability that a random positive is scored above a random
    negative (1 = perfect, 0.5 = random guessing).

    Inputs:
        y_true (list[int]):  0/1 labels.
        scores (list[float]): Scores or probabilities (higher = more likely positive).

    Returns:
        dict: {"auc", "roc_points": [{"threshold", "fpr", "tpr"}], "best_threshold" (Youden's J)}
    """
    y = number_list(y_true, "y_true", 2, MAX_ROWS)
    s = number_list(scores, "scores", len(y), len(y))
    if any(v not in (0, 1) for v in y):
        raise ToolboxError("'y_true' must contain only 0 and 1.")
    positives, negatives = sum(y), len(y) - sum(y)
    if not positives or not negatives:
        raise ToolboxError("Both classes must be present to draw a ROC curve.")
    pairs = sorted(zip(s, y), key=lambda pair: -pair[0])
    points = [{"threshold": "∞", "fpr": 0.0, "tpr": 0.0}]
    tp = fp = 0
    i = 0
    while i < len(pairs):
        threshold = pairs[i][0]
        while i < len(pairs) and pairs[i][0] == threshold:
            tp += pairs[i][1]
            fp += 1 - pairs[i][1]
            i += 1
        points.append({"threshold": clean(threshold), "fpr": clean(fp / negatives), "tpr": clean(tp / positives)})
    auc = sum((b["fpr"] - a["fpr"]) * (a["tpr"] + b["tpr"]) / 2 for a, b in zip(points, points[1:]))
    best = max(points[1:], key=lambda pt: pt["tpr"] - pt["fpr"])
    return {"auc": clean(auc), "roc_points": points[:2001],
            "best_threshold": {"threshold": best["threshold"], "tpr": best["tpr"], "fpr": best["fpr"],
                               "youden_j": clean(best["tpr"] - best["fpr"])},
            "interpretation": ("excellent" if auc >= 0.9 else "good" if auc >= 0.8 else "fair" if auc >= 0.7
                               else "poor" if auc > 0.5 else "no better than random")}
