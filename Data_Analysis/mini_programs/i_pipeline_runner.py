
from a_load_data import load_data
from b_check_data import run_df as run_quality
from c_comparator import compare_groups
from d_correlation import compute_correlation
from e_plots import generate_plot
from f_pca_cluster import pca_cluster_analysis
from g_networks import run_df as run_networks
from h_dataset_compare import run_df as run_dataset_compare


def run_pipeline(filepath, steps):
    """
    Execute selected analysis steps and collect results.
    """
    results = {}

    # ---- Load data ONCE ----
    df = load_data(filepath)

    # Precompute numeric columns (used by PCA / networks)
    numeric_cols = list(df.select_dtypes(include="number").columns)

    for step in steps:
        name = step["name"]
        params = step.get("params", {})

        if name == "quality":
            results["data_quality"] = run_quality(df)

        elif name == "comparator":
            results["group_comparison"] = compare_groups(
                df,
                params["group_col"],
                params["value_col"]
            )

        elif name == "correlation":
            results["correlation"] = compute_correlation(
                df,
                params["col1"],
                params["col2"]
            )

        elif name == "pca":
            results["pca"] = pca_cluster_analysis(
                df,
                columns=numeric_cols,
                k=params.get("k", 3)
            )

        elif name == "networks":
            results["networks"] = run_networks(
                df,
                threshold=params.get("threshold", 0.5)
            )

        elif name == "dataset_compare":
            results["dataset_compare"] = run_dataset_compare(
                params["df1"],
                params["df2"]
            )

    return results