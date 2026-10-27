#!/usr/bin/env python3
"""Reproduce the published one-row figures from the processed benchmark summaries.

The layouts below come from the original base_one_row and one_row_modified
plotting scripts. Benchmark selection follows those figures, including their
omission of freqmine. The repo's corrected Wilcoxon analysis is separate.
"""
import json
import math
from math import isnan
from pathlib import Path
import statistics

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "figures"
MACHINES = ("idle UMA server", "busy UMA server", "laptop", "idle NUMA server", "busy NUMA server")

MULTI_BENCHMARKS = {
    "lusearch", "pmd", "sunflow", "xalan", "apparat", "tmt", "akka-uct", "finagle-http", "fj-kmeans", "future-genetic",
    "par-mnemonics", "philosophers", "reactors", "scrabble", "rx-scrabble", "scala-stm-bench7",
    "blackscholes", "bodytrack", "facesim", "ferret", "fluidanimate", "swaptions", "vips"
}

SINGLE_BENCHMARKS = {
    "fop", "luindex", "factorie", "kiama", "scalac", "scaladoc",
    "scalap", "scalariform", "scalaxb", "mnemonics", "scala-doku", "scala-kmeans",
    "datamining_correlation_correlation", "linear-algebra_blas_trmm_trmm", "linear-algebra_solvers_durbin_durbin",
    "stencils_adi_adi", "datamining_covariance_covariance", "linear-algebra_kernels_2mm_2mm",
    "linear-algebra_solvers_gramschmidt_gramschmidt", "stencils_fdtd-2d_fdtd-2d", "linear-algebra_blas_gemm_gemm",
    "linear-algebra_kernels_3mm_3mm", "linear-algebra_solvers_ludcmp_ludcmp", "stencils_heat-3d_heat-3d",
    "linear-algebra_blas_gemver_gemver", "linear-algebra_kernels_atax_atax", "linear-algebra_solvers_lu_lu",
    "stencils_jacobi-1d_jacobi-1d", "linear-algebra_blas_gesummv_gesummv", "linear-algebra_kernels_bicg_bicg",
    "linear-algebra_solvers_trisolv_trisolv", "stencils_jacobi-2d_jacobi-2d", "linear-algebra_blas_symm_symm",
    "linear-algebra_kernels_doitgen_doitgen", "medley_deriche_deriche", "stencils_seidel-2d_seidel-2d",
    "linear-algebra_blas_syr2k_syr2k", "linear-algebra_kernels_mvt_mvt", "medley_floyd-warshall_floyd-warshall",
    "linear-algebra_blas_syrk_syrk", "linear-algebra_solvers_cholesky_cholesky", "medley_nussinov_nussinov"
}

def summarize(threading, metric, setting, config):
    """Aggregate each language group separately for each machine, as in the paper."""
    benchmarks = SINGLE_BENCHMARKS if threading == "single" else MULTI_BENCHMARKS
    suites = {"managed languages": ("dacapo", "dacapo_con_scala", "renaissance"),
              "unmanaged languages": ("polyBenchC",) if threading == "single" else ("parsec",)}
    directory = "pinning" if setting == "pinned" else setting
    summaries = {}
    for group, names in suites.items():
        if setting == "heap" and group == "unmanaged languages":
            continue
        summaries[group] = {}
        for machine in MACHINES:
            environment = machine.replace(" ", "_")
            values = []
            for suite in names:
                folder = ROOT / "results" / suite / environment / (config + "_configuration_results") / directory
                files = list(folder.glob("*.json"))
                if len(files) != 1:
                    raise ValueError(f"Expected one processed JSON in {folder}, found {len(files)}")
                path = files[0]
                for row in json.loads(path.read_text()):
                    if row["benchmark"] in benchmarks:
                        values.append(row["RMAD(%)"] if metric == "rmads" else row["median"] / 1000)
            if values:
                summaries[group][machine] = (
                    {"avg": statistics.mean(values), "min": min(values), "max": max(values)}
                    if metric == "rmads" else statistics.mean(values)
                )
    return summaries


def base_rmads_multi_threaded(option, summary):
    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    plot_suite_order = ['managed languages', 'unmanaged languages']

    config_order = ['recommended', 'mt_recommended', 'default']

    CONFIG_STEP = 2.0      # horizontal spacing between configs within a suite

    INTRA_GAP   = 14.0     # distance between the two suites in a panel

    GROUP_WIDTH = 32.0     # distance between panel starts

    MARGIN      = 2.0

    CONFIG_OFFSETS = {
        'recommended':   -1.0 * CONFIG_STEP,
        'mt_recommended': 0.0,
        'default':        1.0 * CONFIG_STEP,
    }

    CFG_COLORS = {
        'recommended':   '#67BF5C',
        'mt_recommended':'#729ECE',
        'default':       '#FF9E4A',
    }

    def plot_machine(ax, machine, panel_index, summaries_by_cfg):
        """
        Match the single-thread script's x-layout:
          panel_start = panel_index * GROUP_WIDTH
          managed anchor = panel_start
          unmanaged anchor = panel_start + INTRA_GAP
          x = suite_anchor + CONFIG_OFFSETS[cfg]
        """
        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        for suite in plot_suite_order:
            suite_center = suite_anchors[suite]
            for cfg in config_order:
                summaries = summaries_by_cfg.get(cfg)
                if not summaries:
                    continue
                if suite not in summaries or machine not in summaries[suite]:
                    continue

                s = summaries[suite][machine]
                if s['avg'] != s['avg']:  # NaN guard
                    continue

                x = suite_center + CONFIG_OFFSETS[cfg]
                y = s['avg']
                yerr = [[y - s['min']], [s['max'] - y]]

                ax.errorbar(
                    x, y, yerr=yerr,
                    fmt='o',
                    markersize=7,
                    markerfacecolor=CFG_COLORS[cfg],
                    markeredgecolor='black',
                    ecolor=CFG_COLORS[cfg],
                    elinewidth=3,
                    capsize=6,
                    capthick=3,
                    color=CFG_COLORS[cfg],
                    linestyle='none',
                )

    summaries_by_cfg = {
        "recommended":    summary("base", "recommended"),
        "mt_recommended": summary("base", "mt_recommended"),
        "default":        summary("base", "default"),
    }

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    for name, idx in panel_defs:
        plot_machine(ax, name, idx, summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=20)

    xticks = []

    xticklabels = []

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL"
    }

    num_panels = len(panel_defs)

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH
        xticks.append(panel_start)
        xticklabels.append(xtick_labels_map['managed languages'])
        xticks.append(panel_start + INTRA_GAP)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    left_x  = 0 * GROUP_WIDTH + CONFIG_OFFSETS['recommended'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + MARGIN

    ax.set_xlim(left_x, right_x)

    panel_names = [name for (name, _) in panel_defs]

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes,
                ha='center', va='bottom', fontsize=20)

    config_handles = [
        Line2D([0], [0], linestyle='solid', color=CFG_COLORS['recommended'], marker='o',
               markerfacecolor=CFG_COLORS['recommended'], markeredgecolor='black', label='R'),
        Line2D([0], [0], linestyle='solid', color=CFG_COLORS['mt_recommended'], marker='o',
               markerfacecolor=CFG_COLORS['mt_recommended'], markeredgecolor='black', label='MTR'),
        Line2D([0], [0], linestyle='solid', color=CFG_COLORS['default'], marker='o',
               markerfacecolor=CFG_COLORS['default'], markeredgecolor='black', label='D'),
    ]

    fig.legend(handles=config_handles,
               loc='upper center',
               bbox_to_anchor=(0.5, 1),
               ncol=3,
               frameon=False,
               fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / ("base_rmads_multi_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def base_rmads_single_threaded(option, summary):
    plot_suite_order = ['managed languages', 'unmanaged languages']

    CONFIG_GAP  = 3.0

    INTRA_GAP   = 14.0

    GROUP_WIDTH = 32.0

    CONFIG_OFFSETS = {
        'recommended': -0.5 * CONFIG_GAP,
        'default':      0.5 * CONFIG_GAP
    }

    VARIANT_OFFSETS = {
        'base': 0.0,
    }

    def plot_machine(ax, machine, panel_index,
                     summaries_rec_base, summaries_def_base,
                     summaries_rec_modified=None, summaries_def_modified=None):
        """
        One-row layout, same as in the first script:
          x = panel_start + suite_anchor + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant]
        Here we only use 'base' variant (no modified).
        """
        cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        combos = []
        if summaries_rec_base is not None and summaries_def_base is not None:
            combos.append(('recommended', 'base', summaries_rec_base))
            combos.append(('default',     'base', summaries_def_base))
        if summaries_rec_modified is not None and summaries_def_modified is not None:
            combos.append(('recommended', 'modified', summaries_rec_modified))
            combos.append(('default',     'modified', summaries_def_modified))

        for suite in plot_suite_order:
            for cfg, variant, summaries in combos:
                if suite not in summaries:
                    continue
                if machine not in summaries[suite]:
                    continue

                s = summaries[suite][machine]
                if s['avg'] != s['avg']:  # NaN guard
                    continue

                suite_center = suite_anchors[suite]
                x = suite_center + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant]
                y = s['avg']
                yerr = [[y - s['min']], [s['max'] - y]]

                style = variant_style[variant]
                color = cfg_colors[cfg]

                err = ax.errorbar(
                    x, y, yerr=yerr,
                    fmt=style['marker'],
                    markersize=7,
                    markerfacecolor=color,
                    markeredgecolor='black',
                    ecolor=color,
                    elinewidth=3,
                    capsize=6,
                    capthick=3,
                    color=color,
                    linestyle='none',
                )

                barlinecols = err[2]
                for barcol in barlinecols:
                    if hasattr(barcol, "set_linestyle"):
                        barcol.set_linestyle(style['bar_linestyle'])
                    if hasattr(barcol, "set_color"):
                        barcol.set_color(color)

    summaries_rec = summary("base", "recommended")

    summaries_def = summary("base", "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine(
            ax,
            name,
            idx,
            summaries_rec, summaries_def
        )

    ax.set_ylabel("Single-threaded", fontsize=20)

    xticks = []

    xticklabels = []

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL"
    }

    MARGIN = 2.0

    num_panels = 5

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH
        xticks.append(panel_start)
        xticklabels.append(xtick_labels_map['managed languages'])
        xticks.append(panel_start + INTRA_GAP)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    left_x  = 0 * GROUP_WIDTH + CONFIG_OFFSETS['recommended'] + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['base'] + MARGIN

    ax.set_xlim(left_x, right_x)

    panel_names = ['idle UMA server', 'busy UMA server', 'laptop', 'idle NUMA server', 'busy NUMA server']

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes,
                ha='center', va='bottom', fontsize=20)

    cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}

    config_handles = [
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['recommended'], marker='o',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label='R'),
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['default'], marker='o',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label='D'),
    ]

    fig.legend(handles=config_handles,
               loc='upper center',
               bbox_to_anchor=(0.5, 1),
               ncol=2,
               frameon=False,
               fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / ("base_rmads_single_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def base_times_multi_threaded(option, summary):
    cfg_colors = {
        'recommended': '#67BF5C',     # green
        'mt_recommended': '#729ECE',  # blue
        'default': '#FF9E4A',         # orange
    }

    summaries_rec = summary("base", "recommended")

    summaries_mt = summary("base", "mt_recommended")

    summaries_def = summary("base", "default")

    plot_suite_order = ['managed languages', 'unmanaged languages']  # plot only these 2

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between managed and unmanaged inside a panel

    BAR_WIDTH = 0.85

    BAR_GAP   = 0.10

    BAR_CENTER_REC = - (BAR_GAP + BAR_WIDTH)

    BAR_CENTER_MT  = 0.0

    BAR_CENTER_DEF = (BAR_GAP + BAR_WIDTH)

    CONFIG_OFFSETS = {
        'recommended':    BAR_CENTER_REC,
        'mt_recommended': BAR_CENTER_MT,
        'default':        BAR_CENTER_DEF
    }

    CFG_ORDER = ['recommended', 'mt_recommended', 'default']

    def plot_machine_panel_one_row(ax, machine, panel_index, summaries_by_cfg):
        """
        One virtual panel per machine on a shared axis.
        For each suite (managed/unmanaged), draw 3 filled bars:
          recommended, mt_recommended, default
        """
        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_suite_center = panel_offset + local_x[suite]

            for cfg in CFG_ORDER:
                v = summaries_by_cfg[cfg].get(suite, {}).get(machine, float('nan'))
                if isnan(v):
                    continue

                x = x_suite_center + CONFIG_OFFSETS[cfg]
                ax.bar(
                    x, v,
                    width=BAR_WIDTH,
                    color=cfg_colors[cfg],
                    alpha=0.85,
                    zorder=1,
                )

    summaries_by_cfg = {
        "recommended": summaries_rec,
        "mt_recommended": summaries_mt,
        "default": summaries_def,
    }

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    for name, idx in panel_defs:
        plot_machine_panel_one_row(ax, name, idx, summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=20)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL",
    }

    xticks, xticklabels = [], []

    num_panels = len(panel_defs)

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5

    bar_half = BAR_WIDTH / 2.0

    left_edge = (0 * GROUP_WIDTH + local_x['managed languages']) + CONFIG_OFFSETS['recommended'] - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x['unmanaged languages']) + CONFIG_OFFSETS['default'] + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    for idx, name in enumerate([n for (n, _) in panel_defs]):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name,
                transform=ax.transAxes,
                ha='center', va='bottom', fontsize=20)

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'],    label='R'),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['mt_recommended'], label='MTR'),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],        label='D'),
    ]

    fig.legend(handles=legend_handles,
               loc='upper center', bbox_to_anchor=(0.5, 1.0),
               ncol=3, frameon=False, fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / ("base_times_multi_threaded_one_row.png"), format="png")
    plt.close(fig)


