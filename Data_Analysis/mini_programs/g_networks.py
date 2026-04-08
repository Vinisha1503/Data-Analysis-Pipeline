import pandas as pd
import matplotlib.pyplot as plt
import networkx as nx


def network_viewer(filepath):
    df = pd.read_csv(filepath)
    interactive_network(df)
    return df


def interactive_network(df):
    print("\n--- Feature Relationship Network ---\n")

    numeric_cols = df.select_dtypes(include=["number"]).columns

    if len(numeric_cols) < 2:
        print("Not enough numeric columns to build a network.")
        return

    print("Numeric column options:")
    for col in numeric_cols:
        print("-", col)

    # Choose threshold
    while True:
        try:
            threshold = float(input("\nEnter correlation threshold (0–1): "))
            if 0 < threshold <= 1:
                break
        except ValueError:
            pass
        print("Please enter a valid number between 0 and 1.")

    result = run_df(df, threshold)

    if result["warnings"]:
        for w in result["warnings"]:
            print("Warning:", w)

    plt.show()


def run_df(df, threshold=0.5):
    numeric_cols = df.select_dtypes(include=["number"]).columns
    warnings = []

    if len(numeric_cols) < 2:
        return {
            "tables": {},
            "metrics": {},
            "figures": {},
            "warnings": ["Not enough numeric columns to compute correlations."]
        }

    # Correlation matrix
    corr_matrix = df[numeric_cols].corr()

    # Build graph
    G = nx.Graph()
    G.add_nodes_from(numeric_cols)

    edges = []
    for i, c1 in enumerate(numeric_cols):
        for c2 in numeric_cols[i + 1:]:
            r = corr_matrix.loc[c1, c2]
            if abs(r) >= float(threshold):
                G.add_edge(c1, c2, weight=r)
                edges.append({
                    "feature_1": c1,
                    "feature_2": c2,
                    "correlation": float(r)
                })

    edge_table = pd.DataFrame(edges)

    # Plot
    fig = plt.figure()

    if G.number_of_edges() == 0:
        warnings.append("No correlations exceeded the threshold.")
        plt.title(f"Feature Network (|r| ≥ {threshold}) — No edges")
        return {
            "tables": {
                "edges": edge_table,
                "correlation_matrix": corr_matrix
            },
            "metrics": {
                "n_nodes": int(G.number_of_nodes()),
                "n_edges": 0,
                "threshold": float(threshold)
            },
            "figures": {"network": fig},
            "warnings": warnings
        }

    pos = nx.spring_layout(G, seed=42)

    nx.draw(
        G,
        pos,
        with_labels=True,
        node_size=3000,
        node_color="lightblue",
        font_size=10
    )

    edge_labels = {
        (u, v): f"{d['weight']:.2f}"
        for u, v, d in G.edges(data=True)
    }
    nx.draw_networkx_edge_labels(G, pos, edge_labels=edge_labels)

    plt.title(f"Feature Relationship Network (|r| ≥ {threshold})")

    return {
        "tables": {
            "edges": edge_table,
            "correlation_matrix": corr_matrix
        },
        "metrics": {
            "n_nodes": int(G.number_of_nodes()),
            "n_edges": int(G.number_of_edges()),
            "threshold": float(threshold)
        },
        "figures": {"network": fig},
        "warnings": warnings
    }


if __name__ == "__main__":
    while True:
        filepath = input("Enter path name for data file: ")
        try:
            network_viewer(filepath)
            print("\nNetwork analysis completed.\n")
            break
        except Exception as e:
            print(e)
            print("Please try again.\n")