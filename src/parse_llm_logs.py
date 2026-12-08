import math
import sys
from pathlib import Path
from statistics import mean, median, quantiles
import json

TOKEN_THRESHOLD = 1000

#-----------------------------reading----------------------------------------

def read_logs(filename):
    records = []

    with open(filename, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)
                records.append(record)

            except json.JSONDecodeError as error:
                print(
                    f"Line {line_number}: invalid JSON: {error}",
                    file=sys.stderr)
                sys.exit(1)

    return records

#-------------------------------validation------------------------------------

def parse_tokens(value):
    if type(value) is int and value >= 0:
        return value

    return None

def parse_latency(value):
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        return None

    return value

def get_valid_records(records):
    valid_records = []

    for line_number, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            print(f"Line {line_number} is not a JSON-object. Skipped.", file=sys.stderr)
            continue

        tokens = parse_tokens(record.get("tokens_used"))

        if tokens is None:
            print(
                f"Line {line_number}: invalid or missing tokens_used. Skipped.",
                file=sys.stderr
            )
            continue

        valid_records.append(record)

    return valid_records

#------------------------filtering-------------------------------------------

def filter_records(records, threshold):
    return [
        record for record in records
        if record["tokens_used"] > threshold
    ]

def get_valid_latencies(records):
    latencies = []

    for line_number, record in enumerate(records, start=1):
        latency = record.get("latency_ms")

        parsed_latency = parse_latency(latency)
        if parsed_latency is None:
            print(
                f"Warning: line {line_number}: "
                f"invalid latency_ms. Ignored in latency metrics.",
                file=sys.stderr
            )
            continue

        latencies.append(parsed_latency)

    return latencies

def save_filtered_logs(filename, records):
    with open(filename, "w", encoding="utf-8") as file:

        json.dump(
            records,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False)
        file.write("\n")

#-------------------------reporting-------------------------------------

def create_report(parsed_records, valid_records, filtered_records, latencies, threshold):
    total_tokens = sum(record["tokens_used"] for record in filtered_records)

    return {
        "total_entries": len(parsed_records),
        "valid_token_entries": len(valid_records),
        "filtered_entries": len(filtered_records),
        "token_threshold": threshold,
        "total_tokens": total_tokens,
        "avg_latency_ms": (
            round(mean(latencies), 1) if latencies else None
        ),
        "median_latency_ms": (
            median(latencies) if latencies else None
        ),
        "extra_latency_metric": {
        "name": "max_latency_ms",
        "value": max(latencies) if latencies else None
        }
    }

def save_report(filename, report):
    with open(filename, "w", encoding="utf-8") as file:

        json.dump(report, file, indent=4, ensure_ascii=False, allow_nan=False)

#--------------------main-------------------------------------

def main():
    base_dir = Path(__file__).resolve().parent

    input_path = base_dir / "data" / "logs.json"
    results_dir = base_dir / "results"

    filtered_path = results_dir / "filtered_logs.json"
    report_path = results_dir / "report.json"

    try:
        parsed_records = read_logs(input_path)

        # Handle an empty file
        if not parsed_records:
            print(
                "Warning: input file is empty. An empty report will be generated.",
                file=sys.stderr
            )

        print("Parsed entries:", len(parsed_records))

        valid_records = get_valid_records(parsed_records)
        print("Valid entries:", len(valid_records))

        filtered_records = filter_records(
            valid_records,
            TOKEN_THRESHOLD
        )

        print("Filtered entries:", len(filtered_records))
        print("Threshold:", TOKEN_THRESHOLD)

        # Calculate latency metrics for filtered records
        latencies = get_valid_latencies(filtered_records)

        # Create results directory if it does not exist
        results_dir.mkdir(parents=True, exist_ok=True)

        save_filtered_logs(filtered_path, filtered_records)

        report = create_report(
            parsed_records,
            valid_records,
            filtered_records,
            latencies,
            TOKEN_THRESHOLD
        )

        save_report(report_path, report)

        print("Report saved:", report_path)
        print("Filtered logs saved:", filtered_path)

    except (FileNotFoundError, PermissionError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    return 0

if __name__ == "__main__":
    sys.exit(main())
