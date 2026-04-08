# Data Analysis Pipeline

## Overview

This project presents a graphical bioinformatics analysis pipeline designed for the exploratory analysis of structured biological datasets stored in CSV format. Through an intuitive graphical interface, the pipeline allows users to load datasets, perform statistical analyses, generate visualisations, and produce a complete, reproducible HTML report with minimal manual intervention.

The pipeline integrates common bioinformatics and data science techniques, including data quality assessment, group-wise statistical comparison, correlation analysis, dimensionality reduction, clustering, and network-based exploration. These analyses are executed automatically and presented in a structured report containing tables, figures, and summary statistics.

---

## Key Features

- **Graphical User Interface (Tkinter)**
  - No command-line interaction required
  - Interactive plotting and logging

- **Automated Full Report Generation**
  - One-click generation of a complete analysis report
  - Timestamped outputs to avoid overwriting results

- **Reproducible Analysis Pipeline**
  - Modular architecture
  - Consistent outputs across runs

---

## Analyses Performed

### 1. Data Quality Assessment
- Missing value detection
- Duplicate row detection
- Dataset dimensionality summary

### 2. Group-wise Statistical Comparison
- Summary statistics (mean, median, min, max, standard deviation)
- Comparisons between categorical and numeric variables

### 3. Correlation Analysis
- Pearson correlation coefficients
- Direction and strength interpretation
- Pairwise analysis across all numeric features

### 4. Visualization
- Boxplots (numeric vs categorical)
- Scatter plots (numeric vs numeric)
- PCA scatter plots
- Correlation-based network graphs

### 5. Dimensionality Reduction & Clustering
- Principal Component Analysis (PCA)
- K-means clustering

### 6. Network Analysis
- Thresholded correlation networks
- Exploratory feature relationship analysis

---

## Output

Each execution produces a **self-contained report directory** containing:

- `report.html`      # Full interactive HTML report
- `tables/`          # All generated tables (CSV format)
- `figures/`         # All generated plots and figures (PNG format)

Each report is saved in a timestamped folder to ensure reproducibility and prevent overwriting previous analyses.

---

## Project Structure

```text
mini_programs/

- a_load_data.py           # Data loading and validation
- b_check_data.py          # Data quality checks
- c_comparator.py          # Group-wise comparisons
- d_correlation.py         # Correlation analysis
- e_plots.py               # Plot generation
- f_pca_cluster.py         # PCA and clustering
- g_networks.py            # Network analysis
- h_dataset_compare.py     # Dataset comparison
- i_pipeline_runner.py     # Pipeline orchestration
- j_report.py              # HTML report generation
- k_tkinter_app.py         # Graphical user interface