def base_times_single_threaded(option, summary):
    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    plot_suite_order = ['managed languages', 'unmanaged languages']  # no Suite aggregate anywhere

    cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}  # green / orange

    GROUP_WIDTH = 10.0   # spacing between machine panels (matches MT)

    INTRA_GAP   = 4.5    # spacing between managed and unmanaged (matches MT)

    BAR_WIDTH = 0.85     # matches MT bar width

    BAR_GAP   = 0.10     # matches MT gap between bars

    BAR_CENTER_REC = -(BAR_GAP / 2.0 + BAR_WIDTH / 2.0)  # green moved right to center-left

    BAR_CENTER_DEF = (BAR_GAP / 2.0 + BAR_WIDTH / 2.0)   # orange moved left to center-right

    def plot_machine_panel(ax, machine, panel_index, summaries_rec, summaries_def):
        """
        One virtual panel per machine on a shared axis.
        For each suite (managed/unmanaged), draw two filled bars:
          - recommended (green) at left position
          - default (orange) at right position
        Positions match MT layout (left and right of 3-bar setup)
        """
        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_center = panel_offset + local_x[suite]
            x_rec = x_center + BAR_CENTER_REC
            x_def = x_center + BAR_CENTER_DEF

            v_rec = summaries_rec[suite][machine]
            v_def = summaries_def[suite][machine]

            if not isnan(v_rec):
                ax.bar(x_rec, v_rec, width=BAR_WIDTH, color=cfg_colors['recommended'], alpha=0.85, zorder=1)
            if not isnan(v_def):
                ax.bar(x_def, v_def, width=BAR_WIDTH, color=cfg_colors['default'], alpha=0.85, zorder=1)

    summaries_rec = summary("base", "recommended")

    summaries_def = summary("base", "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    for name, idx in panel_defs:
        plot_machine_panel(ax, name, idx, summaries_rec, summaries_def)

    ax.set_ylabel("Single-threaded", fontsize=20)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL",
    }

    xticks = []

    xticklabels = []

    num_panels = len(panel_defs)

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5  # matches MT

    bar_half = BAR_WIDTH / 2.0

    left_edge = (0 * GROUP_WIDTH + local_x['managed languages']) + BAR_CENTER_REC - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x['unmanaged languages']) + BAR_CENTER_DEF + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    panel_names = [name for (name, _) in panel_defs]

    for idx, name in enumerate(panel_names):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes,
                ha='center', va='bottom', fontsize=20)

    config_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'], label='R'),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'], label='D'),
    ]

    fig.legend(handles=config_handles,
               loc='upper center', bbox_to_anchor=(0.5, 1.0),
               ncol=2, frameon=False, fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / ("base_times_single_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_rmads_multi_threaded(option, summary):
    default_configs = {'turbo_boost': 'D-TurboBoost', 'scaling_governors': 'D+Performance', 'turbo_boost_scaling_governors': 'D-TurboBoost+Performance', 'c_states': 'D+C0', 'process_priority': 'D+PriorityInc', 'turbo_boost_scaling_governors_c_states': 'D-TurboBoost+Performance+C0'}

    recommended_configs = {'turbo_boost': 'R+TurboBoost', 'scaling_governors': 'R+Powersave/Schedutil', 'turbo_boost_scaling_governors': 'R+TurboBoost+Powersave/Schedutil', 'c_states': 'R+C0-9', 'process_priority': 'R+PriorityDef', 'turbo_boost_scaling_governors_c_states': 'R+TurboBoost+Powersave/Schedutil+C0-9'}

    mt_recommended_configs = {'turbo_boost': 'MTR+TurboBoost', 'scaling_governors': 'MTR+Powersave/Schedutil', 'turbo_boost_scaling_governors': 'MTR+TurboBoost+Powersave/Schedutil', 'c_states': 'MTR+C0-9', 'process_priority': 'MTR+PriorityDef', 'turbo_boost_scaling_governors_c_states': 'MTR+TurboBoost+Powersave/Schedutil+C0-9'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    mt_recommended_config_name = mt_recommended_configs[option]

    plot_suite_order = ['managed languages', 'unmanaged languages']

    VARIANT_GAP = 2

    CONFIG_GAP = 4.0

    INTRA_GAP = 14.0

    GROUP_WIDTH = 32.0

    CONFIG_OFFSETS = {
        'recommended':    -1.0 * CONFIG_GAP,
        'mt_recommended':  0.0,
        'default':         1.0 * CONFIG_GAP
    }

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP
    }

    def plot_machine(ax, machine, panel_index, base_summaries_by_cfg, modified_summaries_by_cfg):
        cfg_order = ["recommended", "mt_recommended", "default"]
        cfg_colors = {'recommended': '#67BF5C', 'mt_recommended': '#729ECE', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        for suite in plot_suite_order:
            suite_center = suite_anchors[suite]

            for cfg in cfg_order:
                if cfg not in base_summaries_by_cfg and cfg not in modified_summaries_by_cfg: continue

                for variant in ['base', 'modified']:
                    summaries_by_cfg = base_summaries_by_cfg if variant == 'base' else modified_summaries_by_cfg
                    if cfg not in summaries_by_cfg: continue

                    summaries = summaries_by_cfg[cfg]
                    if suite not in summaries or machine not in summaries[suite]: continue

                    s = summaries[suite][machine]
                    if s['avg'] != s['avg']: continue

                    x = suite_center + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant]
                    y = s['avg']
                    yerr = [[y - s['min']], [s['max'] - y]]

                    style = variant_style[variant]
                    color = cfg_colors[cfg]

                    err = ax.errorbar(
                        x, y, yerr=yerr,
                        fmt=style['marker'], markersize=7,
                        markerfacecolor=color, markeredgecolor='black',
                        ecolor=color, elinewidth=3, capsize=6, capthick=3,
                        color=color, linestyle='none'
                    )

                    barlinecols = err[2]
                    if hasattr(barlinecols, "set_linestyle"):
                        barlinecols.set_linestyle(style['bar_linestyle'])
                        barlinecols.set_color(color)
                    else:
                        for barcol in barlinecols:
                            if hasattr(barcol, "set_linestyle"):
                                barcol.set_linestyle(style['bar_linestyle'])
                            if hasattr(barcol, "set_color"):
                                barcol.set_color(color)

    summaries_rec_base = summary("base", "recommended")

    summaries_mt_base = summary("base", "mt_recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_mt_mod = summary(option, "mt_recommended")

    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {"recommended": summaries_rec_base, "mt_recommended": summaries_mt_base, "default": summaries_def_base}

    modified_summaries_by_cfg = {"recommended": summaries_rec_mod, "mt_recommended": summaries_mt_mod, "default": summaries_def_mod}

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0), ('busy UMA server', 1), ('laptop', 2),
        ('idle NUMA server', 3), ('busy NUMA server', 4)
    ]

    for name, idx in panel_defs:
        plot_machine(ax, name, idx, base_summaries_by_cfg, modified_summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=20)

    xticks = []

    xticklabels = []

    xtick_labels_map = {"managed languages": "ML", "unmanaged languages": "UL"}

    MARGIN = 2.0

    num_panels = 5

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH

        xticks.append(panel_start)
        xticklabels.append(xtick_labels_map['managed languages'])

        xticks.append(panel_start + INTRA_GAP)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    left_x = 0 * GROUP_WIDTH + CONFIG_OFFSETS['recommended'] + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['modified'] + MARGIN

    ax.set_xlim(left_x, right_x)

    panel_names = ['idle UMA server', 'busy UMA server', 'laptop', 'idle NUMA server', 'busy NUMA server']

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes, ha='center', va='bottom', fontsize=20)

    cfg_colors = {'recommended': '#67BF5C', 'mt_recommended': '#729ECE', 'default': '#FF9E4A'}

    legend_handles = [
        Line2D([0], [0], ls='solid', c=cfg_colors['recommended'], marker='o', mfc=cfg_colors['recommended'], mec='k', label='R'),
        Line2D([0], [0], ls='dashed', c=cfg_colors['recommended'], marker='s', mfc=cfg_colors['recommended'], mec='k', label=recommended_config_name),
        Line2D([0], [0], ls='solid', c=cfg_colors['mt_recommended'], marker='o', mfc=cfg_colors['mt_recommended'], mec='k', label='MTR'),
        Line2D([0], [0], ls='dashed', c=cfg_colors['mt_recommended'], marker='s', mfc=cfg_colors['mt_recommended'], mec='k', label=mt_recommended_config_name),
        Line2D([0], [0], ls='solid', c=cfg_colors['default'], marker='o', mfc=cfg_colors['default'], mec='k', label='D'),
        Line2D([0], [0], ls='dashed', c=cfg_colors['default'], marker='s', mfc=cfg_colors['default'], mec='k', label=default_config_name),
    ]

    fig.legend(handles=legend_handles, loc='upper center', bbox_to_anchor=(0.5, 1), ncol=6, frameon=False, fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_multi_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_rmads_multi_threaded_heap(option, summary):
    option_pretty = option.replace('_', ' ')

    default_configs = {'heap': 'D+FixedHeap'}

    recommended_configs = {'heap': 'R-FixedHeap'}

    mt_recommended_configs = {'heap': 'MTR-FixedHeap'}

    recommended_config_name = recommended_configs.get(option, f"recommended {option_pretty}")

    default_config_name     = default_configs.get(option,     f"default {option_pretty}")

    mt_config_name          = mt_recommended_configs.get(option, f"mt_recommended {option_pretty}")

    VARIANT_GAP = 1.5

    INTRA_GAP   = 4.5

    GROUP_WIDTH = 24.0

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP,
    }

    def plot_machine(ax, machine, panel_index,
                     base_summaries_by_cfg,
                     modified_summaries_by_cfg):
        """
        Jedan zajednički ax.
        Za zadatu mašinu (panel_index):
          - 3 grupe: recommended, mt_recommended, default
          - u svakoj base (krug, puna) i modified (kvadrat, isprekidana)
        """

        cfg_colors = {
            'recommended':    '#67BF5C',
            'mt_recommended': '#729ECE',
            'default':        '#FF9E4A'
        }

        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH

        config_centers = {
            'recommended':    panel_start_x,
            'mt_recommended': panel_start_x + INTRA_GAP,
            'default':        panel_start_x + 2 * INTRA_GAP,
        }

        cfg_order = ['recommended', 'mt_recommended', 'default']
        cfg_order = [c for c in cfg_order if c in base_summaries_by_cfg]

        suite_key = 'managed languages'

        for cfg in cfg_order:
            for variant in ['base', 'modified']:
                summaries_by_cfg = base_summaries_by_cfg if variant == 'base' else modified_summaries_by_cfg
                if summaries_by_cfg is None or cfg not in summaries_by_cfg:
                    continue

                summaries = summaries_by_cfg[cfg]
                if suite_key not in summaries or machine not in summaries[suite_key]:
                    continue

                s = summaries[suite_key][machine]
                if math.isnan(s['avg']):
                    continue

                center = config_centers[cfg]
                x = center + VARIANT_OFFSETS[variant]
                y = s['avg']
                yerr = [[y - s['min']], [s['max'] - y]]

                style = variant_style[variant]
                color = cfg_colors[cfg]

                err = ax.errorbar(
                    x, y, yerr=yerr,
                    fmt=style['marker'],
                    markersize=7,
                    markerfacecolor=color,
                    markeredgecolor='black',
                    ecolor=color,
                    elinewidth=3,
                    capsize=6,
                    capthick=3,
                    color=color,
                    linestyle='none',
                )

                barlinecols = err[2]
                if hasattr(barlinecols, "set_linestyle"):
                    barlinecols.set_linestyle(style['bar_linestyle'])
                    barlinecols.set_color(color)
                else:
                    for barcol in barlinecols:
                        if hasattr(barcol, "set_linestyle"):
                            barcol.set_linestyle(style['bar_linestyle'])
                        if hasattr(barcol, "set_color"):
                            barcol.set_color(color)

    summaries_rec_base = summary("base", "recommended")

    summaries_mt_base = summary("base", "mt_recommended")

    summaries_def_base = summary("base", "default")

    base_summaries_by_cfg = {
        "recommended":    summaries_rec_base,
        "mt_recommended": summaries_mt_base,
        "default":        summaries_def_base
    }

    summaries_rec_mod = summary(option, "recommended")

    summaries_mt_mod = summary(option, "mt_recommended")

    summaries_def_mod = summary(option, "default")

    modified_summaries_by_cfg = {
        "recommended":    summaries_rec_mod,
        "mt_recommended": summaries_mt_mod,
        "default":        summaries_def_mod
    }

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    machine_order_plot = [
        'idle UMA server',
        'busy UMA server',
        'laptop',
        'idle NUMA server',
        'busy NUMA server',
    ]

    panel_defs_corrected = [(name, i) for i, name in enumerate(machine_order_plot)]

    for name, idx in panel_defs_corrected:
        plot_machine(
            ax,
            name,
            idx,
            base_summaries_by_cfg,
            modified_summaries_by_cfg
        )

    ax.set_ylabel("Multi-threaded", fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    xticks = []

    xticklabels = []

    num_panels = len(panel_defs_corrected)

    suite_label = "ML"

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH
        center_x = panel_start + INTRA_GAP
        xticks.append(center_x)
        xticklabels.append(suite_label)

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='x', which='major', labelsize=20)

    MARGIN = 2.0

    left_x  = 0 * GROUP_WIDTH + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + 2 * INTRA_GAP + VARIANT_OFFSETS['modified'] + MARGIN

    ax.set_xlim(left_x, right_x)

    panel_names = [name for name, _ in panel_defs_corrected]

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = panel_start + INTRA_GAP  # sredina između prve i treće grupe

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom',
            fontsize=20
        )

    cfg_colors = {
        'recommended':    '#67BF5C',
        'mt_recommended': '#729ECE',
        'default':        '#FF9E4A'
    }

    legend_handles = [
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['recommended'], marker='o',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label='R'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['recommended'], marker='s',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label=recommended_config_name),
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['mt_recommended'], marker='o',
               markerfacecolor=cfg_colors['mt_recommended'],
               markeredgecolor='black', label='MTR'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['mt_recommended'], marker='s',
               markerfacecolor=cfg_colors['mt_recommended'],
               markeredgecolor='black', label=mt_config_name),
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['default'], marker='o',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label='D'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['default'], marker='s',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label=default_config_name),
    ]

    fig.legend(
        handles=legend_handles,
        loc='upper center',
        bbox_to_anchor=(0.5, 1.0),
        ncol=6,
        frameon=False,
        fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_multi_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_rmads_multi_threaded_two_configs(option, summary):
    default_configs = {'hyper_threading': 'D-HTreading', 'pinned': 'D+Pinned'}

    recommended_configs = {'hyper_threading': 'R+HTreading', 'pinned': 'R-Pinned'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    plot_suite_order = ['managed languages', 'unmanaged languages']

    VARIANT_GAP = 2

    CONFIG_GAP = 4.0

    INTRA_GAP = 14.0

    GROUP_WIDTH = 32.0

    CONFIG_OFFSETS = {
        'recommended':    -0.5 * CONFIG_GAP,
        'default':         0.5 * CONFIG_GAP
    }

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP
    }

    def plot_machine(ax, machine, panel_index, base_summaries_by_cfg, modified_summaries_by_cfg):
        cfg_order = ["recommended", "default"]
        cfg_colors = {'recommended': '#67BF5C', 'mt_recommended': '#729ECE', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        for suite in plot_suite_order:
            suite_center = suite_anchors[suite]

            for cfg in cfg_order:
                if cfg not in base_summaries_by_cfg and cfg not in modified_summaries_by_cfg: continue

                for variant in ['base', 'modified']:
                    summaries_by_cfg = base_summaries_by_cfg if variant == 'base' else modified_summaries_by_cfg
                    if cfg not in summaries_by_cfg: continue

                    summaries = summaries_by_cfg[cfg]
                    if suite not in summaries or machine not in summaries[suite]: continue

                    s = summaries[suite][machine]
                    if s['avg'] != s['avg']: continue

                    x = suite_center + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant]
                    y = s['avg']
                    yerr = [[y - s['min']], [s['max'] - y]]

                    style = variant_style[variant]
                    color = cfg_colors[cfg]

                    err = ax.errorbar(
                        x, y, yerr=yerr,
                        fmt=style['marker'], markersize=7,
                        markerfacecolor=color, markeredgecolor='black',
                        ecolor=color, elinewidth=3, capsize=6, capthick=3,
                        color=color, linestyle='none'
                    )

                    barlinecols = err[2]
                    if hasattr(barlinecols, "set_linestyle"):
                        barlinecols.set_linestyle(style['bar_linestyle'])
                        barlinecols.set_color(color)
                    else:
                        for barcol in barlinecols:
                            if hasattr(barcol, "set_linestyle"):
                                barcol.set_linestyle(style['bar_linestyle'])
                            if hasattr(barcol, "set_color"):
                                barcol.set_color(color)

    summaries_rec_base = summary("base", "recommended")


    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")


    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {"recommended": summaries_rec_base, "default": summaries_def_base}

    modified_summaries_by_cfg = {"recommended": summaries_rec_mod, "default": summaries_def_mod}

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0), ('busy UMA server', 1), ('laptop', 2),
        ('idle NUMA server', 3), ('busy NUMA server', 4)
    ]

    for name, idx in panel_defs:
        plot_machine(ax, name, idx, base_summaries_by_cfg, modified_summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=20)

    xticks = []

    xticklabels = []

    xtick_labels_map = {"managed languages": "ML", "unmanaged languages": "UL"}

    MARGIN = 2.0

    num_panels = 5

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH

        xticks.append(panel_start)
        xticklabels.append(xtick_labels_map['managed languages'])

        xticks.append(panel_start + INTRA_GAP)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    left_x = 0 * GROUP_WIDTH + CONFIG_OFFSETS['recommended'] + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['modified'] + MARGIN

    ax.set_xlim(left_x, right_x)

    panel_names = ['idle UMA server', 'busy UMA server', 'laptop', 'idle NUMA server', 'busy NUMA server']

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes, ha='center', va='bottom', fontsize=20)

    cfg_colors = {'recommended': '#67BF5C', 'mt_recommended': '#729ECE', 'default': '#FF9E4A'}

    legend_handles = [
        Line2D([0], [0], ls='solid', c=cfg_colors['recommended'], marker='o', mfc=cfg_colors['recommended'], mec='k', label='R'),
        Line2D([0], [0], ls='dashed', c=cfg_colors['recommended'], marker='s', mfc=cfg_colors['recommended'], mec='k', label=recommended_config_name),
        Line2D([0], [0], ls='solid', c=cfg_colors['default'], marker='o', mfc=cfg_colors['default'], mec='k', label='D'),
        Line2D([0], [0], ls='dashed', c=cfg_colors['default'], marker='s', mfc=cfg_colors['default'], mec='k', label=default_config_name),
    ]

    fig.legend(handles=legend_handles, loc='upper center', bbox_to_anchor=(0.5, 1), ncol=6, frameon=False, fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_multi_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_rmads_multi_threaded_pinned_hyper_threading(option, summary):
    default_configs = {'pinned_hyper_threading': 'D+Pinned-HThreading'}

    default_config_name = default_configs[option]

    plot_suite_order = ['managed languages', 'unmanaged languages']

    VARIANT_GAP = 2

    INTRA_GAP = 14.0

    GROUP_WIDTH = 32.0

    CONFIG_OFFSETS = {
        'default': 0.0
    }

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP
    }

    def plot_machine(ax, machine, panel_index, base_summaries_by_cfg, modified_summaries_by_cfg):
        cfg_order = ["default"]
        cfg_colors = {'recommended': '#67BF5C', 'mt_recommended': '#729ECE', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        for suite in plot_suite_order:
            suite_center = suite_anchors[suite]

            for cfg in cfg_order:
                if cfg not in base_summaries_by_cfg and cfg not in modified_summaries_by_cfg: continue

                for variant in ['base', 'modified']:
                    summaries_by_cfg = base_summaries_by_cfg if variant == 'base' else modified_summaries_by_cfg
                    if cfg not in summaries_by_cfg: continue

                    summaries = summaries_by_cfg[cfg]
                    if suite not in summaries or machine not in summaries[suite]: continue

                    s = summaries[suite][machine]
                    if s['avg'] != s['avg']: continue

                    x = suite_center + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant]
                    y = s['avg']
                    yerr = [[y - s['min']], [s['max'] - y]]

                    style = variant_style[variant]
                    color = cfg_colors[cfg]

                    err = ax.errorbar(
                        x, y, yerr=yerr,
                        fmt=style['marker'], markersize=7,
                        markerfacecolor=color, markeredgecolor='black',
                        ecolor=color, elinewidth=3, capsize=6, capthick=3,
                        color=color, linestyle='none'
                    )

                    barlinecols = err[2]
                    if hasattr(barlinecols, "set_linestyle"):
                        barlinecols.set_linestyle(style['bar_linestyle'])
                        barlinecols.set_color(color)
                    else:
                        for barcol in barlinecols:
                            if hasattr(barcol, "set_linestyle"):
                                barcol.set_linestyle(style['bar_linestyle'])
                            if hasattr(barcol, "set_color"):
                                barcol.set_color(color)

    summaries_def_base = summary("base", "default")

    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {"default": summaries_def_base}

    modified_summaries_by_cfg = {"default": summaries_def_mod}

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0), ('busy UMA server', 1), ('laptop', 2),
        ('idle NUMA server', 3), ('busy NUMA server', 4)
    ]

    for name, idx in panel_defs:
        plot_machine(ax, name, idx, base_summaries_by_cfg, modified_summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=20)

    xticks = []

    xticklabels = []

    xtick_labels_map = {"managed languages": "ML", "unmanaged languages": "UL"}

    MARGIN = 2.0

    num_panels = 5

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH

        xticks.append(panel_start)
        xticklabels.append(xtick_labels_map['managed languages'])

        xticks.append(panel_start + INTRA_GAP)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    left_x = 0 * GROUP_WIDTH + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['modified'] + MARGIN

    ax.set_xlim(left_x, right_x)

    panel_names = ['idle UMA server', 'busy UMA server', 'laptop', 'idle NUMA server', 'busy NUMA server']

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes, ha='center', va='bottom', fontsize=20)

    cfg_colors = {'recommended': '#67BF5C', 'mt_recommended': '#729ECE', 'default': '#FF9E4A'}

    legend_handles = [
        Line2D([0], [0], ls='solid', c=cfg_colors['default'], marker='o', mfc=cfg_colors['default'], mec='k', label='D'),
        Line2D([0], [0], ls='dashed', c=cfg_colors['default'], marker='s', mfc=cfg_colors['default'], mec='k', label=default_config_name),
    ]

    fig.legend(handles=legend_handles, loc='upper center', bbox_to_anchor=(0.5, 1), ncol=2, frameon=False, fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_multi_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_rmads_single_threaded(option, summary):
    ALIGN_TO_MT = True

    ALIGN_TARGET_YLABEL = "Multi-threaded"

    ALIGN_FACTOR = 1.0   # tweak 0.8..1.2 if you need a tiny manual nudge

    X_SHIFT = 0.0

    default_configs = {'turbo_boost': 'D-TurboBoost', 'scaling_governors': 'D+Performance', 'turbo_boost_scaling_governors': 'D-TurboBoost+Performance', 'c_states': 'D+C0', 'hyper_threading': 'D-HTreading', 'pinned': 'D+Pinned', 'process_priority': 'D+PriorityInc', 'turbo_boost_scaling_governors_c_states': 'D-TurboBoost+Performance+C0'}

    recommended_configs = {'turbo_boost': 'R+TurboBoost', 'scaling_governors': 'R+Powersave/Schedutil', 'turbo_boost_scaling_governors': 'R+TurboBoost+Powersave/Schedutil', 'c_states': 'R+C0-9', 'hyper_threading': 'R+HTreading', 'pinned': 'R-Pinned', 'process_priority': 'R+PriorityDef', 'turbo_boost_scaling_governors_c_states': 'R+TurboBoost+Powersave/Schedutil+C0-9'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    plot_suite_order = ['managed languages', 'unmanaged languages']

    VARIANT_GAP = 2

    CONFIG_GAP  = 4.0

    INTRA_GAP   = 14.0

    GROUP_WIDTH = 32.0

    CONFIG_OFFSETS = {
        'recommended': -0.5 * CONFIG_GAP,
        'default':      0.5 * CONFIG_GAP
    }

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP
    }

    def compute_xshift_data(fig, ax, current_label: str, target_label: str) -> float:
        """
        Measure how much more the target y-label would extend to the left (in pixels),
        convert to data-units, and return a shift that we can add to x-values.
        This keeps bbox_inches="tight" unchanged (no shrinking in LaTeX), but moves
        internal content right for alignment.
        """
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()

        ylab = ax.yaxis.get_label()
        old = ylab.get_text()

        ylab.set_text(current_label)
        fig.canvas.draw()
        bb_cur = ylab.get_window_extent(renderer)

        ylab.set_text(target_label)
        fig.canvas.draw()
        bb_tgt = ylab.get_window_extent(renderer)

        ylab.set_text(old)
        fig.canvas.draw()

        delta_px = bb_cur.x0 - bb_tgt.x0  # >0 => need shift right
        x0, x1 = ax.get_xlim()
        data_per_px = (x1 - x0) / ax.bbox.width
        return delta_px * data_per_px

    def plot_machine(ax, machine, panel_index,
                     summaries_rec_base, summaries_def_base,
                     summaries_rec_modified=None, summaries_def_modified=None):
        """
        Same layout spacing as MT script:
          x = panel_start + suite_anchor + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant] + X_SHIFT
        """
        cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        combos = []
        if summaries_rec_base is not None and summaries_def_base is not None:
            combos.append(('recommended', 'base', summaries_rec_base))
            combos.append(('default',     'base', summaries_def_base))
        if summaries_rec_modified is not None and summaries_def_modified is not None:
            combos.append(('recommended', 'modified', summaries_rec_modified))
            combos.append(('default',     'modified', summaries_def_modified))

        for suite in plot_suite_order:
            suite_center = suite_anchors[suite]

            for cfg, variant, summaries in combos:
                if suite not in summaries:
                    continue
                if machine not in summaries[suite]:
                    continue

                s = summaries[suite][machine]
                if s['avg'] != s['avg']:
                    continue

                x = suite_center + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant] + X_SHIFT
                y = s['avg']
                yerr = [[y - s['min']], [s['max'] - y]]

                style = variant_style[variant]
                color = cfg_colors[cfg]

                err = ax.errorbar(
                    x, y, yerr=yerr,
                    fmt=style['marker'],
                    markersize=7,
                    markerfacecolor=color,
                    markeredgecolor='black',
                    ecolor=color,
                    elinewidth=3,
                    capsize=6,
                    capthick=3,
                    color=color,
                    linestyle='none',
                )

                barlinecols = err[2]
                for barcol in barlinecols:
                    if hasattr(barcol, "set_linestyle"):
                        barcol.set_linestyle(style['bar_linestyle'])
                    if hasattr(barcol, "set_color"):
                        barcol.set_color(color)

    summaries_rec_base = summary("base", "recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_modified = summary(option, "recommended")

    summaries_def_modified = summary(option, "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    MARGIN = 2.0

    num_panels = 5

    left_x  = 0 * GROUP_WIDTH + CONFIG_OFFSETS['recommended'] + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['modified'] + MARGIN

    ax.set_xlim(left_x, right_x)

    ax.set_ylabel("Single-threaded", fontsize=20)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    if ALIGN_TO_MT:
        X_SHIFT = ALIGN_FACTOR * compute_xshift_data(
            fig, ax,
            current_label="Single-threaded",
            target_label=ALIGN_TARGET_YLABEL
        )
    else:
        X_SHIFT = 0.0

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine(
            ax,
            name,
            idx,
            summaries_rec_base, summaries_def_base,
            summaries_rec_modified, summaries_def_modified
        )

    xticks = []

    xticklabels = []

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL"
    }

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH
        xticks.append(panel_start + X_SHIFT)
        xticklabels.append(xtick_labels_map['managed languages'])
        xticks.append(panel_start + INTRA_GAP + X_SHIFT)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    panel_names = ['idle UMA server', 'busy UMA server', 'laptop', 'idle NUMA server', 'busy NUMA server']

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0 + X_SHIFT

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes, ha='center', va='bottom', fontsize=20)

    cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}

    config_handles = [
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['recommended'], marker='o',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label='R'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['recommended'], marker='s',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label=recommended_config_name),
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['default'], marker='o',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label='D'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['default'], marker='s',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label=default_config_name),
    ]

    fig.legend(handles=config_handles,
               loc='upper center',
               bbox_to_anchor=(0.5, 1),
               ncol=4,
               frameon=False,
               fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_single_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_rmads_single_threaded_heap(option, summary):
    default_configs = {'heap': 'D+FixedHeap'}

    recommended_configs = {'heap': 'R-FixedHeap'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    VARIANT_GAP = 2

    INTRA_GAP   = 6.0   # TIGHTER: Keeps Recommended/Default points close (Requested)

    GROUP_WIDTH = 32.0  # ORIGINAL: Keeps machine panels widely spaced

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP,
    }

    def plot_machine(ax, machine, panel_index,
                     summaries_rec_base, summaries_def_base,
                     summaries_rec_modified=None, summaries_def_modified=None):
        """
        Plots the RMAD stats for one machine panel on the shared axis.
        """

        cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH

        config_centers = {
            'recommended': panel_start_x,
            'default':     panel_start_x + INTRA_GAP,
        }

        combos = []
        if summaries_rec_base is not None and summaries_def_base is not None:
            combos.append(('recommended', 'base', summaries_rec_base))
            combos.append(('default',     'base', summaries_def_base))
        if summaries_rec_modified is not None and summaries_def_modified is not None:
            combos.append(('recommended', 'modified', summaries_rec_modified))
            combos.append(('default',     'modified', summaries_def_modified))

        suite_key = 'managed languages'

        for cfg, variant, summaries in combos:
            if suite_key not in summaries:
                continue
            if machine not in summaries[suite_key]:
                continue

            s = summaries[suite_key][machine]
            if math.isnan(s['avg']):
                continue

            center = config_centers[cfg]
            x = center + VARIANT_OFFSETS[variant]
            y = s['avg']

            yerr_val = max(0, y - s['min']), max(0, s['max'] - y)
            yerr = [[yerr_val[0]], [yerr_val[1]]]

            style = variant_style[variant]
            color = cfg_colors[cfg]

            err = ax.errorbar(
                x, y, yerr=yerr,
                fmt=style['marker'],
                markersize=7,
                markerfacecolor=color,
                markeredgecolor='black',
                ecolor=color,
                elinewidth=3,
                capsize=6,
                capthick=3,
                color=color,
                linestyle='none',
            )

            barlinecols = err[2]
            if hasattr(barlinecols, "set_linestyle"):
                barlinecols.set_linestyle(style['bar_linestyle'])
                barlinecols.set_color(color)
            else:
                for barcol in barlinecols:
                    if hasattr(barcol, "set_linestyle"):
                        barcol.set_linestyle(style['bar_linestyle'])
                    if hasattr(barcol, "set_color"):
                        barcol.set_color(color)

    summaries_rec_base = summary("base", "recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_modified = summary(option, "recommended")

    summaries_def_modified = summary(option, "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine(
            ax,
            name,
            idx,
            summaries_rec_base, summaries_def_base,
            summaries_rec_modified, summaries_def_modified
        )

    ax.set_ylabel("Single-threaded", fontsize=20)

    ax.tick_params(axis='y', which='major', labelsize=20)

    xticks = []

    xticklabels = []

    num_panels = len(panel_defs)

    suite_label = "ML"

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH
        center_x = panel_start + (INTRA_GAP / 2.0)
        xticks.append(center_x)
        xticklabels.append(suite_label)

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='x', which='major', labelsize=20)

    MARGIN = 2.0

    left_edge_data = 0 * GROUP_WIDTH + VARIANT_OFFSETS['base']

    right_edge_data = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + VARIANT_OFFSETS['modified']

    ax.set_xlim(left_edge_data - MARGIN, right_edge_data + MARGIN)

    panel_names = [name for name, _ in panel_defs]

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = panel_start + (INTRA_GAP / 2.0)

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))

        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom',
            fontsize=20
        )

    cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}

    config_handles = [
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['recommended'], marker='o',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label='R'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['recommended'], marker='s',
               markerfacecolor=cfg_colors['recommended'],
               markeredgecolor='black', label=recommended_config_name),
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['default'], marker='o',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label='D'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['default'], marker='s',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label=default_config_name),
    ]

    fig.legend(
        handles=config_handles,
        loc='upper center',
        bbox_to_anchor=(0.5, 1.0),
        ncol=4,
        frameon=False,
        fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_single_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_rmads_single_threaded_pinned_hyper_threading(option, summary):
    ALIGN_TO_MT = True

    ALIGN_TARGET_YLABEL = "Multi-threaded"

    ALIGN_FACTOR = 1.0   # tweak 0.8..1.2 if you need a tiny manual nudge

    X_SHIFT = 0.0

    default_configs = {'pinned_hyper_threading': 'D+PinnedHT'}

    default_config_name = default_configs[option]

    plot_suite_order = ['managed languages', 'unmanaged languages']

    VARIANT_GAP = 2

    INTRA_GAP   = 14.0

    GROUP_WIDTH = 32.0

    CONFIG_OFFSETS = {
        'default': 0.0
    }

    VARIANT_OFFSETS = {
        'base':     -0.5 * VARIANT_GAP,
        'modified':  0.5 * VARIANT_GAP
    }

    def compute_xshift_data(fig, ax, current_label: str, target_label: str) -> float:
        """
        Measure how much more the target y-label would extend to the left (in pixels),
        convert to data-units, and return a shift that we can add to x-values.
        This keeps bbox_inches="tight" unchanged (no shrinking in LaTeX), but moves
        internal content right for alignment.
        """
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()

        ylab = ax.yaxis.get_label()
        old = ylab.get_text()

        ylab.set_text(current_label)
        fig.canvas.draw()
        bb_cur = ylab.get_window_extent(renderer)

        ylab.set_text(target_label)
        fig.canvas.draw()
        bb_tgt = ylab.get_window_extent(renderer)

        ylab.set_text(old)
        fig.canvas.draw()

        delta_px = bb_cur.x0 - bb_tgt.x0  # >0 => need shift right
        x0, x1 = ax.get_xlim()
        data_per_px = (x1 - x0) / ax.bbox.width
        return delta_px * data_per_px

    def plot_machine(ax, machine, panel_index,
                     summaries_rec_base, summaries_def_base,
                     summaries_rec_modified=None, summaries_def_modified=None):
        """
        Same layout spacing as MT script:
          x = panel_start + suite_anchor + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant] + X_SHIFT
        """
        cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}
        variant_style = {
            'base':     {'marker': 'o', 'bar_linestyle': 'solid'},
            'modified': {'marker': 's', 'bar_linestyle': 'dashed'},
        }

        panel_start_x = panel_index * GROUP_WIDTH
        suite_anchors = {
            'managed languages':   panel_start_x,
            'unmanaged languages': panel_start_x + INTRA_GAP
        }

        combos = [
            ('default', 'base', summaries_def_base),
            ('default', 'modified', summaries_def_modified),
        ]

        for suite in plot_suite_order:
            suite_center = suite_anchors[suite]

            for cfg, variant, summaries in combos:
                if suite not in summaries:
                    continue
                if machine not in summaries[suite]:
                    continue

                s = summaries[suite][machine]
                if s['avg'] != s['avg']:
                    continue

                x = suite_center + CONFIG_OFFSETS[cfg] + VARIANT_OFFSETS[variant] + X_SHIFT
                y = s['avg']
                yerr = [[y - s['min']], [s['max'] - y]]

                style = variant_style[variant]
                color = cfg_colors[cfg]

                err = ax.errorbar(
                    x, y, yerr=yerr,
                    fmt=style['marker'],
                    markersize=7,
                    markerfacecolor=color,
                    markeredgecolor='black',
                    ecolor=color,
                    elinewidth=3,
                    capsize=6,
                    capthick=3,
                    color=color,
                    linestyle='none',
                )

                barlinecols = err[2]
                for barcol in barlinecols:
                    if hasattr(barcol, "set_linestyle"):
                        barcol.set_linestyle(style['bar_linestyle'])
                    if hasattr(barcol, "set_color"):
                        barcol.set_color(color)

    summaries_def_base = summary("base", "default")

    summaries_def_modified = summary(option, "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    MARGIN = 2.0

    num_panels = 5

    left_x  = 0 * GROUP_WIDTH + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['base'] - MARGIN

    right_x = (num_panels - 1) * GROUP_WIDTH + INTRA_GAP + CONFIG_OFFSETS['default'] + VARIANT_OFFSETS['modified'] + MARGIN

    ax.set_xlim(left_x, right_x)

    ax.set_ylabel("Single-threaded", fontsize=20)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    if ALIGN_TO_MT:
        X_SHIFT = ALIGN_FACTOR * compute_xshift_data(
            fig, ax,
            current_label="Single-threaded",
            target_label=ALIGN_TARGET_YLABEL
        )
    else:
        X_SHIFT = 0.0

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine(
            ax,
            name,
            idx,
            None, summaries_def_base,
            None, summaries_def_modified
        )

    xticks = []

    xticklabels = []

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL"
    }

    for panel_index in range(num_panels):
        panel_start = panel_index * GROUP_WIDTH
        xticks.append(panel_start + X_SHIFT)
        xticklabels.append(xtick_labels_map['managed languages'])
        xticks.append(panel_start + INTRA_GAP + X_SHIFT)
        xticklabels.append(xtick_labels_map['unmanaged languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    panel_names = ['idle UMA server', 'busy UMA server', 'laptop', 'idle NUMA server', 'busy NUMA server']

    for idx, name in enumerate(panel_names):
        panel_start = idx * GROUP_WIDTH
        center_x_data = (panel_start + (panel_start + INTRA_GAP)) / 2.0 + X_SHIFT

        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes, ha='center', va='bottom', fontsize=20)

    cfg_colors = {'recommended': '#67BF5C', 'default': '#FF9E4A'}

    config_handles = [
        Line2D([0], [0],
               linestyle='solid', color=cfg_colors['default'], marker='o',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label='D'),
        Line2D([0], [0],
               linestyle='dashed', color=cfg_colors['default'], marker='s',
               markerfacecolor=cfg_colors['default'],
               markeredgecolor='black', label=default_config_name),
    ]

    fig.legend(handles=config_handles,
               loc='upper center',
               bbox_to_anchor=(0.5, 1),
               ncol=2,
               frameon=False,
               fontsize=18)

    plt.subplots_adjust(top=0.82, bottom=0.22)

    fig.savefig(OUTPUT / (option + "_rmads_single_threaded_one_row.png"), format="png", bbox_inches="tight")
    plt.close(fig)


def modified_times_multi_threaded(option, summary):
    default_configs = {'turbo_boost': 'D-TurboBoost', 'scaling_governors': 'D+Performance', 'turbo_boost_scaling_governors': 'D-TurboBoost+Performance', 'c_states': 'D+C0', 'process_priority': 'D+PriorityInc', 'turbo_boost_scaling_governors_c_states': 'D-TurboBoost+Performance+C0'}

    recommended_configs = {'turbo_boost': 'R+TurboBoost', 'scaling_governors': 'R+Powersave/Schedutil', 'turbo_boost_scaling_governors': 'R+TurboBoost+Powersave/Schedutil', 'c_states': 'R+C0-9', 'process_priority': 'R+PriorityDef', 'turbo_boost_scaling_governors_c_states': 'R+TurboBoost+Powersave/Schedutil+C0-9'}

    mt_recommended_configs = {'turbo_boost': 'MTR+TurboBoost', 'scaling_governors': 'MTR+Powersave/Schedutil', 'turbo_boost_scaling_governors': 'MTR+TurboBoost+Powersave/Schedutil', 'c_states': 'MTR+C0-9', 'process_priority': 'MTR+PriorityDef', 'turbo_boost_scaling_governors_c_states': 'MTR+TurboBoost+Powersave/Schedutil+C0-9'}

    default_config_name = default_configs.get(option, 'Default')

    recommended_config_name = recommended_configs.get(option, 'Recommended')

    mt_recommended_config_name = mt_recommended_configs.get(option, 'MT-Recommended')

    cfg_colors = {
        'recommended':    '#67BF5C',
        'mt_recommended': '#729ECE',
        'default':        '#FF9E4A',
    }

    plot_suite_order = ['managed languages', 'unmanaged languages']

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between managed and unmanaged inside a panel

    BAR_WIDTH = 0.85

    BAR_GAP   = 0.10

    CONFIG_OFFSETS = {
        'recommended':    -(BAR_WIDTH + BAR_GAP),
        'mt_recommended': 0.0,
        'default':        (BAR_WIDTH + BAR_GAP),
    }

    def plot_machine_panel(ax, machine, panel_index, summaries_base, summaries_mod):
        cfg_order = ["recommended", "mt_recommended", "default"]

        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_suite_center = panel_offset + local_x[suite]

            for cfg in cfg_order:
                x = x_suite_center + CONFIG_OFFSETS[cfg]

                val_mod  = summaries_mod.get(cfg, {}).get(suite, {}).get(machine, float('nan'))
                val_base = summaries_base.get(cfg, {}).get(suite, {}).get(machine, float('nan'))

                if not isnan(val_mod):
                    ax.bar(
                        x, val_mod,
                        width=BAR_WIDTH,
                        color=cfg_colors[cfg],
                        alpha=0.8,
                        zorder=1,
                    )

                if not isnan(val_base):
                    ax.bar(
                        x, val_base,
                        width=BAR_WIDTH,
                        fill=False,
                        linewidth=1.1,
                        linestyle='--',
                        edgecolor='black',
                        zorder=2,
                    )

    summaries_rec_base = summary("base", "recommended")

    summaries_mt_base = summary("base", "mt_recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_mt_mod = summary(option, "mt_recommended")

    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {
        "recommended": summaries_rec_base,
        "mt_recommended": summaries_mt_base,
        "default": summaries_def_base
    }

    modified_summaries_by_cfg = {
        "recommended": summaries_rec_mod,
        "mt_recommended": summaries_mt_mod,
        "default": summaries_def_mod
    }

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine_panel(ax, name, idx, base_summaries_by_cfg, modified_summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=20)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {"managed languages": "ML", "unmanaged languages": "UL"}

    xticks, xticklabels = [], []

    num_panels = len(panel_defs)

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5

    bar_half = BAR_WIDTH / 2.0

    left_edge = (0 * GROUP_WIDTH + local_x['managed languages']) + CONFIG_OFFSETS['recommended'] - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x['unmanaged languages']) + CONFIG_OFFSETS['default'] + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    for idx, name in enumerate([n for (n, _) in panel_defs]):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom',
            fontsize=20
        )

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'],    label=recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['mt_recommended'], label=mt_recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],        label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, edgecolor='black', linestyle='--', label='base'),
    ]

    fig.legend(
        handles=legend_handles,
        loc='upper center',
        bbox_to_anchor=(0.5, 1.0),
        ncol=4,
        frameon=False,
        fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / (option + "_times_multi_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_multi_threaded_heap(option, summary):
    default_configs = {'heap': 'D+FixedHeap'}

    recommended_configs = {'heap': 'R-FixedHeap'}

    mt_recommended_configs = {'heap': 'MTR-FixedHeap'}

    default_config_name = default_configs.get(option, 'Default Config')

    recommended_config_name = recommended_configs.get(option, 'Recommended Config')

    mt_recommended_config_name = mt_recommended_configs.get(option, 'MT_Rec Config')

    cfg_colors = {
        'recommended':    '#67BF5C',
        'mt_recommended': '#729ECE',
        'default':        '#FF9E4A',
    }

    machine_order = [
        'idle UMA server',
        'busy UMA server',
        'laptop',
        'idle NUMA server',
        'busy NUMA server',
    ]

    plot_suite_order  = ['managed languages']

    GROUP_WIDTH = 10.0   # spacing between machine panels

    BAR_WIDTH = 0.85

    BAR_GAP   = 0.10

    BAR_CENTER_REC = -(BAR_WIDTH + BAR_GAP)

    BAR_CENTER_MT  = 0.0

    BAR_CENTER_DEF =  (BAR_WIDTH + BAR_GAP)

    offsets = {
        'recommended':    BAR_CENTER_REC,
        'mt_recommended': BAR_CENTER_MT,
        'default':        BAR_CENTER_DEF,
    }

    def compute_across_machines_avg(summary_by_suite):
        out = {}
        for suite in plot_suite_order:
            vals = []
            suite_map = summary_by_suite.get(suite, {})
            for m in machine_order:
                v = suite_map.get(m, float('nan'))
                if not isnan(v):
                    vals.append(v)
            out[suite] = statistics.mean(vals) if vals else float('nan')
        return out

    def plot_machine_panel(
        ax,
        machine,
        panel_index,
        summaries_rec_base, summaries_mt_base, summaries_def_base,
        summaries_rec_mod,  summaries_mt_mod,  summaries_def_mod
    ):
        """
        Plots the bars for a single "virtual panel" (machine) on the shared axis.
        Handles 3 configuration modes.
        """
        panel_offset = panel_index * GROUP_WIDTH

        suite = plot_suite_order[0]
        x_center = panel_offset

        configs_to_plot = [
            ('recommended',    summaries_rec_mod,  summaries_rec_base),
            ('mt_recommended', summaries_mt_mod,   summaries_mt_base),
            ('default',        summaries_def_mod,  summaries_def_base),
        ]

        for cfg_name, mod_summary, base_summary in configs_to_plot:
            x_pos = x_center + offsets[cfg_name]

            val_mod  = mod_summary.get(suite, {}).get(machine, float('nan'))
            val_base = base_summary.get(suite, {}).get(machine, float('nan'))

            if not isnan(val_mod):
                ax.bar(
                    x_pos, val_mod,
                    width=BAR_WIDTH,
                    color=cfg_colors[cfg_name],
                    alpha=0.8,
                    zorder=1,
                )
            if not isnan(val_base):
                ax.bar(
                    x_pos, val_base,
                    width=BAR_WIDTH,
                    fill=False,
                    linewidth=1.1,
                    linestyle='--',
                    edgecolor='black',
                    zorder=2,
                )

    summaries_rec_base = summary("base", "recommended")

    summaries_mt_base = summary("base", "mt_recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_mt_mod = summary(option, "mt_recommended")

    summaries_def_mod = summary(option, "default")

    agg_rec_base = compute_across_machines_avg(summaries_rec_base)

    agg_mt_base  = compute_across_machines_avg(summaries_mt_base)

    agg_def_base = compute_across_machines_avg(summaries_def_base)

    agg_rec_mod  = compute_across_machines_avg(summaries_rec_mod)

    agg_mt_mod   = compute_across_machines_avg(summaries_mt_mod)

    agg_def_mod  = compute_across_machines_avg(summaries_def_mod)

    machine_and_agg_names = machine_order

    machine_keys = machine_order

    all_summaries_rec_base = {
        s: {**{m: summaries_rec_base.get(s, {}).get(m, float('nan')) for m in machine_keys},
            **{'All machines': agg_rec_base.get(s, float('nan'))}}
        for s in plot_suite_order
    }

    all_summaries_mt_base = {
        s: {**{m: summaries_mt_base.get(s, {}).get(m, float('nan')) for m in machine_keys},
            **{'All machines': agg_mt_base.get(s, float('nan'))}}
        for s in plot_suite_order
    }

    all_summaries_def_base = {
        s: {**{m: summaries_def_base.get(s, {}).get(m, float('nan')) for m in machine_keys},
            **{'All machines': agg_def_base.get(s, float('nan'))}}
        for s in plot_suite_order
    }

    all_summaries_rec_mod = {
        s: {**{m: summaries_rec_mod.get(s, {}).get(m, float('nan')) for m in machine_keys},
            **{'All machines': agg_rec_mod.get(s, float('nan'))}}
        for s in plot_suite_order
    }

    all_summaries_mt_mod = {
        s: {**{m: summaries_mt_mod.get(s, {}).get(m, float('nan')) for m in machine_keys},
            **{'All machines': agg_mt_mod.get(s, float('nan'))}}
        for s in plot_suite_order
    }

    all_summaries_def_mod = {
        s: {**{m: summaries_def_mod.get(s, {}).get(m, float('nan')) for m in machine_keys},
            **{'All machines': agg_def_mod.get(s, float('nan'))}}
        for s in plot_suite_order
    }

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    num_panels = len(machine_and_agg_names)

    for idx, name in enumerate(machine_and_agg_names):
        plot_machine_panel(
            ax,
            name,
            idx,
            all_summaries_rec_base, all_summaries_mt_base, all_summaries_def_base,
            all_summaries_rec_mod,  all_summaries_mt_mod,  all_summaries_def_mod,
        )

    ax.set_ylabel("Multi-threaded", fontsize=20)

    xtick_labels_map = {"managed languages": "ML"}

    xticks, xticklabels = [], []

    for panel_index in range(num_panels):
        center_x = panel_index * GROUP_WIDTH
        xticks.append(center_x)
        xticklabels.append(xtick_labels_map['managed languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5

    bar_half = BAR_WIDTH / 2.0

    left_edge  = (0 * GROUP_WIDTH) + offsets['recommended'] - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH) + offsets['default'] + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        return panel_index * GROUP_WIDTH

    for idx, name in enumerate(machine_and_agg_names):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom', fontsize=20
        )

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'],    label=recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['mt_recommended'], label=mt_recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],        label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, facecolor="#000000", linestyle='--', label='base')
    ]

    fig.legend(
        handles=legend_handles,
        loc='upper center', bbox_to_anchor=(0.5, 1.0),
        ncol=4, frameon=False, fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / (option + "_times_multi_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_multi_threaded_ht(option, summary):
    default_configs = {'hyper_threading': 'D-HTreading'}

    recommended_configs = {'hyper_threading': 'R+HTreading'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    cfg_colors = {
        'recommended': '#67BF5C',
        'default':     '#FF9E4A',
    }

    plot_suite_order = ['managed languages', 'unmanaged languages']  # samo ovo crtamo

    FIGSIZE     = (30, 5)

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between ML and UL inside a panel

    BAR_WIDTH   = 0.85

    BAR_GAP     = 0.10

    CONFIG_OFFSETS = {
        'recommended': -(BAR_WIDTH / 2.0 + BAR_GAP / 2.0),
        'default':     +(BAR_WIDTH / 2.0 + BAR_GAP / 2.0),
    }

    MARGIN      = 0.5

    SUBPLOTS_ADJUST = dict(top=0.82, bottom=0.22, left=0.05, right=0.98)

    TICK_FS   = 20

    YLABEL_FS = 20

    LEGEND_FS = 18

    TITLE_FS  = 20

    def plot_machine_panel(ax, machine,
                           panel_index,
                           summaries_base, summaries_mod):
        """
        Jedan "panel" (mašina) nacrtan u zajedničkoj osi.
        """
        cfg_order = ["recommended", "default"]

        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_suite_center = panel_offset + local_x[suite]

            for cfg in cfg_order:
                x = x_suite_center + CONFIG_OFFSETS[cfg]

                val_mod  = summaries_mod.get(cfg, {}).get(suite, {}).get(machine, float('nan'))
                val_base = summaries_base.get(cfg, {}).get(suite, {}).get(machine, float('nan'))

                color = cfg_colors[cfg]

                if not isnan(val_mod):
                    ax.bar(
                        x, val_mod,
                        width=BAR_WIDTH,
                        color=color,
                        alpha=0.85,
                        zorder=1,
                    )

                if not isnan(val_base):
                    ax.bar(
                        x, val_base,
                        width=BAR_WIDTH,
                        fill=False,
                        linewidth=1.1,
                        linestyle='--',
                        edgecolor='black',
                        zorder=2,
                    )

    summaries_rec_base = summary("base", "recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {"recommended": summaries_rec_base, "default": summaries_def_base}

    modified_summaries_by_cfg = {"recommended": summaries_rec_mod, "default": summaries_def_mod}

    fig, ax = plt.subplots(figsize=FIGSIZE, constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    num_panels = len(panel_defs)

    for name, idx in panel_defs:
        plot_machine_panel(
            ax,
            name,
            idx,
            base_summaries_by_cfg,
            modified_summaries_by_cfg,
        )

    ax.set_ylabel("Multi-threaded", fontsize=YLABEL_FS)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL",
    }

    xticks = []

    xticklabels = []

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=TICK_FS)

    ax.tick_params(axis='both', which='major', labelsize=TICK_FS)

    bar_half = BAR_WIDTH / 2.0

    min_off = min(CONFIG_OFFSETS.values())

    max_off = max(CONFIG_OFFSETS.values())

    left_edge = (0 * GROUP_WIDTH + local_x[plot_suite_order[0]]) + min_off - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x[plot_suite_order[-1]]) + max_off + bar_half

    ax.set_xlim(left_edge - MARGIN, right_edge + MARGIN)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    panel_names = [name for (name, _) in panel_defs]

    for idx, name in enumerate(panel_names):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name,
                transform=ax.transAxes,
                ha='center', va='bottom', fontsize=TITLE_FS)

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'], label=recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],     label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, edgecolor='black', linestyle='--', label='base'),
    ]

    fig.legend(handles=legend_handles,
               loc='upper center', bbox_to_anchor=(0.5, 1.0),
               ncol=3, frameon=False, fontsize=LEGEND_FS)

    plt.subplots_adjust(**SUBPLOTS_ADJUST)

    fig.savefig(OUTPUT / (option + "_times_multi_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_multi_threaded_pinned(option, summary):
    default_configs = {'pinned': 'D+Pinned'}

    recommended_configs = {'pinned': 'R-Pinned'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    cfg_colors = {
        'recommended': '#67BF5C',
        'default':     '#FF9E4A',
    }

    plot_suite_order = ['managed languages', 'unmanaged languages']  # samo ovo crtamo

    FIGSIZE     = (30, 5)

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between ML and UL inside a panel

    BAR_WIDTH   = 0.85

    BAR_GAP     = 0.10

    CONFIG_OFFSETS = {
        'recommended': -(BAR_WIDTH / 2.0 + BAR_GAP / 2.0),
        'default':     +(BAR_WIDTH / 2.0 + BAR_GAP / 2.0),
    }

    MARGIN      = 0.5

    SUBPLOTS_ADJUST = dict(top=0.82, bottom=0.22, left=0.05, right=0.98)

    TICK_FS   = 20

    YLABEL_FS = 20

    LEGEND_FS = 18

    TITLE_FS  = 20

    def plot_machine_panel(ax, machine, panel_index, summaries_base, summaries_mod):
        """
        Jedan "panel" (mašina) nacrtan u zajedničkoj osi.
        """
        cfg_order = ["recommended", "default"]
        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_suite_center = panel_offset + local_x[suite]

            for cfg in cfg_order:
                x = x_suite_center + CONFIG_OFFSETS[cfg]

                val_mod  = summaries_mod.get(cfg, {}).get(suite, {}).get(machine, float('nan'))
                val_base = summaries_base.get(cfg, {}).get(suite, {}).get(machine, float('nan'))

                color = cfg_colors[cfg]

                if not isnan(val_mod):
                    ax.bar(x, val_mod, width=BAR_WIDTH, color=color, alpha=0.85, zorder=1)

                if not isnan(val_base):
                    ax.bar(x, val_base, width=BAR_WIDTH, fill=False,
                           linewidth=1.1, linestyle='--', edgecolor='black', zorder=2)

    summaries_rec_base = summary("base", "recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {"recommended": summaries_rec_base, "default": summaries_def_base}

    modified_summaries_by_cfg = {"recommended": summaries_rec_mod, "default": summaries_def_mod}

    fig, ax = plt.subplots(figsize=FIGSIZE, constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    num_panels = len(panel_defs)

    for name, idx in panel_defs:
        plot_machine_panel(ax, name, idx, base_summaries_by_cfg, modified_summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=YLABEL_FS)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {"managed languages": "ML", "unmanaged languages": "UL"}

    xticks = []

    xticklabels = []

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=TICK_FS)

    ax.tick_params(axis='both', which='major', labelsize=TICK_FS)

    bar_half = BAR_WIDTH / 2.0

    min_off = min(CONFIG_OFFSETS.values())

    max_off = max(CONFIG_OFFSETS.values())

    left_edge = (0 * GROUP_WIDTH + local_x[plot_suite_order[0]]) + min_off - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x[plot_suite_order[-1]]) + max_off + bar_half

    ax.set_xlim(left_edge - MARGIN, right_edge + MARGIN)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    for idx, (name, _) in enumerate(panel_defs):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes,
                ha='center', va='bottom', fontsize=TITLE_FS)

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'], label=recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],     label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, edgecolor='black', linestyle='--', label='base'),
    ]

    fig.legend(handles=legend_handles,
               loc='upper center', bbox_to_anchor=(0.5, 1.0),
               ncol=3, frameon=False, fontsize=LEGEND_FS)

    plt.subplots_adjust(**SUBPLOTS_ADJUST)

    fig.savefig(OUTPUT / (option + "_times_multi_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_multi_threaded_pinned_hyper_threading(option, summary):
    default_configs = {'pinned_hyper_threading': 'D+PinnedHT'}

    default_config_name = default_configs[option]

    cfg_colors = {
        'recommended': '#67BF5C',
        'default':     '#FF9E4A',
    }

    plot_suite_order = ['managed languages', 'unmanaged languages']  # samo ovo crtamo

    FIGSIZE     = (30, 5)

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between ML and UL inside a panel

    BAR_WIDTH   = 0.85

    CONFIG_OFFSETS = {
        'default': 0.0,
    }

    MARGIN      = 0.5

    SUBPLOTS_ADJUST = dict(top=0.82, bottom=0.22, left=0.05, right=0.98)

    TICK_FS   = 20

    YLABEL_FS = 20

    LEGEND_FS = 18

    TITLE_FS  = 20

    def plot_machine_panel(ax, machine, panel_index, summaries_base, summaries_mod):
        """
        Jedan "panel" (mašina) nacrtan u zajedničkoj osi.
        """
        cfg_order = ["default"]
        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_suite_center = panel_offset + local_x[suite]

            for cfg in cfg_order:
                x = x_suite_center + CONFIG_OFFSETS[cfg]

                val_mod  = summaries_mod.get(cfg, {}).get(suite, {}).get(machine, float('nan'))
                val_base = summaries_base.get(cfg, {}).get(suite, {}).get(machine, float('nan'))

                color = cfg_colors[cfg]

                if not isnan(val_mod):
                    ax.bar(x, val_mod, width=BAR_WIDTH, color=color, alpha=0.85, zorder=1)

                if not isnan(val_base):
                    ax.bar(x, val_base, width=BAR_WIDTH, fill=False,
                           linewidth=1.1, linestyle='--', edgecolor='black', zorder=2)

    summaries_def_base = summary("base", "default")

    summaries_def_mod = summary(option, "default")

    base_summaries_by_cfg = {"default": summaries_def_base}

    modified_summaries_by_cfg = {"default": summaries_def_mod}

    fig, ax = plt.subplots(figsize=FIGSIZE, constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    num_panels = len(panel_defs)

    for name, idx in panel_defs:
        plot_machine_panel(ax, name, idx, base_summaries_by_cfg, modified_summaries_by_cfg)

    ax.set_ylabel("Multi-threaded", fontsize=YLABEL_FS)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {"managed languages": "ML", "unmanaged languages": "UL"}

    xticks = []

    xticklabels = []

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=TICK_FS)

    ax.tick_params(axis='both', which='major', labelsize=TICK_FS)

    bar_half = BAR_WIDTH / 2.0

    min_off = min(CONFIG_OFFSETS.values())

    max_off = max(CONFIG_OFFSETS.values())

    left_edge = (0 * GROUP_WIDTH + local_x[plot_suite_order[0]]) + min_off - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x[plot_suite_order[-1]]) + max_off + bar_half

    ax.set_xlim(left_edge - MARGIN, right_edge + MARGIN)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    for idx, (name, _) in enumerate(panel_defs):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(x_axes, 1.02, name, transform=ax.transAxes,
                ha='center', va='bottom', fontsize=TITLE_FS)

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],     label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, edgecolor='black', linestyle='--', label='base'),
    ]

    fig.legend(handles=legend_handles,
               loc='upper center', bbox_to_anchor=(0.5, 1.0),
               ncol=2, frameon=False, fontsize=LEGEND_FS)

    plt.subplots_adjust(**SUBPLOTS_ADJUST)

    fig.savefig(OUTPUT / (option + "_times_multi_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_single_threaded(option, summary):
    default_configs = {'turbo_boost': 'D-TurboBoost', 'scaling_governors': 'D+Performance', 'turbo_boost_scaling_governors': 'D-TurboBoost+Performance', 'c_states': 'D+C0', 'hyper_threading': 'D-HTreading', 'pinned': 'D+Pinned', 'process_priority': 'D+PriorityInc', 'turbo_boost_scaling_governors_c_states': 'D-TurboBoost+Performance+C0'}

    recommended_configs = {'turbo_boost': 'R+TurboBoost', 'scaling_governors': 'R+Powersave/Schedutil', 'turbo_boost_scaling_governors': 'R+TurboBoost+Powersave/Schedutil', 'c_states': 'R+C0-9', 'hyper_threading': 'R+HTreading', 'pinned': 'R-Pinned', 'process_priority': 'R+PriorityDef', 'turbo_boost_scaling_governors_c_states': 'R+TurboBoost+Powersave/Schedutil+C0-9'}

    default_config_name = default_configs[option]

    recommended_config_name = recommended_configs[option]

    cfg_colors = {
        'recommended': '#67BF5C',
        'default':     '#FF9E4A',
    }

    plot_suite_order = ['managed languages', 'unmanaged languages']  # samo ovo crtamo

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between managed and unmanaged

    BAR_WIDTH = 0.85

    BAR_GAP   = 0.10

    BAR_CENTER_REC = -(BAR_GAP / 2.0 + BAR_WIDTH / 2.0)

    BAR_CENTER_DEF =  (BAR_GAP / 2.0 + BAR_WIDTH / 2.0)

    def plot_machine_panel(
        ax,
        machine,
        panel_index,
        summaries_rec_base, summaries_def_base,
        summaries_rec_mod,  summaries_def_mod
    ):
        """
        Jedan "panel" (mašina) nacrtan u zajedničkoj osi.
        Za svaki suite (managed/unmanaged) crta:
          - green: recommended (filled = modified, outline = base)
          - orange: default    (filled = modified, outline = base)
        """
        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_center = panel_offset + local_x[suite]

            x_rec = x_center + BAR_CENTER_REC
            x_def = x_center + BAR_CENTER_DEF

            val_rec_mod  = summaries_rec_mod[suite][machine]
            val_rec_base = summaries_rec_base[suite][machine]

            if not isnan(val_rec_mod):
                ax.bar(
                    x_rec, val_rec_mod,
                    width=BAR_WIDTH,
                    color=cfg_colors['recommended'],
                    alpha=0.8,
                    zorder=1,
                )
            if not isnan(val_rec_base):
                ax.bar(
                    x_rec, val_rec_base,
                    width=BAR_WIDTH,
                    fill=False,
                    linewidth=1.1,
                    linestyle='--',
                    edgecolor='black',
                    zorder=2,
                )

            val_def_mod  = summaries_def_mod[suite][machine]
            val_def_base = summaries_def_base[suite][machine]

            if not isnan(val_def_mod):
                ax.bar(
                    x_def, val_def_mod,
                    width=BAR_WIDTH,
                    color=cfg_colors['default'],
                    alpha=0.8,
                    zorder=1,
                )
            if not isnan(val_def_base):
                ax.bar(
                    x_def, val_def_base,
                    width=BAR_WIDTH,
                    fill=False,
                    linewidth=1.1,
                    linestyle='--',
                    edgecolor='black',
                    zorder=2,
                )

    summaries_rec_base = summary("base", "recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_def_mod = summary(option, "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine_panel(
            ax,
            name,
            idx,
            summaries_rec_base, summaries_def_base,
            summaries_rec_mod,  summaries_def_mod,
        )

    ax.set_ylabel("Single-threaded", fontsize=20)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL",
    }

    xticks = []

    xticklabels = []

    num_panels = len(panel_defs)

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5

    bar_half = BAR_WIDTH / 2.0

    left_edge = (0 * GROUP_WIDTH + local_x['managed languages']) + BAR_CENTER_REC - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x['unmanaged languages']) + BAR_CENTER_DEF + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    panel_names = [name for (name, _) in panel_defs]

    for idx, name in enumerate(panel_names):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom', fontsize=20
        )

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'], label=recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],     label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, facecolor="#000000", linestyle='--', label='base'),
    ]

    fig.legend(
        handles=legend_handles,
        loc='upper center', bbox_to_anchor=(0.5, 1.0),
        ncol=3, frameon=False, fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / (option + "_times_single_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_single_threaded_heap(option, summary):
    default_configs = {'heap': 'D+FixedHeap'}

    recommended_configs = {'heap': 'R-FixedHeap'}

    default_config_name = default_configs.get(option, 'Default Config')

    recommended_config_name = recommended_configs.get(option, 'Recommended Config')

    cfg_colors = {
        'recommended': '#67BF5C',
        'default':     '#FF9E4A',
    }

    machine_order = [
        'idle UMA server',
        'busy UMA server',
        'laptop',
        'idle NUMA server',
        'busy NUMA server',
    ]

    plot_suite_order = ['managed languages']

    GROUP_WIDTH = 10.0   # spacing between machine panels

    BAR_WIDTH = 0.85

    BAR_GAP   = 0.10

    BAR_CENTER_REC = -(BAR_GAP / 2.0 + BAR_WIDTH / 2.0)

    BAR_CENTER_DEF =  (BAR_GAP / 2.0 + BAR_WIDTH / 2.0)

    def plot_machine_panel(
        ax,
        machine,
        panel_index,
        summaries_rec_base, summaries_def_base,
        summaries_rec_mod,  summaries_def_mod
    ):
        """
        Plots the bars for a single "virtual panel" (machine) on the shared axis.
        Single suite ('managed languages') is centered at 0.0 inside the panel.
        """
        panel_offset = panel_index * GROUP_WIDTH
        x_center = panel_offset  # only one suite -> no intra offset

        x_rec = x_center + BAR_CENTER_REC
        x_def = x_center + BAR_CENTER_DEF

        suite = plot_suite_order[0]

        val_rec_mod  = summaries_rec_mod.get(suite, {}).get(machine, float('nan'))
        val_rec_base = summaries_rec_base.get(suite, {}).get(machine, float('nan'))
        val_def_mod  = summaries_def_mod.get(suite, {}).get(machine, float('nan'))
        val_def_base = summaries_def_base.get(suite, {}).get(machine, float('nan'))

        if not isnan(val_rec_mod):
            ax.bar(
                x_rec, val_rec_mod,
                width=BAR_WIDTH,
                color=cfg_colors['recommended'],
                alpha=0.8,
                zorder=1,
            )
        if not isnan(val_rec_base):
            ax.bar(
                x_rec, val_rec_base,
                width=BAR_WIDTH,
                fill=False,
                linewidth=1.1,
                linestyle='--',
                edgecolor='black',
                zorder=2,
            )

        if not isnan(val_def_mod):
            ax.bar(
                x_def, val_def_mod,
                width=BAR_WIDTH,
                color=cfg_colors['default'],
                alpha=0.8,
                zorder=1,
            )
        if not isnan(val_def_base):
            ax.bar(
                x_def, val_def_base,
                width=BAR_WIDTH,
                fill=False,
                linewidth=1.1,
                linestyle='--',
                edgecolor='black',
                zorder=2,
            )

    summaries_rec_base = summary("base", "recommended")

    summaries_def_base = summary("base", "default")

    summaries_rec_mod = summary(option, "recommended")

    summaries_def_mod = summary(option, "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_names = machine_order

    num_panels = len(panel_names)

    for idx, name in enumerate(panel_names):
        plot_machine_panel(
            ax,
            name,
            idx,
            summaries_rec_base, summaries_def_base,
            summaries_rec_mod,  summaries_def_mod,
        )

    ax.set_ylabel("Single-threaded", fontsize=20)

    xtick_labels_map = {"managed languages": "ML"}

    xticks = []

    xticklabels = []

    for panel_index in range(num_panels):
        center_x = panel_index * GROUP_WIDTH
        xticks.append(center_x)
        xticklabels.append(xtick_labels_map['managed languages'])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5

    bar_half = BAR_WIDTH / 2.0

    left_edge = (0 * GROUP_WIDTH) + BAR_CENTER_REC - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH) + BAR_CENTER_DEF + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        return panel_index * GROUP_WIDTH

    for idx, name in enumerate(panel_names):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom', fontsize=20
        )

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['recommended'], label=recommended_config_name),
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],     label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, facecolor="#000000", linestyle='--', label='base')
    ]

    fig.legend(
        handles=legend_handles,
        loc='upper center', bbox_to_anchor=(0.5, 1.0),
        ncol=3, frameon=False, fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / (option + "_times_single_threaded_one_row.png"), format="png")
    plt.close(fig)


