import os
import html
from datetime import datetime
import pandas as pd


def _esc(x):
    """HTML escape helper."""
    return html.escape(str(x)) if x is not None else "—"


def build_summary(results):
    """
    Lightweight, robust summary from whatever is available in `results`.
    Won't crash if keys/tables differ between modules.
    """
    lines = []

    # How many steps ran?
    lines.append(f"Steps in report: {len(results)}")

    # Collect warnings count
    n_warn = 0
    for res in results.values():
        n_warn += len(res.get("warnings", []) or [])
    lines.append(f"Total warnings: {n_warn}")

    # Try to summarise quality metrics if present
    dq = results.get("data_quality", {})
    dq_metrics = dq.get("metrics", {}) or {}
    if dq_metrics:
        # pick a few common things if they exist
        for k in ["n_rows", "n_cols", "missing_cells", "missing_pct", "n_duplicates"]:
            if k in dq_metrics:
                lines.append(f"Data quality: {k} = {dq_metrics[k]}")

    # Top correlations (if your correlation tables contain an r-like value)
    top_corr = []
    for step, res in results.items():
        if not step.startswith("corr_"):
            continue
        tables = res.get("tables", {}) or {}
        df = tables.get("correlation")
        if isinstance(df, pd.DataFrame) and not df.empty:
            # try common correlation column names
            for col in ["r", "corr", "correlation", "pearson_r"]:
                if col in df.columns:
                    try:
                        r = float(df[col].iloc[0])
                        top_corr.append((step, abs(r), r))
                    except Exception:
                        pass
                    break

    if top_corr:
        top_corr.sort(key=lambda x: x[1], reverse=True)
        lines.append("Top correlations (by |r|):")
        for step, _, r in top_corr[:5]:
            lines.append(f"• {step}: r = {r}")

    return lines


