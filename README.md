# Reproducible Short-Running Benchmarking

## Overview

This repository contains the artifacts accompanying the paper **Practical Benchmarking Configurations for Reproducible Execution-Time Measurements of CI/CD-Style Workloads**, published in *ACM Transactions on Software Engineering and Methodology (TOSEM)*. DOI: [10.1145/3838807](https://doi.org/10.1145/3838807).

The repository provides system configuration scripts, benchmark execution scripts, experimental results, and analysis outputs used in the evaluation. Its purpose is to support reproduction and further evaluation of the benchmarking configurations and results presented in the paper.

## Repository Structure

The repository is organized as follows:

- `generate_all.sh` — regenerates all script-generated analysis outputs from the experimental measurements, including the stability and execution-time figures and original Wilcoxon LaTeX tables.
- `setup_system_scripts/` — scripts used to configure the recommended (R) and multi-threaded recommended (MTR) baseline configurations and to generate the background stress workload used in the busy-server experiments.
- `run_benchmarks_scripts/` — scripts used to execute the benchmarks and collect execution-time measurements.
- `results/` — experimental measurements collected during the evaluation and their processed JSON summaries.
- `stability_per_iterations_results/` — RMAD results for different numbers of measurement iterations.
- `warmup_analysis_results/` — generated warmup-analysis results for the Recommended configuration.
- `wilcoxon_test_results/` — results of the Wilcoxon statistical tests reported in the paper.
- `analysis_scripts/` — scripts used to process the experimental measurements and reproduce the reported analyses.
  - `generate_figures.py` — generates stability and execution-time figures from the processed JSON summaries.
  - `generate_wilcoxon_tables.py` — generates LaTeX tables from the original Wilcoxon JSON reports.
- `figures/` — regenerated stability and execution-time figures reported in the paper.
- `wilcoxon_tables/` — regenerated LaTeX tables containing the original Wilcoxon statistical results.
- `corrected_wilcoxon_test_results/` — corrected Wilcoxon reports including all evaluated benchmarks.
- `descriptions/` — descriptions of the evaluated benchmarks and benchmarking configurations.
- `LICENSE` — MIT License for the author-created artifact components.
- `THIRD_PARTY_NOTICES.md` — licensing information for third-party components.

## Requirements

The provided system-configuration scripts currently support **GRUB-based Linux systems with Intel processors**. Root privileges are required because the scripts modify CPU, kernel, memory, and boot configuration settings.

The scripts rely on standard Linux utilities together with:

- `numactl`
- `taskset`
- `jq`
- `zip`
- `unzip`
- `stress`
- `rsync`
- GNU `time`

The experiments reported in the paper were performed using the following benchmark and toolchain versions. These are the versions used to obtain the published results; other versions were not evaluated. The Java and Scala benchmark versions listed below are the versions provided by the Oracle GraalVM version used in our experiments.

- Oracle GraalVM: `25-dev+37.1` (Java `25+37-LTS`)
- DaCapo: `23.11-MR2-chopin`
- DaCapo con Scala: `0.1.0-SNAPSHOT`
- Renaissance: `0.16.0`
- PolyBench/C: `4.2.1-beta`
- PARSEC: `3.0-beta-20150206`
- GCC/G++: `9.4.0`

The analysis scripts additionally require:

- Python 3 (used version: Python 3.8.10)
- NumPy (used version: NumPy 1.22.3)
- SciPy (used version: SciPy 1.8.0)
- Matplotlib for figure generation (verified with 3.7.5)

Reproducing the analyses, stability and execution-time figures, and statistical tables from the included measurements does not require rebuilding the benchmarks or applying the system-configuration scripts.

## Preparing the Benchmarks

The benchmark runners expect prebuilt executables.

### Java and Scala Benchmarks

DaCapo, DaCapo con Scala, and Renaissance benchmarks were compiled to native executables using Oracle GraalVM `25-dev+37.1` with Java/LabsJDK `25+37-LTS`, using Native Image Enterprise Edition with profile-guided optimization (PGO).

The source-based build procedure below requires access to the corresponding Oracle GraalVM Enterprise Edition development repository, which is not publicly available. Access to this repository and LabsJDK is not required to reproduce the analyses from the measurements included with the artifact.

Before building the benchmarks, set `JAVA_HOME` to the LabsJDK installation used for the build:

```
export JAVA_HOME=<path_to_LabsJDK>
```

Then, from the `graal-enterprise/vm-enterprise/` directory of the GraalVM Enterprise Edition source tree, build the Native Image component:

```
mx --env ni-ee build
```

After the build completes, an individual benchmark can be compiled using:

```
mx --env ni-ee benchmark <benchmark_suite>-native-image:<benchmark> -- --jvm=native-image --jvm-config=pgo-ee -Dnative-image.benchmark.stages=agent,instrument-image,instrument-run,image
```

The GraalVM benchmark-suite identifiers are `dacapo`, `scala_dacapo`, and `renaissance` for DaCapo, DaCapo con Scala, and Renaissance, respectively.

The Native Image benchmark workflow performed the agent, instrumented-image, instrumented-run, and final image-build stages. The final benchmark execution stage was not part of executable preparation. This corresponds to the standard Native Image PGO workflow of building an instrumented executable, running it to collect profiling data, and rebuilding an optimized executable.

The generated Native Image executables should be renamed to the corresponding benchmark identifiers expected by the benchmark execution scripts before they are collected in the executables directory. For example, the generated `dacapo-23-11-mr2-chopin-fop-pgo-ee` executable should be copied or renamed as `fop`.

### PolyBench/C

PolyBench/C `4.2.1-beta` was compiled with GCC `9.4.0` using the `LARGE_DATASET` configuration. The benchmarks were compiled with `-O3`, `POLYBENCH_TIME`, and double precision.

For the UMA server and laptop, the executables were built using `-march=native`. For the NUMA server, they were built using `-march=haswell`.

From the root directory of the PolyBench/C source tree, create the output directory before compiling the benchmarks:

```
mkdir -p build/bin
```

The general compilation command was:

```
gcc -std=c11 -O3 <architecture-option> -fno-plt -D_POSIX_C_SOURCE=200112L -DPOLYBENCH_TIME -DLARGE_DATASET -I utilities <kernel_source> utilities/polybench.c -o build/bin/<executable_name> -lm
```

where `<architecture-option>` was `-march=native` for the UMA server and laptop, and `-march=haswell` for the NUMA server.

The `<kernel_source>` argument denotes the relative path to the corresponding PolyBench/C kernel source file. The `<executable_name>` should be derived from this source path by removing the leading `./` and the `.c` suffix and replacing directory separators with underscores. For example, `./linear-algebra/kernels/atax/atax.c` is compiled as `linear-algebra_kernels_atax_atax`.

### PARSEC

PARSEC `3.0-beta-20150206` was built using GCC/G++ `9.4.0` and the standard `gcc` build configuration. To reproduce the toolchain used in the experiments, the compiler paths in `config/gcc.bldconf` should be configured to use GCC/G++ `9.4.0`.

From the root directory of the PARSEC source tree, the benchmarks can be built using:

```
./bin/parsecmgmt -a build -p all -c gcc
```

Among the eight PARSEC benchmarks used in our evaluation, freqmine uses OpenMP, while the remaining seven use pthreads.

## System Setup

Before running benchmarks under the recommended configurations, the system must be configured using the scripts in `setup_system_scripts/`.

Address Space Layout Randomization (ASLR) is disabled under R and MTR, while D retains the system's default ASLR setting. ASLR was not evaluated independently and remained unchanged relative to the corresponding baseline in every evaluated configuration variant.

### Recommended Configuration (R)

1. Apply boot-time settings and select the isolated core.
2. Reboot the machine.
3. Apply runtime settings.
4. Run the benchmark script using the same isolated core.

The R configuration uses an isolated CPU core. If no core is specified, core `3` is used by default.

Apply the boot-time settings:

```
sudo ./setup_system_scripts/setup_boot_settings.sh -m r -c 3
```

Reboot the machine:

```
sudo reboot
```

After rebooting, apply the runtime settings:

```
sudo ./setup_system_scripts/setup_run_settings.sh -m r
```

**The same isolated core must be specified when running the benchmarks.**

### Multi-Threaded Recommended Configuration (MTR)

1. Apply boot-time settings.
2. Reboot the machine.
3. Apply runtime settings.
4. Run the benchmark script.

Apply the boot-time settings:

```
sudo ./setup_system_scripts/setup_boot_settings.sh -m mtr
```

Reboot the machine:

```
sudo reboot
```

After rebooting, apply the runtime settings:

```
sudo ./setup_system_scripts/setup_run_settings.sh -m mtr
```

### Default Configuration (D)

No setup scripts are applied. Benchmarks are executed using the system's default configuration.

### Restoring the System

To restore the system after benchmarking, remove the benchmarking-specific kernel options from `GRUB_CMDLINE_LINUX` in `/etc/default/grub`, update the GRUB configuration, and reboot. For Ubuntu and other systems providing `update-grub`, use:

```
sudo update-grub
sudo reboot
```

On Arch Linux use:

```
sudo grub-mkconfig -o /boot/grub/grub.cfg
sudo reboot
```

The benchmarking-specific kernel options are `processor.max_cstate=0`, `intel_idle.max_cstate=0`, and, for the R configuration, the `isolcpus`, `nohz_full`, `rcu_nocbs`, and `irqaffinity` options.

After rebooting, re-enable network time synchronization:

```
sudo timedatectl set-ntp true
```

The system should be restored to its default state before switching between the R, MTR, and D baseline configurations, so that boot-time and runtime settings from a previous benchmarking configuration do not remain active.

## Running the Benchmarks

Benchmark execution scripts are provided in `run_benchmarks_scripts/`. There is a separate directory for each benchmark suite, containing a dedicated execution script. The corresponding script should be used to run benchmarks from that suite. All scripts follow the same general command-line interface:

```
sudo ./run_benchmarks.sh <executables_directory> <iterations> <results_directory> [OPTIONS]
```

The positional arguments are:

- `<executables_directory>` — directory containing the benchmark suite executables.
- `<iterations>` — number of benchmark iterations for Java and Scala benchmarks or complete benchmark executions for C and C++ benchmarks.
- `<results_directory>` — directory in which the collected measurements and execution metadata, including the system configuration and executed commands, are stored.

The commonly supported options are:

- `-m, --mode` — selects the benchmarking configuration.
- `-c, --core` — selects the isolated CPU core for the R configuration. If omitted, core `3` is used.
- `-s, --stress` — selects whether the benchmark is executed with the background stress workload. Supported values are `stress` and `no_stress`. If omitted, `no_stress` is used.

The available modes are `d` for the Default configuration, `r` for the Recommended configuration, and, for benchmark suites supporting multi-threaded execution, `mtr` for the Multi-Threaded Recommended configuration.

The background stress workload is intended for reproducing the busy-server experiments. It is implemented by `setup_system_scripts/run_stress_random.sh` and alternates between 2 seconds of CPU stress using a number of workers equal to the number of logical CPUs reported by `nproc` and 2 seconds without additional load. The selected stress mode is recorded in `config.json`. Background stress was applied only in the server experiments. No additional synthetic stress workload was used on the laptop because it was evaluated under its existing background system load.

After benchmark execution completes, the results directory is packaged into `<results_directory>.zip`. The archive contains the benchmark measurements, `config.json`, and `commands.txt`.

### Examples

Default configuration:

```
sudo ./run_benchmarks.sh /path/to/executables 105 results_default -m d
```

Recommended configuration using isolated core `3`:

```
sudo ./run_benchmarks.sh /path/to/executables 105 results_recommended -m r -c 3
```

Recommended configuration with the background stress workload:

```
sudo ./run_benchmarks.sh /path/to/executables 105 results_recommended_busy -m r -c 3 -s stress
```

Multi-Threaded Recommended configuration, for suites supporting multi-threaded execution:

```
sudo ./run_benchmarks.sh /path/to/executables 105 results_mtr -m mtr
```

## Benchmark-Specific Notes

### DaCapo

Before running DaCapo benchmarks, the following benchmark-specific paths in the execution script must be configured manually:

- `PATH_TO_HOME` — home directory used by benchmarks that access files or resources relative to the user home directory.
- `PATH_TO_LABS_JDK` — path to the LabsJDK installation used during the experiments. This is required by the `fop` benchmark, which accesses the Java runtime installation during execution.

These paths are intentionally not inferred automatically because they depend on the local benchmark build and runtime environment.

### PARSEC

The PARSEC runner uses additional benchmark input files provided as benchmark-specific archives in the `helper_files/` directory alongside the execution script. These files correspond to PARSEC `3.0`, the version used in the experiments reported in the paper.

## Experimental Results

The `results/` directory contains the benchmark execution-time measurements used in the evaluation. Results are first organized by benchmark suite:

- `dacapo/`
- `dacapo_con_scala/`
- `renaissance/`
- `polyBenchC/`
- `parsec/`

Within each benchmark suite, results are organized by evaluation environment:

- `idle_UMA_server/`
- `busy_UMA_server/`
- `idle_NUMA_server/`
- `busy_NUMA_server/`
- `laptop/`

Depending on the benchmark suite, results are further divided according to the applicable benchmarking configurations:

- `default_configuration_results/`
- `recommended_configuration_results/`
- `mt_recommended_configuration_results/`

Within these directories, `base/` contains measurements for the corresponding complete configuration, while the remaining directories contain measurements obtained when evaluating individual system settings or selected combinations of settings.

Each individual experiment contains execution-time measurements for the corresponding benchmarks together with a `config.json` file describing the system configuration and a `commands.txt` file containing the executed benchmark commands.

## Reproducing the Reported Results

The scripts in `analysis_scripts/` can be used to regenerate the processed benchmark results, warmup-analysis results, measurement-iteration stability results, Wilcoxon statistical reports, stability and execution-time figures, and Wilcoxon LaTeX tables from the experimental measurements stored in `results/`.

To regenerate all script-generated analysis outputs with one command, run from the repository root:

```
./generate_all.sh
```

The script processes the measurements, performs the warmup and measurement-iteration analyses, regenerates the original and corrected Wilcoxon reports, generates the figures, and generates the original Wilcoxon LaTeX tables, in that order. It changes to the repository root before invoking these scripts and stops if a stage fails.

The same workflow can be used with newly collected measurements after extracting their archives and placing the measurement directories under `results/` according to the benchmark-suite, execution-environment, configuration, and configuration-variant hierarchy described above. Each input directory selected by the figure and statistical analyses must contain exactly one processed JSON summary.

The [mapping to the original paper](#mapping-to-the-original-paper) identifies the input selection, reproduction command, and generated files for each supported figure and table. Tables requiring manual aggregation or interpretation are identified separately.

### Processing the Experimental Results

Each benchmark suite has a dedicated processing script under `analysis_scripts/process_results_scripts/`. The scripts discard the first five warmup repetitions and generate JSON summaries containing the statistics used in the analysis, including median execution time and RMAD.

From the repository root, run:

```
./analysis_scripts/process_results_scripts/<benchmark_suite>/process_benchmarks.sh
```

For example:

```
./analysis_scripts/process_results_scripts/dacapo/process_benchmarks.sh
```

### Warmup Analysis

To reproduce the warmup analysis reported in Table 2 of the paper, run from the repository root:

```
python3 analysis_scripts/warmup_scripts/calculate_warmup.py
```

The script analyzes the baseline Recommended measurements from all five execution environments. It compares the first five iterations of each benchmark with the 99th percentile of the subsequent 100 measurement iterations and counts, for each iteration, the unique benchmarks exceeding this reference by at least 1% in at least one environment.

The generated table is stored in:

```
warmup_analysis_results/recommended_warmup_evidence.md
```

### Stability per Number of Measurement Iterations

Each benchmark suite also provides a `stability_per_iterations.py` script for reproducing the analysis of measurement stability as a function of the number of measurement iterations. The script discards the first five warmup iterations and computes RMAD using the first 30, 40, ..., 100 measurement iterations.

From the repository root, run:

```
python3 analysis_scripts/process_results_scripts/<benchmark_suite>/stability_per_iterations.py \
  <measurements_directory> <output_file>
```

The `<measurements_directory>` argument specifies an individual experiment directory containing the raw benchmark measurements, while `<output_file>` specifies the JSON file in which the per-benchmark RMAD values are stored. Create the output directory first if it does not already exist.

For example, the baseline R measurements for DaCapo on the idle NUMA server can be analyzed using:

```bash
mkdir -p stability_per_iterations_results/dacapo/idle_NUMA_server/recommended_configuration_results
python3 analysis_scripts/process_results_scripts/dacapo/stability_per_iterations.py \
  results/dacapo/idle_NUMA_server/recommended_configuration_results/base/recommended_config_no_stress \
  stability_per_iterations_results/dacapo/idle_NUMA_server/recommended_configuration_results/recommended_config_no_stress_stabilities.json
```

`generate_all.sh` runs this step for all included baseline experiments. The resulting files are the intermediate inputs for Tables 6 and 7. The [aggregation and selection steps](#other-reported-tables) are described below; the wrapper does not generate the final typeset versions of these two tables.

### Wilcoxon Statistical Tests

The Wilcoxon base reports can be regenerated using:

```
python3 analysis_scripts/statistics_scripts/calculate_wilcoxon.py base
```

The same script is used for the individual system settings and evaluated combinations. For example:

```
python3 analysis_scripts/statistics_scripts/calculate_wilcoxon.py turbo_boost
```

The supported options are:

- `base`
- `c_states`
- `heap`
- `hyper_threading`
- `pinned`
- `pinned_hyper_threading`
- `process_priority`
- `scaling_governors`
- `turbo_boost`
- `turbo_boost_scaling_governors`
- `turbo_boost_scaling_governors_c_states`

The script reads the processed JSON summaries under `results/`. Baseline comparisons use the `base/` summaries; each configuration-variant analysis uses the relevant baseline and variant summaries. Reports are written under `wilcoxon_test_results/<analysis>/`, separately for RMAD and execution time and for single-threaded and multi-threaded benchmarks.

The script preserves the benchmark grouping used to obtain the statistical results reported in the paper. In the original analysis, PARSEC freqmine was inadvertently omitted from the multi-threaded Wilcoxon analyses, while the DaCapo con Scala benchmarks `apparat` and `tmt` were inadvertently omitted from the baseline multi-threaded analysis. The original reports are preserved under `wilcoxon_test_results/`.

Corrected reports including the omitted benchmarks are provided separately under `corrected_wilcoxon_test_results/`. The corrected analysis changes some individual statistical results but does not alter the overall conclusions of the study.

Regenerate the corrected reports using the same options as the original script:

```
python3 analysis_scripts/statistics_scripts/calculate_corrected_wilcoxon.py base
```

This script uses the same calculations, adds `freqmine` to the multi-threaded analyses, and includes DaCapo con Scala (`apparat` and `tmt`) in the base multi-threaded analysis. It writes to `corrected_wilcoxon_test_results/`.

### Reproducing the Figures

After processing the measurements, run from the repository root:

```bash
python3 analysis_scripts/generate_figures.py
```

The script generates the 44 PNG panels corresponding to Figures 3–24 of the original paper and stores them under `figures/`. Each paper figure consists of a single-threaded panel (a) and a multi-threaded panel (b). Modified-setting plots use both the baseline and modified summaries. This command generates all figures; it does not take an analysis argument.

The figure-generation script preserves the original benchmark selection, including the inadvertent omission of `freqmine` from the multi-threaded stability and execution-time figures. Corrected Wilcoxon reports are generated separately and are not used as plotting inputs.

The script is also called by `generate_all.sh`. The [figure mapping](#figures) below gives the exact output files and input selection for every generated panel.

### Reproducing the Wilcoxon LaTeX Tables

After the original Wilcoxon reports exist for all supported analyses, run from the repository root:

```bash
python3 analysis_scripts/generate_wilcoxon_tables.py
```

The script generates 22 LaTeX tables under `wilcoxon_tables/`, corresponding to Tables 4–5 and A1–A20 of the original paper. It takes no analysis argument and generates all tables in one invocation. This is also the final step of `generate_all.sh`.

The generator reads only the original reports under `wilcoxon_test_results/`. It does not generate tables from `corrected_wilcoxon_test_results/`. Each table contains all applicable single-threaded and multi-threaded comparisons for one metric.

The generated `.tex` files use the original paper's LaTeX macros and contain empty captions. To typeset them, include them in a document with the corresponding macro and package definitions and supply the captions. The [Wilcoxon table mapping](#wilcoxon-tables) below identifies each file.

## Statistical Analysis

The `wilcoxon_test_results/` directory contains the results of the Wilcoxon statistical tests reported in the paper, while `corrected_wilcoxon_test_results/` contains the corresponding corrected analysis.

The results are organized according to the evaluated system setting or combination of settings, including:

- `base/`
- `c_states/`
- `heap/`
- `hyper_threading/`
- `pinned/`
- `pinned_hyper_threading/`
- `process_priority/`
- `scaling_governors/`
- `turbo_boost/`
- `turbo_boost_scaling_governors/`
- `turbo_boost_scaling_governors_c_states/`

For each evaluated setting, separate JSON reports are provided for execution-time stability measured using RMAD, and execution time. Where applicable, separate reports are provided for single-threaded and multi-threaded executions.

Each report contains the corresponding statistical comparison, effect, p-value, significance result, and a textual summary of the comparison.

## Mapping to the Original Paper

Figure and table numbers in this section refer to the original TOSEM paper, not to the RCR. All commands are run from the repository root. The output links identify the exact files produced by the corresponding generators.

### Figures

**Command for every figure below:**

```bash
python3 analysis_scripts/generate_figures.py
```

**Inputs:** the unique processed JSON summary directly inside each selected directory matching:

```text
results/<suite>/<environment>/<configuration>_configuration_results/<variant>/*.json
```

Each figure combines results from all five execution environments: `idle_UMA_server`, `busy_UMA_server`, `laptop`, `idle_NUMA_server`, and `busy_NUMA_server`. Input selection follows these rules:

- Panel (a) uses single-threaded benchmarks from `dacapo`, `dacapo_con_scala`, `renaissance`, and `polyBenchC`, under `recommended` and `default`.
- Panel (b) uses multi-threaded benchmarks from `dacapo`, `dacapo_con_scala`, `renaissance`, and `parsec`, under `recommended`, `mt_recommended`, and `default`.
- For Hyper-Threading and process pinning, both panels use only `recommended` and `default`. For process pinning combined with Hyper-Threading, both panels use only `default`.
- Heap-setting figures show only managed-language benchmarks from the three Java/Scala suites. Their variant inputs therefore come only from these suites.
- The exact per-benchmark membership is defined by `SINGLE_BENCHMARKS` and `MULTI_BENCHMARKS` in [the figure-generation script](analysis_scripts/generate_figures.py).

For a baseline figure, `<variant>` is `base`. For each other figure, the generator reads both `base` and the variant directory named below. The analysis name `pinned` uses the input directory `pinning/`; all other analysis names match their variant directory names.

| Analysis | Input variant directories | Stability figure: generated panels | Execution-time figure: generated panels |
| --- | --- | --- | --- |
| Baseline configurations | `base/` | Figure 3: [(a)](figures/base_rmads_single_threaded_one_row.png), [(b)](figures/base_rmads_multi_threaded_one_row.png) | Figure 4: [(a)](figures/base_times_single_threaded_one_row.png), [(b)](figures/base_times_multi_threaded_one_row.png) |
| Turbo Boost | `base/` + `turbo_boost/` | Figure 5: [(a)](figures/turbo_boost_rmads_single_threaded_one_row.png), [(b)](figures/turbo_boost_rmads_multi_threaded_one_row.png) | Figure 6: [(a)](figures/turbo_boost_times_single_threaded_one_row.png), [(b)](figures/turbo_boost_times_multi_threaded_one_row.png) |
| Scaling governors | `base/` + `scaling_governors/` | Figure 7: [(a)](figures/scaling_governors_rmads_single_threaded_one_row.png), [(b)](figures/scaling_governors_rmads_multi_threaded_one_row.png) | Figure 8: [(a)](figures/scaling_governors_times_single_threaded_one_row.png), [(b)](figures/scaling_governors_times_multi_threaded_one_row.png) |
| C-states | `base/` + `c_states/` | Figure 9: [(a)](figures/c_states_rmads_single_threaded_one_row.png), [(b)](figures/c_states_rmads_multi_threaded_one_row.png) | Figure 10: [(a)](figures/c_states_times_single_threaded_one_row.png), [(b)](figures/c_states_times_multi_threaded_one_row.png) |
| Hyper-Threading | `base/` + `hyper_threading/` | Figure 11: [(a)](figures/hyper_threading_rmads_single_threaded_one_row.png), [(b)](figures/hyper_threading_rmads_multi_threaded_one_row.png) | Figure 12: [(a)](figures/hyper_threading_times_single_threaded_one_row.png), [(b)](figures/hyper_threading_times_multi_threaded_one_row.png) |
| Turbo Boost + scaling governors | `base/` + `turbo_boost_scaling_governors/` | Figure 13: [(a)](figures/turbo_boost_scaling_governors_rmads_single_threaded_one_row.png), [(b)](figures/turbo_boost_scaling_governors_rmads_multi_threaded_one_row.png) | Figure 14: [(a)](figures/turbo_boost_scaling_governors_times_single_threaded_one_row.png), [(b)](figures/turbo_boost_scaling_governors_times_multi_threaded_one_row.png) |
| Turbo Boost + scaling governors + C-states | `base/` + `turbo_boost_scaling_governors_c_states/` | Figure 15: [(a)](figures/turbo_boost_scaling_governors_c_states_rmads_single_threaded_one_row.png), [(b)](figures/turbo_boost_scaling_governors_c_states_rmads_multi_threaded_one_row.png) | Figure 16: [(a)](figures/turbo_boost_scaling_governors_c_states_times_single_threaded_one_row.png), [(b)](figures/turbo_boost_scaling_governors_c_states_times_multi_threaded_one_row.png) |
| Process pinning | `base/` + `pinning/` | Figure 17: [(a)](figures/pinned_rmads_single_threaded_one_row.png), [(b)](figures/pinned_rmads_multi_threaded_one_row.png) | Figure 18: [(a)](figures/pinned_times_single_threaded_one_row.png), [(b)](figures/pinned_times_multi_threaded_one_row.png) |
| Process priority | `base/` + `process_priority/` | Figure 19: [(a)](figures/process_priority_rmads_single_threaded_one_row.png), [(b)](figures/process_priority_rmads_multi_threaded_one_row.png) | Figure 20: [(a)](figures/process_priority_times_single_threaded_one_row.png), [(b)](figures/process_priority_times_multi_threaded_one_row.png) |
| Heap settings | `base/` + `heap/` | Figure 21: [(a)](figures/heap_rmads_single_threaded_one_row.png), [(b)](figures/heap_rmads_multi_threaded_one_row.png) | Figure 22: [(a)](figures/heap_times_single_threaded_one_row.png), [(b)](figures/heap_times_multi_threaded_one_row.png) |
| Process pinning + Hyper-Threading | `base/` + `pinned_hyper_threading/` | Figure 23: [(a)](figures/pinned_hyper_threading_rmads_single_threaded_one_row.png), [(b)](figures/pinned_hyper_threading_rmads_multi_threaded_one_row.png) | Figure 24: [(a)](figures/pinned_hyper_threading_times_single_threaded_one_row.png), [(b)](figures/pinned_hyper_threading_times_multi_threaded_one_row.png) |

The links above point to files named:

```text
figures/<analysis>_rmads_single_threaded_one_row.png
figures/<analysis>_rmads_multi_threaded_one_row.png
figures/<analysis>_times_single_threaded_one_row.png
figures/<analysis>_times_multi_threaded_one_row.png
```

Stability figures use `RMAD(%)` from the processed summaries. Their central points show the mean across the selected benchmarks, with error bars spanning the minimum and maximum. Execution-time figures use the mean of the per-benchmark `median` values, converted from milliseconds to seconds. Managed-language and unmanaged-language results are aggregated separately.

For example, Figure 5 uses the `base/` and `turbo_boost/` summaries selected by the rules above. Its two output files are `figures/turbo_boost_rmads_single_threaded_one_row.png` and `figures/turbo_boost_rmads_multi_threaded_one_row.png`.

### Wilcoxon Tables

For a selected analysis in the table below, first regenerate its original JSON reports:

```bash
python3 analysis_scripts/statistics_scripts/calculate_wilcoxon.py <analysis>
```

After reports exist for all supported analyses, regenerate the LaTeX tables:

```bash
python3 analysis_scripts/generate_wilcoxon_tables.py
```

Alternatively, `./generate_all.sh` regenerates all required reports before generating all tables.

**Inputs for each RMAD table:**

```text
wilcoxon_test_results/<analysis>/<analysis>_wilcoxon_rmads_single_threaded_report.json
wilcoxon_test_results/<analysis>/<analysis>_wilcoxon_rmads_multi_threaded_report.json
```

**Inputs for each execution-time table:**

```text
wilcoxon_test_results/<analysis>/<analysis>_wilcoxon_times_single_threaded_report.json
wilcoxon_test_results/<analysis>/<analysis>_wilcoxon_times_multi_threaded_report.json
```

The `<analysis>` value in each row identifies both the command-line argument and the input-report subdirectory. The links give the exact generated LaTeX files.

| Analysis argument | Original input reports | RMAD table | Execution-time table |
| --- | --- | --- | --- |
| `base` | [JSON reports](wilcoxon_test_results/base/) | [Table 4](wilcoxon_tables/base/base_wilcoxon_rmads_table.tex) | [Table 5](wilcoxon_tables/base/base_wilcoxon_times_table.tex) |
| `turbo_boost` | [JSON reports](wilcoxon_test_results/turbo_boost/) | [Table A1](wilcoxon_tables/turbo_boost/turbo_boost_wilcoxon_single_threaded_modified_table.tex) | [Table A2](wilcoxon_tables/turbo_boost/turbo_boost_wilcoxon_multi_threaded_modified_table.tex) |
| `scaling_governors` | [JSON reports](wilcoxon_test_results/scaling_governors/) | [Table A3](wilcoxon_tables/scaling_governors/scaling_governors_wilcoxon_single_threaded_modified_table.tex) | [Table A4](wilcoxon_tables/scaling_governors/scaling_governors_wilcoxon_multi_threaded_modified_table.tex) |
| `c_states` | [JSON reports](wilcoxon_test_results/c_states/) | [Table A5](wilcoxon_tables/c_states/c_states_wilcoxon_single_threaded_modified_table.tex) | [Table A6](wilcoxon_tables/c_states/c_states_wilcoxon_multi_threaded_modified_table.tex) |
| `hyper_threading` | [JSON reports](wilcoxon_test_results/hyper_threading/) | [Table A7](wilcoxon_tables/hyper_threading/hyper_threading_wilcoxon_single_threaded_modified_table.tex) | [Table A8](wilcoxon_tables/hyper_threading/hyper_threading_wilcoxon_multi_threaded_modified_table.tex) |
| `pinned` | [JSON reports](wilcoxon_test_results/pinned/) | [Table A9](wilcoxon_tables/pinned/pinned_wilcoxon_single_threaded_modified_table.tex) | [Table A10](wilcoxon_tables/pinned/pinned_wilcoxon_multi_threaded_modified_table.tex) |
| `process_priority` | [JSON reports](wilcoxon_test_results/process_priority/) | [Table A11](wilcoxon_tables/process_priority/process_priority_wilcoxon_single_threaded_modified_table.tex) | [Table A12](wilcoxon_tables/process_priority/process_priority_wilcoxon_multi_threaded_modified_table.tex) |
| `heap` | [JSON reports](wilcoxon_test_results/heap/) | [Table A13](wilcoxon_tables/heap/heap_wilcoxon_single_threaded_modified_table.tex) | [Table A14](wilcoxon_tables/heap/heap_wilcoxon_multi_threaded_modified_table.tex) |
| `turbo_boost_scaling_governors` | [JSON reports](wilcoxon_test_results/turbo_boost_scaling_governors/) | [Table A15](wilcoxon_tables/turbo_boost_scaling_governors/turbo_boost_scaling_governors_wilcoxon_single_threaded_modified_table.tex) | [Table A16](wilcoxon_tables/turbo_boost_scaling_governors/turbo_boost_scaling_governors_wilcoxon_multi_threaded_modified_table.tex) |
| `turbo_boost_scaling_governors_c_states` | [JSON reports](wilcoxon_test_results/turbo_boost_scaling_governors_c_states/) | [Table A17](wilcoxon_tables/turbo_boost_scaling_governors_c_states/turbo_boost_scaling_governors_c_states_wilcoxon_single_threaded_modified_table.tex) | [Table A18](wilcoxon_tables/turbo_boost_scaling_governors_c_states/turbo_boost_scaling_governors_c_states_wilcoxon_multi_threaded_modified_table.tex) |
| `pinned_hyper_threading` | [JSON reports](wilcoxon_test_results/pinned_hyper_threading/) | [Table A19](wilcoxon_tables/pinned_hyper_threading/pinned_hyper_threading_wilcoxon_single_threaded_modified_table.tex) | [Table A20](wilcoxon_tables/pinned_hyper_threading/pinned_hyper_threading_wilcoxon_multi_threaded_modified_table.tex) |

For Tables 4 and 5, the output filenames are `base_wilcoxon_rmads_table.tex` and `base_wilcoxon_times_table.tex` in `wilcoxon_tables/base/`.

For the appendix tables, the original filename convention is retained:

```text
wilcoxon_tables/<analysis>/<analysis>_wilcoxon_single_threaded_modified_table.tex
wilcoxon_tables/<analysis>/<analysis>_wilcoxon_multi_threaded_modified_table.tex
```

The `single_threaded_modified_table` suffix identifies the **RMAD table**, and `multi_threaded_modified_table` identifies the **execution-time table**. Despite these suffixes, **each file contains all applicable single-threaded and multi-threaded comparisons**. The paper-number links above identify the intended table directly.

### Other Reported Tables

The remaining computational results use the following input patterns:

**Raw baseline measurements:**

```text
results/<suite>/<environment>/<configuration>_configuration_results/base/<experiment>/<benchmark>.txt
```

**Generated measurement-iteration results:**

```text
stability_per_iterations_results/<suite>/<environment>/<configuration>_configuration_results/<experiment>_stabilities.json
```

Here, `<experiment>` is the name of the individual experiment directory, such as `recommended_config_no_stress`. The wrapper uses this same name when creating the corresponding `_stabilities.json` file.

| Paper result | Inputs | Reproduction procedure | Expected output |
| --- | --- | --- | --- |
| Table 2 — warmup evidence | Raw baseline `recommended` measurements across all five suites and environments | Run [the warmup-analysis command](#warmup-analysis). | [recommended_warmup_evidence.md](warmup_analysis_results/recommended_warmup_evidence.md) |
| Table 6(a) and 6(b) — average stability by iteration count | Per-benchmark iteration-stability JSON files for `recommended` and `mt_recommended` | Generate [the iteration-stability files](#stability-per-number-of-measurement-iterations), then apply the averaging procedure below. | Intermediate JSON files under [stability_per_iterations_results/](stability_per_iterations_results/); final table assembled manually |
| Table 7 — first stable iteration count | The same iteration-stability JSON files | Apply the per-benchmark threshold-selection procedure below. | First stable iteration counts; final table assembled manually |
| Table 8 — summary of setting effects | The stability and execution-time figures and the corresponding original Wilcoxon comparisons | Interpret the reproduced results using the original paper's discussion and recommendation criteria. | Qualitative summary; no dedicated generated table file |

**Table 6: average stability for each iteration count.** For each of 30, 40, ..., 100 measurement iterations, average the per-benchmark RMAD values within each execution environment and language group. Under `recommended`, calculate separate averages for single-threaded and multi-threaded benchmarks. Under `mt_recommended`, average the multi-threaded benchmarks. Table 6(a) uses the managed-language benchmarks; Table 6(b) uses the unmanaged-language benchmarks. Keep the five environments separate and use the benchmark classification in [descriptions/benchmarks.pdf](descriptions/benchmarks.pdf).

**Table 7: first stable iteration count.** For each benchmark and environment, select the smallest evaluated iteration count for which RMAD is below the threshold and remains below it at every larger evaluated count. Use RMAD below 1% under `recommended` and below 3% under `mt_recommended`. Include only benchmark/environment pairs whose first stable iteration count exceeds 30. For `mt_recommended`, include only the idle UMA server, idle NUMA server, and laptop. This is a per-benchmark selection step, not an average across benchmarks.

## Reproduction Scope

The complete experimental evaluation reported in the paper required more than **1069 hours of aggregate benchmark execution time**. Reproducing the entire experimental campaign therefore requires substantial computational resources and time.

Individual benchmark suites and configurations can be reproduced independently. As an indication of the expected execution time, running all benchmarks of a suite for 105 repetitions under the Recommended configuration on the idle UMA server takes approximately:

- DaCapo — 3.5 hours
- DaCapo con Scala — 0.6 hours
- Renaissance — 1.7 hours
- PolyBench/C — 4.0 hours
- PARSEC — 2.5 hours

Running all five suites once under this configuration takes approximately **12.3 hours** in total.

These values are approximate and depend on the hardware and system environment used for reproduction.

The automated figure generation covers the stability and execution-time figures (Figures 3–24). The CPU-utilization illustrations in Figures 1–2 are not generated by this analysis pipeline. Tables 6–8 require the manual aggregation, selection, or interpretation described in the mapping above.

## License

The original components of this artifact are distributed under the
MIT License (see [LICENSE](LICENSE)). Third-party components remain
subject to their respective licenses and terms
(see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).
