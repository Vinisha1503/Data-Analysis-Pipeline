import os
import re
from datetime import datetime
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from a_load_data import load_data
from b_check_data import run_df as run_quality
from c_comparator import compare_groups
from d_correlation import compute_correlation
from e_plots import generate_plot
from f_pca_cluster import pca_cluster_analysis
from g_networks import run_df as run_networks
from h_dataset_compare import run_df as run_dataset_compare
from j_report import generate_report


# ----------------- helpers -----------------
def _safe_stem(path: str) -> str:
    base = os.path.splitext(os.path.basename(path))[0]
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("_")
    return base or "dataset"


def make_run_output_dir(base_dir: str, file_a: str) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    stem = _safe_stem(file_a)
    return os.path.join(base_dir, f"{stem}__{ts}")


def build_full_results(df_a, df_b=None):
    """Build 'results' dict matching generate_report() contract: {step_name: {tables, metrics, warnings, figures}}"""
    results = {}

    cols_all = list(df_a.columns)
    cols_num = list(df_a.select_dtypes(include="number").columns)
    cols_cat = list(df_a.select_dtypes(include=["object", "string", "category", "bool"]).columns)
    if not cols_cat:
        cols_cat = [c for c in cols_all if c not in cols_num]

    # Quality
    try:
        results["data_quality"] = run_quality(df_a)
    except Exception as e:
        results["data_quality"] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # Comparator tables for ALL cat×num
    for gc in cols_cat:
        for vc in cols_num:
            key = f"group_{gc}__{vc}"
            try:
                results[key] = compare_groups(df_a, gc, vc)
            except Exception as e:
                results[key] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # Correlations for ALL numeric pairs
    for i in range(len(cols_num)):
        for j in range(i + 1, len(cols_num)):
            c1, c2 = cols_num[i], cols_num[j]
            key = f"corr_{c1}__{c2}"
            try:
                results[key] = compute_correlation(df_a, c1, c2)
            except Exception as e:
                results[key] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # Boxplots ALL cat×num
    for gc in cols_cat:
        for vc in cols_num:
            key = f"box_{gc}__{vc}"
            try:
                out = generate_plot(df_a, plot_type="boxplot", x_col=vc, group_col=gc)
                results[key] = {
                    "tables": {},
                    "metrics": {},
                    "warnings": out.get("warnings", []),
                    "figures": {"plot": out["fig"]},
                }
            except Exception as e:
                results[key] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # Scatters ALL numeric pairs
    for i in range(len(cols_num)):
        for j in range(i + 1, len(cols_num)):
            x, y = cols_num[i], cols_num[j]
            key = f"scatter_{x}__{y}"
            try:
                out = generate_plot(df_a, plot_type="scatter", x_col=x, y_col=y)
                results[key] = {
                    "tables": {},
                    "metrics": {},
                    "warnings": out.get("warnings", []),
                    "figures": {"plot": out["fig"]},
                }
            except Exception as e:
                results[key] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # PCA once
    if len(cols_num) >= 2:
        try:
            results["pca"] = pca_cluster_analysis(df_a, columns=cols_num, k=3, n_components=2)
        except Exception as e:
            results["pca"] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # Networks once
    if len(cols_num) >= 2:
        try:
            results["networks"] = run_networks(df_a, threshold=0.5)
        except Exception as e:
            results["networks"] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    # Dataset compare once
    if df_b is not None:
        try:
            results["dataset_compare"] = run_dataset_compare(df_a, df_b)
        except Exception as e:
            results["dataset_compare"] = {"tables": {}, "metrics": {}, "warnings": [str(e)], "figures": {}}

    return results


