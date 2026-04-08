import pandas as pd


def compare_groups(df, group_col, value_col):
    """
    Compare a numeric column across categorical groups.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if group_col not in df.columns:
        raise KeyError(f"Group column not found: {group_col}")

    if value_col not in df.columns:
        raise KeyError(f"Value column not found: {value_col}")

    if not pd.api.types.is_numeric_dtype(df[value_col]):
        raise TypeError(f"Value column must be numeric: {value_col}")

    warnings = []

    # Drop rows with missing group or value
    sub_df = df[[group_col, value_col]].dropna()

    if sub_df.empty:
        raise ValueError("No valid data after removing missing values.")

    grouped = sub_df.groupby(group_col)[value_col].agg(
        count="count",
        mean="mean",
        median="median",
        min="min",
        max="max",
        std="std"
    ).reset_index()

    # Detect small groups
    small_groups = grouped[grouped["count"] < 2][group_col].tolist()
    if small_groups:
        warnings.append(
            f"Groups with <2 samples (std may be NaN): {small_groups}"
        )

    return {
        "tables": {
            "group_summary": grouped
        },
        "metrics": {
            "n_groups": int(grouped.shape[0])
        },
        "warnings": warnings
    }


def run_df(df, group_col, value_col):
    return compare_groups(df, group_col, value_col)


if __name__ == "__main__":
    from a_load_data import load_data

    filepath = input("Enter path to CSV file: ")
    df = load_data(filepath)

    print("\nCategorical columns:")
    print(list(df.select_dtypes(include="object").columns))

    print("\nNumeric columns:")
    print(list(df.select_dtypes(include="number").columns))

    group_col = input("\nChoose GROUP column: ").strip()
    value_col = input("Choose VALUE column: ").strip()

    result = compare_groups(df, group_col, value_col)

    print("\n--- Group Comparison ---")
    print(result["tables"]["group_summary"])

    if result["warnings"]:
        print("\nWarnings:")
        for w in result["warnings"]:
            print(f" - {w}")