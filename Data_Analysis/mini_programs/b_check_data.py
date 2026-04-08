import pandas as pd


def check_data_quality(df, id_col="sample_id"):
    """
    Perform data quality checks and return structured results.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    warnings = []

    # Missing values
    missing_per_column = df.isna().sum().reset_index()
    missing_per_column.columns = ["column", "missing_count"]

    rows_with_missing = df[df.isna().any(axis=1)]

    # Duplicate ID checks
    duplicate_rows = pd.DataFrame()
    duplicate_count = None

    if id_col in df.columns:
        duplicate_rows = df[df[id_col].duplicated(keep=False)]
        duplicate_count = int(df[id_col].duplicated().sum())

        if df[id_col].isna().any():
            warnings.append(f"Column '{id_col}' contains missing IDs.")
    else:
        warnings.append(f"Column '{id_col}' not found; duplicate check skipped.")

    # Fully missing columns
    fully_missing_cols = list(df.columns[df.isna().all()])
    if fully_missing_cols:
        warnings.append(f"Fully missing columns detected: {fully_missing_cols}")

    metrics = {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "complete_rows": int(df.dropna().shape[0]),
        "total_missing_values": int(df.isna().sum().sum()),
        "duplicate_id_count": duplicate_count
    }

    return {
        "tables": {
            "missing_per_column": missing_per_column,
            "rows_with_missing": rows_with_missing,
            "duplicate_id_rows": duplicate_rows
        },
        "metrics": metrics,
        "warnings": warnings
    }


def run_df(df, id_col="sample_id"):
    return check_data_quality(df, id_col=id_col)


if __name__ == "__main__":
    from a_load_data import load_data

    while True:
        filepath = input("Enter path to CSV file: ")
        try:
            df = load_data(filepath)
            result = check_data_quality(df)

            print("\n--- Data Quality Metrics ---")
            for k, v in result["metrics"].items():
                print(f"{k}: {v}")

            print("\nWarnings:")
            if result["warnings"]:
                for w in result["warnings"]:
                    print(f" - {w}")
            else:
                print("None")

            print("\nMissing values per column:")
            print(result["tables"]["missing_per_column"])

            break

        except Exception as e:
            print(f"\nError: {e}\nPlease try again.\n")