def modified_times_single_threaded_pinned_hyper_threading(option, summary):
    default_configs = {'pinned_hyper_threading': 'D+PinnedHT'}

    default_config_name = default_configs[option]

    cfg_colors = {
        'recommended': '#67BF5C',
        'default':     '#FF9E4A',
    }

    plot_suite_order = ['managed languages', 'unmanaged languages']  # samo ovo crtamo

    GROUP_WIDTH = 10.0   # spacing between machine panels

    INTRA_GAP   = 4.5    # spacing between managed and unmanaged

    BAR_WIDTH = 0.85

    BAR_CENTER_DEF = 0.0

    def plot_machine_panel(
        ax,
        machine,
        panel_index,
        summaries_def_base,
        summaries_def_mod
    ):
        """
        Jedan "panel" (mašina) nacrtan u zajedničkoj osi.
        Za svaki suite (managed/unmanaged) crta:
          - orange: default    (filled = modified, outline = base)
        """
        local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}
        panel_offset = panel_index * GROUP_WIDTH

        for suite in plot_suite_order:
            x_center = panel_offset + local_x[suite]

            x_def = x_center + BAR_CENTER_DEF

            val_def_mod  = summaries_def_mod[suite][machine]
            val_def_base = summaries_def_base[suite][machine]

            if not isnan(val_def_mod):
                ax.bar(
                    x_def, val_def_mod,
                    width=BAR_WIDTH,
                    color=cfg_colors['default'],
                    alpha=0.8,
                    zorder=1,
                )
            if not isnan(val_def_base):
                ax.bar(
                    x_def, val_def_base,
                    width=BAR_WIDTH,
                    fill=False,
                    linewidth=1.1,
                    linestyle='--',
                    edgecolor='black',
                    zorder=2,
                )

    summaries_def_base = summary("base", "default")

    summaries_def_mod = summary(option, "default")

    fig, ax = plt.subplots(figsize=(30, 5), constrained_layout=False)

    ax.grid(False)

    panel_defs = [
        ('idle UMA server', 0),
        ('busy UMA server', 1),
        ('laptop',          2),
        ('idle NUMA server', 3),
        ('busy NUMA server', 4),
    ]

    for name, idx in panel_defs:
        plot_machine_panel(
            ax,
            name,
            idx,
            summaries_def_base,
            summaries_def_mod,
        )

    ax.set_ylabel("Single-threaded", fontsize=20)

    local_x = {suite: i * INTRA_GAP for i, suite in enumerate(plot_suite_order)}

    xtick_labels_map = {
        "managed languages":   "ML",
        "unmanaged languages": "UL",
    }

    xticks = []

    xticklabels = []

    num_panels = len(panel_defs)

    for panel_index in range(num_panels):
        for suite in plot_suite_order:
            center_x = panel_index * GROUP_WIDTH + local_x[suite]
            xticks.append(center_x)
            xticklabels.append(xtick_labels_map[suite])

    ax.set_xticks(xticks)

    ax.set_xticklabels(xticklabels, fontsize=20)

    ax.tick_params(axis='both', which='major', labelsize=20)

    margin = 0.5

    bar_half = BAR_WIDTH / 2.0

    left_edge = (0 * GROUP_WIDTH + local_x['managed languages']) + BAR_CENTER_DEF - bar_half

    right_edge = ((num_panels - 1) * GROUP_WIDTH + local_x['unmanaged languages']) + BAR_CENTER_DEF + bar_half

    ax.set_xlim(left_edge - margin, right_edge + margin)

    def panel_center_data(panel_index):
        x_man = panel_index * GROUP_WIDTH + local_x['managed languages']
        x_unm = panel_index * GROUP_WIDTH + local_x['unmanaged languages']
        return 0.5 * (x_man + x_unm)

    panel_names = [name for (name, _) in panel_defs]

    for idx, name in enumerate(panel_names):
        center_x_data = panel_center_data(idx)
        x_disp, _ = ax.transData.transform((center_x_data, 0))
        x_axes, _ = ax.transAxes.inverted().transform((x_disp, 0))
        ax.text(
            x_axes, 1.02, name,
            transform=ax.transAxes,
            ha='center', va='bottom', fontsize=20
        )

    legend_handles = [
        Rectangle((0, 0), 1, 1, facecolor=cfg_colors['default'],     label=default_config_name),
        Rectangle((0, 0), 1, 1, fill=False, facecolor="#000000", linestyle='--', label='base'),
    ]

    fig.legend(
        handles=legend_handles,
        loc='upper center', bbox_to_anchor=(0.5, 1.0),
        ncol=2, frameon=False, fontsize=18
    )

    plt.subplots_adjust(top=0.82, bottom=0.22, left=0.05, right=0.98)

    fig.savefig(OUTPUT / (option + "_times_single_threaded_one_row.png"), format="png")
    plt.close(fig)

