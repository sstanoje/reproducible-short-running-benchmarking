#!/usr/bin/env python3
"""Generate the original Wilcoxon LaTeX tables from the published JSON reports.

Consolidated from the original wilcoxon_statistics/scripts generators.
Preserves their comparison order, rounding, labels, and output filenames.
"""
import json
import os
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]



# From generate_base_metric_tables.py
ST_COMPARISONS = [
    ("recommended vs default", r"\recommended{} vs. \default{}"),
]


MT_COMPARISONS = [
    ("recommended vs default", r"\recommended{} vs. \default{}"),
    ("recommended vs mt_recommended", r"\recommended{} vs. \mtrecommended{}"),
    ("mt_recommended vs default", r"\mtrecommended{} vs. \default{}"),
]


LANGUAGES = [
    ("managed languages", "ML"),
    ("unmanaged languages", "UL"),
]


MACHINES = [
    ("idle UMA server", r"\idealserverUMA{}"),
    ("busy UMA server", r"\busyserverUMA{}"),
    ("laptop", r"\laptop{}"),
    ("idle NUMA server", r"\idealserverNUMA{}"),
    ("busy NUMA server", r"\busyserverNUMA{}"),
]


def load_report(input_dir, filename):
    with open(os.path.join(input_dir, filename), "r") as f:
        return json.load(f)


def base_latex_value(entry):
    value = Decimal(str(entry["effect"])).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    command = r"\sig" if entry["significant"] == "yes" else r"\notsig"
    return f"{command}{{{value}}}"


def make_base_tabular(st_report, mt_report):
    lines = [
        r"\begin{tabular}{l c c c c c c c c}",
        r"  \toprule",
        r"  \multirow{3}{*}{\textbf{Machine}}",
        r"  & \multicolumn{2}{c}{\textbf{Single-threaded}}",
        r"  & \multicolumn{6}{c}{\textbf{Multi-threaded}} \\",
        r"  \cmidrule(lr){2-3}\cmidrule(lr){4-9}",
    ]

    for _, heading in ST_COMPARISONS + MT_COMPARISONS:
        lines.append(f"  & \\multicolumn{{2}}{{c}}{{\\textbf{{{heading}}}}}")
    lines[-1] += r" \\"

    lines.extend([
        r"  \cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}",
        r"  & \textbf{ML} & \textbf{UL}",
        r"  & \textbf{ML} & \textbf{UL}",
        r"  & \textbf{ML} & \textbf{UL}",
        r"  & \textbf{ML} & \textbf{UL}",
        r"  \\",
        r"  \midrule",
    ])

    for machine_key, machine_tex in MACHINES:
        values = []
        for comparison_key, _ in ST_COMPARISONS:
            for language_key, _ in LANGUAGES:
                values.append(base_latex_value(st_report[comparison_key][language_key][machine_key]))
        for comparison_key, _ in MT_COMPARISONS:
            for language_key, _ in LANGUAGES:
                values.append(base_latex_value(mt_report[comparison_key][language_key][machine_key]))

        lines.append(f"  {machine_tex}  & " + " & ".join(values) + r" \\")

    lines.extend([
        r"  \bottomrule",
        r"\end{tabular}",
    ])

    return "\n".join(lines)


def make_table(tabular, label):
    return "\n".join([
        r"\begin{table}[h!]",
        r"  \caption{}",
        rf"  \label{{{label}}}",
        r"  \centering",
        r"  \setlength{\tabcolsep}{10pt}",
        "",
        r"  \resizebox{\textwidth}{!}{%",
        tabular,
        r"  }",
        r"\end{table}",
    ])


def write_text(output_dir, filename, text):
    with open(os.path.join(output_dir, filename), "w") as f:
        f.write(text + "\n")


# From generate_st_modified_table.py and generate_mt_modified_tabulars.py
ST_MODIFIED = [
    ("recommended vs modified recommended", r"modified \recommended{} vs. \recommended{}"),
    ("default vs modified default", r"modified \default{} vs. \default{}"),
]

MT_MODIFIED = [
    ("recommended vs modified recommended", r"modified \recommended{} vs. \recommended{}"),
    ("mt_recommended vs modified mt_recommended", r"modified \mtrecommended{} vs. \mtrecommended{}"),
    ("default vs modified default", r"modified \default{} vs. \default{}"),
]

def latex_value(report, comparison_key, language_key, machine_key):
    entry = report[comparison_key][language_key][machine_key]
    value = Decimal(str(-entry["effect"])).quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP,
    )
    if value == Decimal("-0.00"):
        value = Decimal("0.00")
    command = r"\sig" if entry["significant"] == "yes" else r"\notsig"
    return f"{command}{{{value}}}"


