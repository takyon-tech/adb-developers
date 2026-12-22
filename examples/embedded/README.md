# ADB embedded examples

Run analytical SQL, machine learning and vector search in a local ADB process using synthetic CSV data. These examples use the native `avapy` extension and the `ava` package included with a compatible ADB installation. The separate HTTP SDK uses the name `ava_client`.

## Run the first query

Use an ADB Python 3.9 environment with both native packages on the import path. The runtime is available separately from [Takyon Technologies](https://www.takyontech.com). Start a fresh Python process for each example. Run from this folder so the CSV paths resolve.

```sh
python3.9 01_quickstart.py
```

Expect eight months for each region. The revenue totals are 42,500,643 for AMER, 19,189,832 for APAC and 32,120,085 for EMEA. The script checks these totals. Each example uses checked SQL and fails on an unexpected result.

| Example | What to inspect |
| --- | --- |
| [01 Quickstart](01_quickstart.py) | Group totals and averages from sales.csv |
| [02 Window analytics](02_window_analytics.py) | How lag and a three-month moving average reset for each region |
| [03 ASOF join](03_asof_join.py) | Which calibration applied at each sensor timestamp |
| [04 Regression](04_regression.py) | Coefficients and fit statistics for monthly spend. Requires a supported math runtime. |
| [05 Random forest](05_ml_random_forest.py) | Feature importance, training statistics and a confusion matrix on twenty synthetic customers |
| [06 Vector search](06_vector_search.py) | Cosine scores for help articles with explicit three-dimensional features. To use an embedding model, replace those features and the query with vectors from the same model. |
| [07 pandas and NumPy](07_pandas_numpy.py) | A small aggregate copied into a DataFrame and array. Requires pandas and NumPy. |

Core Free and V1 were tested with Python 3.9 on Linux. The examples run in a local session and use small datasets. The sample models illustrate the calling conventions. Their training statistics cannot predict production accuracy.

The example code and synthetic data use the [MIT license](LICENSE). The ADB runtime is distributed separately.
