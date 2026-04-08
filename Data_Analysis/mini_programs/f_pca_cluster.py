import pandas as pd
import matplotlib.pyplot as plt
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler


def pca_cluster_analysis(df, columns, k, n_components=2):
    """
    Perform PCA and KMeans clustering on selected numeric columns.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    if len(columns) < 2:
        raise ValueError("At least 2 columns are required for PCA.")

    for col in columns:
        if col not in df.columns:
            raise KeyError(f"Column not found: {col}")
        if not pd.api.types.is_numeric_dtype(df[col]):
            raise TypeError(f"Column must be numeric: {col}")

    data = df[columns].dropna()
    n_rows = int(data.shape[0])

    if n_rows < 2:
        raise ValueError("Not enough rows after removing missing values.")

    if k >= n_rows:
        raise ValueError("Number of clusters must be less than number of samples.")

    warnings = []

    # Standardize
    scaler = StandardScaler()
    scaled_data = scaler.fit_transform(data)

    # PCA
    pca = PCA(n_components=n_components)
    pca_scores = pca.fit_transform(scaled_data)

    # Clustering
    kmeans = KMeans(n_clusters=int(k), random_state=42, n_init=10)
    clusters = kmeans.fit_predict(pca_scores)

    # Results table
    scores_df = pd.DataFrame(
        pca_scores,
        columns=[f"PC{i+1}" for i in range(n_components)],
        index=data.index
    )
    scores_df["cluster"] = clusters

    # Plot
    fig, ax = plt.subplots()
    scatter = ax.scatter(
        scores_df["PC1"],
        scores_df["PC2"],
        c=clusters
    )
    ax.set_xlabel("PC1")
    ax.set_ylabel("PC2")
    ax.set_title("PCA Cluster Plot")

    return {
        "tables": {
            "pca_scores": scores_df
        },
        "metrics": {
            "pc1_variance": float(pca.explained_variance_ratio_[0]),
            "pc2_variance": float(pca.explained_variance_ratio_[1]),
            "n_rows_used": n_rows,
            "k": int(k)
        },
        "figures": {
            "pca_cluster": fig
        },
        "warnings": warnings
    }


def run_df(df, columns, k, n_components=2):
    return pca_cluster_analysis(df, columns, k, n_components)


if __name__ == "__main__":
    from a_load_data import load_data

    filepath = input("Enter path to CSV file: ")
    df = load_data(filepath)

    numeric_cols = list(df.select_dtypes(include="number").columns)
    print("\nNumeric columns:")
    for col in numeric_cols:
        print(f" - {col}")

    chosen_cols = []
    while True:
        col = input("Add column (or 'done'): ").strip()
        if col.lower() == "done":
            break
        if col in numeric_cols:
            chosen_cols.append(col)
        else:
            print("Invalid column.")

    k = int(input("Number of clusters: "))

    result = pca_cluster_analysis(df, chosen_cols, k)

    print("\nExplained variance:")
    print(f"PC1: {result['metrics']['pc1_variance']:.2f}")
    print(f"PC2: {result['metrics']['pc2_variance']:.2f}")

    plt.show()