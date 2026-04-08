import pandas as pd


def compute_correlation(df, col1, col2, method="pearson"):
    """
    Compute correlation between two numeric columns.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if col1 not in df.columns or col2 not in df.columns:
        raise KeyError("One or both columns not found in DataFrame.")

    if col1 == col2:
        raise ValueError("Correlation requires two different columns.")

    if not pd.api.types.is_numeric_dtype(df[col1]):
        raise TypeError(f"Column '{col1}' must be numeric.")
    if not pd.api.types.is_numeric_dtype(df[col2]):
        raise TypeError(f"Column '{col2}' must be numeric.")

    # Drop missing values
    sub_df = df[[col1, col2]].dropna()
    n = int(sub_df.shape[0])

    if n < 2:
        raise ValueError("Not enough valid data points to compute correlation.")

    corr = float(sub_df[col1].corr(sub_df[col2], method=method))

    # Interpretation
    abs_corr = abs(corr)
    if abs_corr < 0.3:
        strength = "weak"
    elif abs_corr < 0.6:
        strength = "moderate"
    else:
        strength = "strong"

    direction = "positive" if corr > 0 else "negative"

    return {
        "tables": {
            "correlation": pd.DataFrame([{
                "column_1": col1,
                "column_2": col2,
                "correlation": corr,
                "n": n,
                "strength": strength,
                "direction": direction
            }])
        },
        "metrics": {
            "correlation": corr,
            "n": n
        },
        "warnings": []
    }


def run_df(df, col1, col2):
    return compute_correlation(df, col1, col2)


if __name__ == "__main__":
    from a_load_data import load_data

    filepath = input("Enter path to CSV file: ")
    df = load_data(filepath)

    numeric_cols = list(df.select_dtypes(include="number").columns)
    print("\nNumeric column options:")
    for col in numeric_cols:
        print(f" - {col}")

    col1 = input("\nChoose FIRST numeric column: ").strip()
    col2 = input("Choose SECOND numeric column: ").strip()

    result = compute_correlation(df, col1, col2)

    print("\n--- Correlation Result ---")
    print(result["tables"]["correlation"])