import pandas as pd


def compare_datasets(file_a, file_b):
    df_a = pd.read_csv(file_a)
    df_b = pd.read_csv(file_b)

    interactive_compare(df_a, df_b)


def interactive_compare(df_a, df_b):
    print("\n--- Dataset Comparison ---\n")

    result = run_df(df_a, df_b)

    print(f"Dataset A rows: {result['metrics']['rows_a']}")
    print(f"Dataset B rows: {result['metrics']['rows_b']}\n")

    print("Shared columns:")
    for col in result["tables"]["shared_columns"]["column"]:
        print("-", col)

    print("\nOnly in Dataset A:")
    for col in result["tables"]["only_in_a"]["column"]:
        print("-", col)

    print("\nOnly in Dataset B:")
    for col in result["tables"]["only_in_b"]["column"]:
        print("-", col)

    if result["metrics"]["n_shared_numeric"] == 0:
        print("\nNo shared numeric columns to compare.")
        return

    print("\n--- Shared Numeric Column Means ---\n")
    means = result["tables"]["shared_numeric_means"]
    for _, row in means.iterrows():
        print(f"{row['column']}:")
        print(f"  Dataset A mean: {row['mean_a']:.2f}")
        print(f"  Dataset B mean: {row['mean_b']:.2f}\n")


def run_df(df_a, df_b):
    warnings = []

    cols_a = set(df_a.columns)
    cols_b = set(df_b.columns)

    shared_cols = sorted(cols_a.intersection(cols_b))
    only_a = sorted(cols_a - cols_b)
    only_b = sorted(cols_b - cols_a)

    # Shared numeric columns
    shared_numeric = [
        c for c in shared_cols
        if pd.api.types.is_numeric_dtype(df_a[c])
        and pd.api.types.is_numeric_dtype(df_b[c])
    ]

    mean_rows = []
    for col in shared_numeric:
        mean_rows.append({
            "column": col,
            "mean_a": float(df_a[col].mean()),
            "mean_b": float(df_b[col].mean())
        })

    if not shared_numeric:
        warnings.append("No shared numeric columns found.")

    return {
        "tables": {
            "shared_columns": pd.DataFrame({"column": shared_cols}),
            "only_in_a": pd.DataFrame({"column": only_a}),
            "only_in_b": pd.DataFrame({"column": only_b}),
            "shared_numeric_means": pd.DataFrame(mean_rows)
        },
        "metrics": {
            "rows_a": int(df_a.shape[0]),
            "rows_b": int(df_b.shape[0]),
            "n_shared_cols": int(len(shared_cols)),
            "n_shared_numeric": int(len(shared_numeric))
        },
        "warnings": warnings
    }


if __name__ == "__main__":
    while True:
        file_a = input("Enter path to Dataset A: ")
        file_b = input("Enter path to Dataset B: ")

        try:
            compare_datasets(file_a, file_b)
            print("\nDataset comparison completed.\n")
            break
        except Exception as e:
            print(e)
            print("Please try again.\n")