# ----------------- app controller -----------------
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("")
        self.geometry("1400x820")
        self.minsize(1200, 720)

        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.container.rowconfigure(0, weight=1)
        self.container.columnconfigure(0, weight=1)

        self.frames = {}
        for F in (HomePage, MainPage):
            frame = F(parent=self.container, controller=self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")

        self.show("HomePage")

    def show(self, name: str):
        self.frames[name].tkraise()


class HomePage(ttk.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller

        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        box = ttk.Frame(self, padding=40)
        box.grid(row=0, column=0)

        ttk.Label(box, text="Data Analysis Pipeline", font=("Helvetica", 22, "bold")).pack(pady=(0, 18))

        ttk.Button(box, text="Start", width=20, command=lambda: controller.show("MainPage")).pack()


# ----------------- main screen -----------------
class MainPage(ttk.Frame):
    def __init__(self, parent, controller: App):
        super().__init__(parent)
        self.controller = controller

        # state
        self.data_path = tk.StringVar(value="")
        self.file_b_path = tk.StringVar(value="")
        self.out_dir = tk.StringVar(value="report_out")

        self.df_a = None
        self.df_b = None

        self.cols_all = []
        self.cols_num = []
        self.cols_cat = []

        self.vars = {}
        self.widgets = {}

        self.current_canvas = None
        self.current_fig = None

        self.page_index = tk.IntVar(value=1)

        self._build_ui()

    # ---------------- UI ----------------
    def _build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=0)
        self.rowconfigure(1, weight=1)

        # ---- Top bar ----
        top = ttk.Frame(self, padding=(10, 6, 10, 2))
        top.grid(row=0, column=0, sticky="ew")

        # columns: label | entry | browse | full report | spacer | home | settings
        top.columnconfigure(1, weight=7)
        top.columnconfigure(4, weight=1)

        ttk.Label(top, text="Dataset (CSV):").grid(row=0, column=0, sticky="w", padx=(17, 8))
        ttk.Entry(top, textvariable=self.data_path).grid(row=0, column=1, sticky="ew")
        ttk.Button(top, text="Browse", command=self._browse_data_a).grid(row=0, column=2, padx=(8, 8))

        # Full Report button BETWEEN browse and icons (disabled until Dataset A loaded)
        self.btn_full_report = ttk.Button(top, text="Full Report", command=self._run_full_report, state="disabled")
        self.btn_full_report.grid(row=0, column=3, padx=(0, 18))

        ttk.Label(top, text="Dataset B (optional):").grid(row=1, column=0, sticky="w", padx=(17, 8), pady=(6, 0))
        ttk.Entry(top, textvariable=self.file_b_path).grid(row=1, column=1, sticky="ew", pady=(6, 0))
        ttk.Button(top, text="Browse", command=self._browse_data_b).grid(row=1, column=2, padx=(8, 8), pady=(6, 0))

        # spacer pushes icons right
        ttk.Frame(top).grid(row=0, column=4, rowspan=2, sticky="ew")

        ttk.Button(top, text="🏠", width=3, command=self._go_home).grid(row=0, column=5, padx=(10, 6))
        ttk.Button(top, text="✕", width=3, command=self.controller.destroy).grid(row=0, column=6)

        # ---- Main area ----
        main = ttk.Frame(self, padding=(10, 2, 10, 10))
        main.grid(row=1, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=0)
        main.rowconfigure(0, weight=1)

        # Left: Plot/Log notebook
        left_panel = ttk.Frame(main)
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left_panel.rowconfigure(0, weight=1)
        left_panel.columnconfigure(0, weight=1)

        nb = ttk.Notebook(left_panel)
        nb.grid(row=0, column=0, sticky="nsew")

        self.plot_tab = ttk.Frame(nb)
        self.log_tab = ttk.Frame(nb)
        nb.add(self.plot_tab, text="Plot")
        nb.add(self.log_tab, text="Log")

        self.plot_tab.rowconfigure(0, weight=1)
        self.plot_tab.columnconfigure(0, weight=1)

        self.log_tab.rowconfigure(0, weight=1)
        self.log_tab.columnconfigure(0, weight=1)

        self.log = tk.Text(self.log_tab, wrap="word")
        self.log.grid(row=0, column=0, sticky="nsew")

        # Right: sidebar (page 1/2) + nav
        right_panel = ttk.Frame(main)
        right_panel.grid(row=0, column=1, sticky="nsew")
        right_panel.rowconfigure(0, weight=1)
        right_panel.rowconfigure(1, weight=0)
        right_panel.columnconfigure(0, weight=1)

        self.sidebar = ttk.Frame(right_panel)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        self.sidebar.columnconfigure(0, weight=1)

        self.page1 = ttk.Frame(self.sidebar)
        self.page2 = ttk.Frame(self.sidebar)
        for p in (self.page1, self.page2):
            p.grid(row=0, column=0, sticky="nsew")

        self._build_page1()
        self._build_page2()

        nav = ttk.Frame(right_panel, padding=(0, 10, 0, 0))
        nav.grid(row=1, column=0, sticky="ew")
        nav.columnconfigure(0, weight=1)
        nav.columnconfigure(1, weight=1)
        nav.columnconfigure(2, weight=1)

        ttk.Button(nav, text="Prev", command=self._prev_page, width=10).grid(row=0, column=0, sticky="w")
        self.page_label = ttk.Label(nav, text="Page 1 of 2")
        self.page_label.grid(row=0, column=1)
        ttk.Button(nav, text="Next", command=self._next_page, width=10).grid(row=0, column=2, sticky="e")

        self._show_page(1)

    def _build_page1(self):
        quality_box = ttk.LabelFrame(self.page1, text="Data Quality", padding=10)
        quality_box.pack(fill="x", pady=(8, 10))
        ttk.Button(quality_box, text="Run Quality Checks", command=self._run_quality).pack(fill="x")

        comp_box = ttk.LabelFrame(self.page1, text="Comparator", padding=10)
        comp_box.pack(fill="x", pady=(0, 10))
        comp_box.columnconfigure(1, weight=1)

        self._combo_row(comp_box, 0, "group_col (categorical)", "comparator.group_col")
        self._combo_row(comp_box, 1, "value_col (numeric)", "comparator.value_col")
        ttk.Button(comp_box, text="Run Comparator", command=self._run_comparator).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0)
        )

        corr_box = ttk.LabelFrame(self.page1, text="Correlation", padding=10)
        corr_box.pack(fill="x", pady=(0, 10))
        corr_box.columnconfigure(1, weight=1)

        self._combo_row(corr_box, 0, "col1 (numeric)", "correlation.col1")
        self._combo_row(corr_box, 1, "col2 (numeric)", "correlation.col2")
        ttk.Button(corr_box, text="Run Correlation", command=self._run_correlation).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0)
        )

        plot_box = ttk.LabelFrame(self.page1, text="Plot", padding=10)
        plot_box.pack(fill="x", pady=(0, 10))
        plot_box.columnconfigure(1, weight=1)

        ttk.Label(plot_box, text="plot_type").grid(row=0, column=0, sticky="w", padx=(0, 10), pady=4)
        self.vars["plot.plot_type"] = tk.StringVar(value="boxplot")
        self.widgets["plot.plot_type"] = ttk.Combobox(
            plot_box, textvariable=self.vars["plot.plot_type"], state="readonly", values=["boxplot", "scatter"]
        )
        self.widgets["plot.plot_type"].grid(row=0, column=1, sticky="ew", pady=4)

        self._combo_row(plot_box, 1, "x_col (numeric)", "plot.x_col")
        self._combo_row(plot_box, 2, "y_col (numeric)", "plot.y_col")
        self._combo_row(plot_box, 3, "group_col (categorical)", "plot.group_col")

        ttk.Button(plot_box, text="Create Plot", command=self._run_plot).grid(
            row=4, column=0, columnspan=2, sticky="ew", pady=(10, 0)
        )

    def _build_page2(self):
        pca_box = ttk.LabelFrame(self.page2, text="PCA + KMeans", padding=10)
        pca_box.pack(fill="x", pady=(8, 10))
        pca_box.columnconfigure(0, weight=1)

        ttk.Label(pca_box, text="Select numeric columns:").grid(row=0, column=0, sticky="w", pady=(0, 6))
        self.pca_list = tk.Listbox(pca_box, selectmode="multiple", height=7, exportselection=False)
        self.pca_list.grid(row=1, column=0, sticky="ew")

        ttk.Label(pca_box, text="k (clusters):").grid(row=2, column=0, sticky="w", pady=(10, 0))
        self.vars["pca.k"] = tk.StringVar(value="3")
        ttk.Entry(pca_box, textvariable=self.vars["pca.k"], width=10).grid(row=3, column=0, sticky="w")

        ttk.Label(pca_box, text="n_components:").grid(row=4, column=0, sticky="w", pady=(10, 0))
        self.vars["pca.n_components"] = tk.StringVar(value="2")
        ttk.Entry(pca_box, textvariable=self.vars["pca.n_components"], width=10).grid(row=5, column=0, sticky="w")

        ttk.Button(pca_box, text="Run PCA", command=self._run_pca).grid(row=6, column=0, sticky="ew", pady=(10, 0))

        net_box = ttk.LabelFrame(self.page2, text="Networks", padding=10)
        net_box.pack(fill="x", pady=(0, 10))

        ttk.Label(net_box, text="threshold (0–1):").grid(row=0, column=0, sticky="w")
        self.vars["networks.threshold"] = tk.StringVar(value="0.5")
        ttk.Entry(net_box, textvariable=self.vars["networks.threshold"], width=10).grid(
            row=1, column=0, sticky="w", pady=(6, 0)
        )
        ttk.Button(net_box, text="Create Network", command=self._run_networks).grid(
            row=2, column=0, sticky="ew", pady=(10, 0)
        )

        dc_box = ttk.LabelFrame(self.page2, text="Dataset Compare (A vs B)", padding=10)
        dc_box.pack(fill="x", pady=(0, 10))
        ttk.Button(dc_box, text="Compare Datasets", command=self._run_dataset_compare).pack(fill="x")

    # ---------------- paging ----------------
    def _show_page(self, n):
        if n == 1:
            self.page1.tkraise()
            self.page_index.set(1)
            self.page_label.config(text="Page 1 of 2")
        else:
            self.page2.tkraise()
            self.page_index.set(2)
            self.page_label.config(text="Page 2 of 2")

    def _next_page(self):
        self._show_page(2 if self.page_index.get() == 1 else 1)

    def _prev_page(self):
        self._show_page(1 if self.page_index.get() == 2 else 2)

    # ---------------- helpers ----------------
    def _combo_row(self, parent, row, label, key):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
        self.vars[key] = tk.StringVar(value="")
        cb = ttk.Combobox(parent, textvariable=self.vars[key], state="readonly")
        cb.grid(row=row, column=1, sticky="ew", pady=4)
        self.widgets[key] = cb

    def _log(self, msg):
        self.log.insert("end", msg + "\n")
        self.log.see("end")

    def _clear_plot(self):
        if self.current_canvas is not None:
            self.current_canvas.get_tk_widget().destroy()
            self.current_canvas = None
        self.current_fig = None

    def _show_figure(self, fig):
        self._clear_plot()
        self.current_fig = fig
        canvas = FigureCanvasTkAgg(fig, master=self.plot_tab)
        canvas.draw()
        canvas.get_tk_widget().grid(row=0, column=0, sticky="nsew")
        self.current_canvas = canvas

    def _set_combo_values(self, key, values):
        cb = self.widgets.get(key)
        if cb is None:
            return
        cb["values"] = values
        if values and not self.vars[key].get():
            self.vars[key].set(values[0])

    def _refresh_options(self):
        self._set_combo_values("comparator.group_col", self.cols_cat)
        self._set_combo_values("comparator.value_col", self.cols_num)

        self._set_combo_values("correlation.col1", self.cols_num)
        self._set_combo_values("correlation.col2", self.cols_num)

        self._set_combo_values("plot.x_col", self.cols_num)
        self._set_combo_values("plot.y_col", self.cols_num)
        self._set_combo_values("plot.group_col", self.cols_cat)

        self.pca_list.delete(0, "end")
        for c in self.cols_num:
            self.pca_list.insert("end", c)

        if self.cols_num:
            self.vars["comparator.value_col"].set(self.cols_num[0])
            self.vars["correlation.col1"].set(self.cols_num[0])
            self.vars["plot.x_col"].set(self.cols_num[0])
            if len(self.cols_num) > 1:
                self.vars["correlation.col2"].set(self.cols_num[1])
                self.vars["plot.y_col"].set(self.cols_num[1])
            else:
                self.vars["correlation.col2"].set(self.cols_num[0])
                self.vars["plot.y_col"].set(self.cols_num[0])

        if self.cols_cat:
            self.vars["comparator.group_col"].set(self.cols_cat[0])
            self.vars["plot.group_col"].set(self.cols_cat[0])

    def _require_a(self):
        if self.df_a is None:
            messagebox.showerror("Error", "Load Dataset A first.")
            return False
        return True

    # ---------------- navigation buttons ----------------
    def _go_home(self):
        self.controller.show("HomePage")

    # ---------------- file loading ----------------
    def _browse_data_a(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        try:
            df = load_data(path)
        except Exception as e:
            messagebox.showerror("Load error", str(e))
            return

        self.data_path.set(path)
        self.df_a = df
        self.btn_full_report.config(state="normal")

        self.cols_all = list(df.columns)
        self.cols_num = list(df.select_dtypes(include="number").columns)
        self.cols_cat = list(df.select_dtypes(include=["object", "string", "category", "bool"]).columns)
        if not self.cols_cat:
            self.cols_cat = [c for c in self.cols_all if c not in self.cols_num]

        self._refresh_options()
        self._log(f"Loaded Dataset A: {path}")
        self._log(f"Columns: {len(self.cols_all)} | Numeric: {len(self.cols_num)} | Categorical: {len(self.cols_cat)}")

    def _browse_data_b(self):
        path = filedialog.askopenfilename(filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not path:
            return
        try:
            df = load_data(path)
        except Exception as e:
            messagebox.showerror("Load error", str(e))
            return

        self.file_b_path.set(path)
        self.df_b = df
        self._log(f"Loaded Dataset B: {path}")

    # ---------------- actions ----------------
    def _run_quality(self):
        if not self._require_a():
            return
        self._log("Running quality checks...")
        try:
            res = run_quality(self.df_a)
            self._log(str(res.get("metrics", {})))
        except Exception as e:
            self._log(f"Quality error: {e}")
            messagebox.showerror("Quality error", str(e))

    def _run_comparator(self):
        if not self._require_a():
            return
        group_col = self.vars["comparator.group_col"].get().strip()
        value_col = self.vars["comparator.value_col"].get().strip()
        self._log("Running comparator...")
        try:
            res = compare_groups(self.df_a, group_col, value_col)
            self._log(str(res["tables"]["group_summary"]))
        except Exception as e:
            self._log(f"Comparator error: {e}")
            messagebox.showerror("Comparator error", str(e))

    def _run_correlation(self):
        if not self._require_a():
            return
        col1 = self.vars["correlation.col1"].get().strip()
        col2 = self.vars["correlation.col2"].get().strip()
        self._log("Running correlation...")
        try:
            res = compute_correlation(self.df_a, col1, col2)
            self._log(str(res["tables"]["correlation"]))
        except Exception as e:
            self._log(f"Correlation error: {e}")
            messagebox.showerror("Correlation error", str(e))

    def _run_plot(self):
        if not self._require_a():
            return

        plot_type = self.vars["plot.plot_type"].get().strip()
        x_col = self.vars["plot.x_col"].get().strip()
        y_col = self.vars["plot.y_col"].get().strip() or None
        group_col = self.vars["plot.group_col"].get().strip() or None

        self._log("Creating plot...")
        try:
            out = generate_plot(self.df_a, plot_type=plot_type, x_col=x_col, y_col=y_col, group_col=group_col)
            fig = out.get("fig")
            if fig is not None:
                self._show_figure(fig)
                self._log("Plot displayed.")
            else:
                self._log("No figure returned by generate_plot.")
        except Exception as e:
            self._log(f"Plot error: {e}")
            messagebox.showerror("Plot error", str(e))

    def _run_pca(self):
        if not self._require_a():
            return

        selected = [self.pca_list.get(i) for i in self.pca_list.curselection()]
        if len(selected) < 2:
            messagebox.showerror("Error", "Select at least 2 numeric columns for PCA.")
            return

        try:
            k = int(self.vars["pca.k"].get().strip() or "3")
            ncomp = int(self.vars["pca.n_components"].get().strip() or "2")
        except ValueError:
            messagebox.showerror("Error", "k and n_components must be integers.")
            return

        self._log("Running PCA...")
        try:
            res = pca_cluster_analysis(self.df_a, columns=selected, k=k, n_components=ncomp)
            fig = res.get("figures", {}).get("pca_cluster")
            if fig is not None:
                self._show_figure(fig)
                self._log("PCA displayed.")
            else:
                self._log("No PCA figure returned.")
        except Exception as e:
            self._log(f"PCA error: {e}")
            messagebox.showerror("PCA error", str(e))

    def _run_networks(self):
        if not self._require_a():
            return
        try:
            threshold = float(self.vars["networks.threshold"].get().strip() or "0.5")
        except ValueError:
            messagebox.showerror("Error", "threshold must be a number.")
            return

        self._log("Creating network...")
        try:
            res = run_networks(self.df_a, threshold=threshold)
            fig = res.get("figures", {}).get("network")
            if fig is not None:
                self._show_figure(fig)
                self._log("Network displayed.")
            else:
                self._log("No network figure returned.")
        except Exception as e:
            self._log(f"Networks error: {e}")
            messagebox.showerror("Networks error", str(e))

    def _run_dataset_compare(self):
        if not self._require_a():
            return
        if self.df_b is None:
            messagebox.showerror("Error", "Load Dataset B first.")
            return

        self._log("Comparing Dataset A vs Dataset B...")
        try:
            res = run_dataset_compare(self.df_a, self.df_b)
            self._log(str(res["tables"]["shared_columns"]))
            self._log(str(res["tables"]["only_in_a"]))
            self._log(str(res["tables"]["only_in_b"]))
            if res["metrics"].get("n_shared_numeric", 0) > 0:
                self._log(str(res["tables"]["shared_numeric_means"]))
        except Exception as e:
            self._log(f"Dataset compare error: {e}")
            messagebox.showerror("Dataset compare error", str(e))

    def _run_full_report(self):
        if not self._require_a():
            return

        base_out = (self.out_dir.get().strip() or "report_out")
        run_out_dir = make_run_output_dir(base_out, self.data_path.get().strip())

        self._log(f"Generating full report into: {run_out_dir}")

        try:
            results = build_full_results(self.df_a, self.df_b)
            generate_report(results, output_dir=run_out_dir)
        except Exception as e:
            self._log(f"Report error: {e}")
            messagebox.showerror("Report error", str(e))
            return

        report_path = os.path.join(run_out_dir, "report.html")
        self._log(f"Full report generated: {report_path}")
        messagebox.showinfo("Done", f"Report saved to:\n{report_path}")


if __name__ == "__main__":
    app = App()
    app.mainloop()