def entry_count(report, comparison_key, language_key):
    return len(report.get(comparison_key, {}).get(language_key, {}))


def active_comparisons(comparisons, *reports):
    active = []
    expected_entries = len(MACHINES)

    for comparison_key, heading in comparisons:
        active_languages = []

        for language_key, language_heading in LANGUAGES:
            counts = [
                entry_count(report, comparison_key, language_key)
                for report in reports
            ]

            if all(count == 0 for count in counts):
                continue

            if any(count != expected_entries for count in counts):
                raise ValueError(
                    f"Comparison '{comparison_key}' / '{language_key}' is partially missing data: "
                    f"expected {expected_entries} entries per report, got {counts}"
                )

            active_languages.append((language_key, language_heading))

        if active_languages:
            active.append((comparison_key, heading, active_languages))

    return active


# From generate_st_modified_full_table.py and generate_mt_modified_full_table.py
default_configs = {'turbo_boost' : 'D-TurboBoost', 'hyper_threading' : 'D-HTreading', 'scaling_governors' : 'D+Performance',
'c_states' : 'D+C0', 'process_priority' : 'D+PriorityInc', 'pinned' : 'D+Pinned', 'heap' : 'D+FixedHeap',
'turbo_boost_scaling_governors' : 'D-TurboBoost+Performance',
'turbo_boost_scaling_governors_c_states': 'D-TurboBoost+Performance+C0'}


recommended_configs = {'turbo_boost' : 'R+TurboBoost', 'hyper_threading' : 'R+HTreading', 'scaling_governors' : r'\shortstack{R+Powersave/\\Schedutil}',
'c_states' : 'R+C0-9', 'process_priority' : 'R+PriorityDef', 'pinned' : 'R-Pinned', 'heap' : 'R-FixedHeap',
'turbo_boost_scaling_governors_c_states': r'\shortstack{R+TurboBoost+Powersave/\\Schedutil+C0-9}',
'turbo_boost_scaling_governors': r'\shortstack{R+TurboBoost+Powersave/\\Schedutil}'}


mt_recommended_configs = {'turbo_boost' : 'MTR+TurboBoost', 'scaling_governors' : r'\shortstack{MTR+Powersave/\\Schedutil}',
'c_states' : 'MTR+C0-9', 'process_priority' : 'MTR+PriorityDef', 'heap' : 'MTR-FixedHeap',
'turbo_boost_scaling_governors_c_states': r'\shortstack{MTR+TurboBoost+Powersave/\\Schedutil+C0-9}',
'turbo_boost_scaling_governors': r'\shortstack{MTR+TurboBoost+Powersave/\\Schedutil}'}


def relabel_st_comparisons(comparisons, option):
    result = []
    for comparison_key, heading, languages in comparisons:
        if comparison_key == "recommended vs modified recommended":
            heading = rf"{recommended_configs[option]} vs. \recommended{{}}"
        elif comparison_key == "default vs modified default":
            heading = rf"{default_configs[option]} vs. \default{{}}"
        result.append((comparison_key, heading, languages))
    return result


def relabel_mt_comparisons(comparisons, option):
    result = []
    for comparison_key, heading, languages in comparisons:
        if comparison_key == "recommended vs modified recommended":
            heading = rf"{recommended_configs[option]} vs. \recommended{{}}"
        elif comparison_key == "mt_recommended vs modified mt_recommended":
            heading = rf"{mt_recommended_configs.get(option, 'MT-Recommended')} vs. \mtrecommended{{}}"
        elif comparison_key == "default vs modified default":
            heading = rf"{default_configs[option]} vs. \default{{}}"
        result.append((comparison_key, heading, languages))
    return result


# From generate_st_pinned_hyper_threading_full_table.py
def relabel_comparisons(comparisons):
    return [
        (
            comparison_key,
            r"D+Pinned-HT vs. \default{}"
            if comparison_key == "default vs modified default"
            else heading,
            languages,
        )
        for comparison_key, heading, languages in comparisons
    ]


