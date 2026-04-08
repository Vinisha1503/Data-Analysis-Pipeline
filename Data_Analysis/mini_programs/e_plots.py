import pandas as pd
import matplotlib.pyplot as plt


def generate_plot(
    df,
    plot_type,
    x_col,
    y_col=None,
    group_col=None
):
    """
    Generate a matplotlib figure for exploratory plots.
    plot_type: 'boxplot' or 'scatter'
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    warnings = []

    if plot_type not in ("boxplot", "scatter"):
        raise ValueError("plot_type must be 'boxplot' or 'scatter'.")

    # -------- BOXPLOT --------
    if plot_type == "boxplot":
        if group_col is None:
            raise ValueError("group_col is required for boxplot.")

        if group_col not in df.columns or x_col not in df.columns:
            raise KeyError("group_col or value column not found.")

        if not pd.api.types.is_numeric_dtype(df[x_col]):
            raise TypeError(f"Column '{x_col}' must be numeric.")

        data = df[[group_col, x_col]].dropna()
        if data.empty:
            raise ValueError("No valid data after removing missing values.")

        fig, ax = plt.subplots()
        data.boxplot(column=x_col, by=group_col, ax=ax)

        ax.set_title(f"{x_col} by {group_col}")
        ax.set_xlabel(group_col)
        ax.set_ylabel(x_col)
        fig.suptitle("")

        return {
            "fig": fig,
            "warnings": warnings
        }

    # -------- SCATTER --------
    if y_col is None:
        raise ValueError("y_col is required for scatter plot.")

    if x_col not in df.columns or y_col not in df.columns:
        raise KeyError("x_col or y_col not found.")

    if not pd.api.types.is_numeric_dtype(df[x_col]):
        raise TypeError(f"Column '{x_col}' must be numeric.")
    if not pd.api.types.is_numeric_dtype(df[y_col]):
        raise TypeError(f"Column '{y_col}' must be numeric.")

    data = df[[x_col, y_col]].dropna()
    if data.empty:
        raise ValueError("No valid data after removing missing values.")

    fig, ax = plt.subplots()
    ax.scatter(data[x_col], data[y_col])
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.set_title(f"{x_col} vs {y_col}")

    return {
        "fig": fig,
        "warnings": warnings
    }


def run_df(df, **kwargs):
    return generate_plot(df, **kwargs)


if __name__ == "__main__":
    from a_load_data import load_data

    filepath = input("Enter path to CSV file: ")
    df = load_data(filepath)

    print("\nPlot types:")
    print("1 - Boxplot (Group vs Value)")
    print("2 - Scatter (Value vs Value)")

    choice = input("Choose plot type (1/2): ").strip()

    if choice == "1":
        print("\nCategorical columns:")
        print(list(df.select_dtypes(include="object").columns))
        print("\nNumeric columns:")
        print(list(df.select_dtypes(include="number").columns))

        group_col = input("Choose GROUP column: ")
        value_col = input("Choose VALUE column: ")

        result = generate_plot(
            df,
            plot_type="boxplot",
            x_col=value_col,
            group_col=group_col
        )

    else:
        print("\nNumeric columns:")
        print(list(df.select_dtypes(include="number").columns))

        x_col = input("Choose X-axis column: ")
        y_col = input("Choose Y-axis column: ")

        result = generate_plot(
            df,
            plot_type="scatter",
            x_col=x_col,
            y_col=y_col
        )

    plt.show()