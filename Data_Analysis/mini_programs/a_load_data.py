import pandas as pd


def load_data(filepath):
    """
    Load a CSV file into a pandas DataFrame with basic validation.
    """
    try:
        df = pd.read_csv(filepath)
    except FileNotFoundError:
        raise FileNotFoundError("File not found.")
    except pd.errors.EmptyDataError:
        raise ValueError("CSV file is empty.")
    except pd.errors.ParserError:
        raise ValueError("CSV parsing error. Check file format.")

    if df.empty:
        raise ValueError("Dataset contains no rows.")

    if df.columns.duplicated().any():
        raise ValueError("Duplicate column names detected.")

    return df


def summarize_data(df):
    """
    Return a lightweight summary of the dataset (no printing).
    """
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "column_names": list(df.columns),
        "preview": df.head()
    }


def run_df(filepath):
    """
    Pipeline entry for loading data.
    """
    df = pd.read_csv(filepath)

    return {
        "tables": {
            "preview": df.head()
        },
        "metrics": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1])
        },
        "warnings": []
    }


if __name__ == "__main__":
    while True:
        filepath = input("Enter path to CSV file: ")
        try:
            df = load_data(filepath)
            summary = summarize_data(df)

            print("\n--- Data Summary ---")
            print(f"Rows: {summary['rows']}")
            print(f"Columns: {summary['columns']}")
            print("Column names:")
            for col in summary["column_names"]:
                print(f" - {col}")

            print("\nPreview:")
            print(summary["preview"])
            break

        except Exception as e:
            print(f"\nError: {e}\nPlease try again.\n")