def generate_report(results, output_dir="report", run_info=None):

    # ------------------ setup ------------------
    os.makedirs(output_dir, exist_ok=True)
    tables_dir = os.path.join(output_dir, "tables")
    figures_dir = os.path.join(output_dir, "figures")
    os.makedirs(tables_dir, exist_ok=True)
    os.makedirs(figures_dir, exist_ok=True)

    run_info = run_info or {}
    run_info.setdefault("timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    sections = []
    manifest = []

    # ------------------ CSS ------------------
    css = """
    <style>
      body {
        font-family: Arial, sans-serif;
        margin: 40px;
        max-width: 1100px;
      }
      h1 { margin-bottom: 5px; }
      h2 { margin-top: 40px; }
      h3 { margin-top: 25px; }
      h4 { margin-top: 15px; }

      .meta, .toc, .card {
        border: 1px solid #ddd;
        border-radius: 10px;
        padding: 15px;
        margin-bottom: 25px;
      }

      .toc ul {
        margin: 0;
        padding-left: 20px;
      }

      table {
        border-collapse: collapse;
        margin: 15px 0;
        width: 100%;
      }

      th, td {
        border: 1px solid #ccc;
        padding: 6px 10px;
        text-align: left;
      }

      th {
        background-color: #f0f0f0;
      }

      img {
        max-width: 900px;
        border: 1px solid #ddd;
        border-radius: 8px;
        padding: 6px;
        background: #fafafa;
        margin-bottom: 10px;
      }

      .caption {
        font-size: 0.9em;
        color: #555;
        margin-bottom: 20px;
      }

      .muted {
        color: #666;
        font-size: 0.95em;
      }

      details > summary {
        cursor: pointer;
        font-weight: bold;
        font-size: 1.05em;
      }
    </style>
    """

    # ------------------ metadata block ------------------
    meta_rows = []
    for k, v in run_info.items():
        meta_rows.append(f"<tr><th>{_esc(k)}</th><td>{_esc(v)}</td></tr>")

    meta_html = f"""
    <div class="meta">
      <h2>Overview</h2>
      <table>
        {''.join(meta_rows)}
      </table>
    </div>
    """

    sections.append("<h1>Full Report</h1>")
    sections.append("<p>This report summarises all analyses performed using the Data Analysis Pipeline.</p>")

    sections.append(meta_html)

    # --------------------- Summary ---------------------
    sections.append(f"<p><b>Generated:</b> {pd.Timestamp.now()}</p>")

    summary_lines = build_summary(results)
    sections.append("<h2>Summary</h2>")
    sections.append("<ul>")
    for line in summary_lines:
        # bullet formatting
        if isinstance(line, str) and line.startswith("•"):
            sections.append(f"<li>{line[1:].strip()}</li>")
        else:
            sections.append(f"<li>{line}</li>")
    sections.append("</ul>")

    # ------------------ table of contents ------------------
    toc_items = []
    for step in results.keys():
        toc_items.append(f"<li><a href='#{_esc(step)}'>{_esc(step.replace('_',' ').title())}</a></li>")

    toc_html = f"""
    <div class="toc">
      <h2>Contents</h2>
      <ul>
        {''.join(toc_items)}
      </ul>
    </div>
    """

    sections.append(toc_html)

    # ------------------ normalize result schema ------------------
    def normalize(res):
        return {
            "metrics": res.get("metrics", {}) or {},
            "warnings": res.get("warnings", []) or [],
            "tables": res.get("tables", {}) or {},
            "figures": res.get("figures", {}) or {},
            "figure_captions": res.get("figure_captions", {}) or {},
            "interpretation": res.get("interpretation", []) or [],
        }

    # ------------------ sections ------------------
    for step_name, raw in results.items():
        res = normalize(raw)
        anchor = step_name

        sections.append(f"<section class='card' id='{_esc(anchor)}'>")
        sections.append(f"<details open><summary>{_esc(step_name.replace('_',' ').title())}</summary>")

        # ---- Metrics ----
        if res["metrics"]:
            sections.append("<h3>Metrics</h3><ul>")
            for k, v in res["metrics"].items():
                sections.append(f"<li><b>{_esc(k)}</b>: {_esc(v)}</li>")
            sections.append("</ul>")

        # ---- Interpretation ----
        if res["interpretation"]:
            sections.append("<h3>Interpretation</h3><ul>")
            for t in res["interpretation"]:
                sections.append(f"<li>{_esc(t)}</li>")
            sections.append("</ul>")

        # ---- Warnings ----
        if res["warnings"]:
            sections.append("<h3>Warnings</h3><ul>")
            for w in res["warnings"]:
                sections.append(f"<li>{_esc(w)}</li>")
            sections.append("</ul>")

        # ---- Tables ----
        if res["tables"]:
            sections.append("<h3>Tables</h3>")
            for name, df in res["tables"].items():
                if not isinstance(df, pd.DataFrame):
                    continue

                csv_name = f"{step_name}_{name}.csv"
                csv_path = os.path.join(tables_dir, csv_name)
                df.to_csv(csv_path, index=False)

                sections.append(f"<h4>{_esc(name)}</h4>")
                sections.append(df.to_html(index=False, border=0))
                sections.append(f"<p class='muted'>Saved as tables/{_esc(csv_name)}</p>")

                manifest.append({
                    "section": step_name,
                    "type": "table",
                    "name": name,
                    "file": f"tables/{csv_name}",
                    "caption": ""
                })

        # ---- Figures ----
        if res["figures"]:
            sections.append("<h3>Figures</h3>")
            for name, fig in res["figures"].items():
                img_name = f"{step_name}_{name}.png"
                img_path = os.path.join(figures_dir, img_name)
                fig.savefig(img_path, dpi=200, bbox_inches="tight")

                caption = res["figure_captions"].get(name, "")

                sections.append(f"<h4>{_esc(name)}</h4>")
                sections.append(f"<img src='figures/{_esc(img_name)}'>")
                if caption:
                    sections.append(f"<div class='caption'>{_esc(caption)}</div>")

                manifest.append({
                    "section": step_name,
                    "type": "figure",
                    "name": name,
                    "file": f"figures/{img_name}",
                    "caption": caption
                })

        sections.append("</details></section>")

    # ------------------ manifest CSV ------------------
    if manifest:
        pd.DataFrame(manifest).to_csv(
            os.path.join(output_dir, "report_index.csv"),
            index=False
        )

    # ------------------ write HTML ------------------
    html_doc = f"""
    <html>
    <head>
      <meta charset="utf-8">
      <title>Bioinformatics Analysis Report</title>
      {css}
    </head>
    <body>
      {''.join(sections)}
      <hr>
      <p class="muted">Report generated on {_esc(run_info.get("timestamp"))}</p>
    </body>
    </html>
    """

    report_path = os.path.join(output_dir, "report.html")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(html_doc)

    return report_path