# From modified_combined_table_layout.py
def make_metric_tabular(st_report, mt_report, st_comparisons, mt_comparisons, st_latex_value, mt_latex_value, machines):
    st_column_count = sum(len(languages) for _, _, languages in st_comparisons)
    mt_column_count = sum(len(languages) for _, _, languages in mt_comparisons)
    column_count = 1 + st_column_count + mt_column_count

    lines = [
        r"\begin{tabular}{" + "l " + " ".join(["c"] * (column_count - 1)) + r"}",
        r"  \toprule",
        r"  \multirow{3}{*}{\textbf{Machine}}",
    ]

    if st_column_count:
        lines.append(f"  & \\multicolumn{{{st_column_count}}}{{c}}{{\\textbf{{Single-threaded}}}}")
    if mt_column_count:
        lines.append(f"  & \\multicolumn{{{mt_column_count}}}{{c}}{{\\textbf{{Multi-threaded}}}}")
    lines[-1] += r" \\"

    cmidrules = []
    start = 2
    if st_column_count:
        end = start + st_column_count - 1
        cmidrules.append(f"\\cmidrule(lr){{{start}-{end}}}")
        start = end + 1
    if mt_column_count:
        end = start + mt_column_count - 1
        cmidrules.append(f"\\cmidrule(lr){{{start}-{end}}}")
    lines.append("  " + "".join(cmidrules))

    for _, heading, languages in st_comparisons + mt_comparisons:
        lines.append(f"  & \\multicolumn{{{len(languages)}}}{{c}}{{\\textbf{{{heading}}}}}")
    lines[-1] += r" \\"

    cmidrules = []
    start = 2
    for _, _, languages in st_comparisons + mt_comparisons:
        end = start + len(languages) - 1
        cmidrules.append(f"\\cmidrule(lr){{{start}-{end}}}")
        start = end + 1
    lines.append("  " + "".join(cmidrules))

    headers = []
    for _, _, languages in st_comparisons + mt_comparisons:
        for _, language_heading in languages:
            headers.append(f"\\textbf{{{language_heading}}}")
    lines.extend([
        "  & " + " & ".join(headers),
        r"  \\",
        r"  \midrule",
    ])

    for machine_key, machine_tex in machines:
        values = []
        for comparison_key, _, languages in st_comparisons:
            for language_key, _ in languages:
                values.append(st_latex_value(st_report, comparison_key, language_key, machine_key))
        for comparison_key, _, languages in mt_comparisons:
            for language_key, _ in languages:
                values.append(mt_latex_value(mt_report, comparison_key, language_key, machine_key))

        lines.append(f"  {machine_tex}  & " + " & ".join(values) + r" \\")

    lines.extend([
        r"  \bottomrule",
        r"\end{tabular}",
    ])

    return "\n".join(lines)


def make_metric_table(tabular, option, metric):
    return "\n".join([
        r"\begin{table}[h!]",
        r"  \caption{}",
        rf"  \label{{tab:{metric}_modified_wilcoxon_{option}}}",
        r"  \centering",
        r"  \setlength{\tabcolsep}{10pt}",
        "",
        r"  \resizebox{\textwidth}{!}{%",
        tabular,
        r"  }",
        r"\end{table}",
    ])


def main():
    for option in ("base", *default_configs, "pinned_hyper_threading"):
        input_dir = ROOT / "wilcoxon_test_results" / option
        output_dir = ROOT / "wilcoxon_tables" / option
        output_dir.mkdir(parents=True, exist_ok=True)
        prefix = f"{option}_wilcoxon"

        for metric, suffix in (("rmads", "single_threaded"), ("times", "multi_threaded")):
            st = load_report(input_dir, f"{prefix}_{metric}_single_threaded_report.json")
            mt = load_report(input_dir, f"{prefix}_{metric}_multi_threaded_report.json")
            if option == "base":
                table = make_table(make_base_tabular(st, mt), f"tab:base_wilcoxon_{metric}")
                filename = f"{prefix}_{metric}_table.tex"
            else:
                st_cols = active_comparisons(ST_MODIFIED, st)
                mt_cols = active_comparisons(MT_MODIFIED, mt)
                if option == "pinned_hyper_threading":
                    st_cols = relabel_comparisons(st_cols)
                    mt_cols = relabel_comparisons(mt_cols)
                else:
                    st_cols = relabel_st_comparisons(st_cols, option)
                    mt_cols = relabel_mt_comparisons(mt_cols, option)
                tabular = make_metric_tabular(st, mt, st_cols, mt_cols, latex_value, latex_value, MACHINES)
                table = make_metric_table(tabular, option, "rmad" if metric == "rmads" else "time")
                # Original filenames use thread suffixes; each table contains both groups.
                filename = f"{prefix}_{suffix}_modified_table.tex"
            write_text(output_dir, filename, table)


if __name__ == "__main__":
    main()
