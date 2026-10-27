#!/usr/bin/env python3

import sys
import os
import re
import statistics
import json

results_dir = sys.argv[1]
output_file = sys.argv[2]
TIMING_RE = re.compile(r"===== DaCapo .* (?:completed warmup \d+|PASSED) in ([0-9.]+) msec =====")

results = []

for file in os.listdir(results_dir):
    if file.endswith(".txt") and file != "commands.txt":
        with open(os.path.join(results_dir, file), "r") as f:
            benchmark = file.split(".txt")[0].strip()

            lines = [line.rstrip() for line in f]
            times = []
            for line in lines:
                    match = TIMING_RE.search(line)
                    if match:
                            times.append(float(match.group(1)))
            times = times[5:]

            stabilities = {}

            for iteration_count in range(30, 101, 10):
                current_times = times[:iteration_count]
                assert len(current_times) == iteration_count

                median = statistics.median(current_times)
                mad = statistics.median(
                    [abs(x - median) for x in current_times]
                )
                rmad = mad / median * 100

                stabilities[iteration_count] = rmad

            results.append({
                "benchmark": benchmark,
                "stabilities": stabilities
            })

results.sort(key=lambda result: result["benchmark"])

with open(output_file, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=4)