# Each layout lists RMAD (single, multi), then time (single, multi).
LAYOUTS = [
    (('base',),
     (base_rmads_single_threaded,
      base_rmads_multi_threaded,
      base_times_single_threaded,
      base_times_multi_threaded)),
    (('turbo_boost', 'scaling_governors', 'turbo_boost_scaling_governors', 'c_states', 'process_priority', 'turbo_boost_scaling_governors_c_states'),
     (modified_rmads_single_threaded,
      modified_rmads_multi_threaded,
      modified_times_single_threaded,
      modified_times_multi_threaded)),
    (('hyper_threading',),
     (modified_rmads_single_threaded,
      modified_rmads_multi_threaded_two_configs,
      modified_times_single_threaded,
      modified_times_multi_threaded_ht)),
    (('pinned',),
     (modified_rmads_single_threaded,
      modified_rmads_multi_threaded_two_configs,
      modified_times_single_threaded,
      modified_times_multi_threaded_pinned)),
    (('pinned_hyper_threading',),
     (modified_rmads_single_threaded_pinned_hyper_threading,
      modified_rmads_multi_threaded_pinned_hyper_threading,
      modified_times_single_threaded_pinned_hyper_threading,
      modified_times_multi_threaded_pinned_hyper_threading)),
    (('heap',),
     (modified_rmads_single_threaded_heap,
      modified_rmads_multi_threaded_heap,
      modified_times_single_threaded_heap,
      modified_times_multi_threaded_heap)),
]

if __name__ == "__main__":
    from functools import partial

    OUTPUT.mkdir(exist_ok=True)
    for settings, plots in LAYOUTS:
        for setting in settings:
            print(f"Generating {setting} figures")
            for plot, (metric, threading) in zip(plots, (("rmads", "single"), ("rmads", "multi"),
                                                         ("times", "single"), ("times", "multi"))):
                plot(setting, partial(summarize, threading, metric))
