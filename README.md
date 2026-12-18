# MongoDB Workload-Aware Indexing Experiment

SEG2102 group project comparing MongoDB indexing strategies for read latency, throughput, storage, and insert cost.

The experiment tests whether a workload-aware strategy can improve query performance without making indexes excessively large or writes prohibitively slow.

## Research question

Indexes can improve reads, but every index consumes storage and requires maintenance during writes. Adding an index for every field is therefore not always beneficial.

This project compares fixed and workload-aware index configurations using synthetic order data and controlled query workloads.

## Requirements

- MongoDB Community Server
- Python 3.10 or later
- Python packages:
  - `pymongo`
  - `pandas`
  - `matplotlib`

Install the Python dependencies:

```bash
python -m pip install -r requirements.txt
```

## Setup

Start a local MongoDB instance on `mongodb://localhost:27017`, or set `MONGO_URI` to an authenticated instance:

```bash
export MONGO_URI="mongodb://localhost:27017"
```

For Windows PowerShell:

```powershell
$env:MONGO_URI = "mongodb://localhost:27017"
```

Do not commit database credentials. The script creates and uses a dedicated database named with the pattern `seg2102_bench_<timestamp>`.

## Running the benchmark

Run a quick smoke test:

```bash
python benchmark.py --sizes 10000 --repeats 3 --out smoke_results
```

Run the default benchmark:

```bash
python benchmark.py
```

The default collection sizes are 10,000, 50,000, 100,000, and 500,000 documents, with 30 measurements per query. Broad queries can take a long time, especially at larger sizes. Reduce `--sizes` or `--repeats` for shorter runs.

Useful options:

| Option | Description | Default |
| --- | --- | --- |
| `--sizes` | One or more collection sizes | `10000 50000 100000 500000` |
| `--repeats` | Query-measurement repeats | `30` |
| `--out` | Directory for CSV, JSON, and PNG outputs | `results` |

The script retains its dedicated database after the run. Remove the database manually when it is no longer needed.

## Synthetic dataset

All documents are synthetic. Data is generated deterministically with random seed `42`, so the same collection size produces the same documents.

The `orders` collection has a JSON Schema validator that requires `customer_id`, `category`, `order_date`, and `total_cents`, checks their types, and rejects negative totals. Documents are inserted in batches of 5,000.

| Field | Type | Possible values |
| --- | --- | --- |
| `_id` | integer | Sequential order number |
| `customer_id` | integer | `0` to `4999` |
| `category` | string | `Electronics`, `Fashion`, `Home`, `Sports`, `Books` |
| `region` | string | `Selangor`, `Johor`, `Penang` |
| `order_status` | string | `Delivered`, `Pending`, `Cancelled` |
| `order_date` | date | One day in 2026 |
| `quantity` | integer | `1` to `5` |
| `unit_cents` | integer | `500` to `50000` |
| `total_cents` | integer | `quantity * unit_cents` |

## Workloads and index configurations

The benchmark uses six query types. The primary and alternative weights represent how frequently each query occurs in a workload.

| ID | Query | Primary weight | Alternative weight |
| --- | --- | ---:| ---:|
| Q1 | Orders for one `customer_id` | 0.30 | 0.10 |
| Q2 | Orders in one `category` | 0.25 | 0.10 |
| Q3 | One `category` within a 30-day date range | 0.20 | 0.10 |
| Q4 | One `region` and `order_status` | 0.10 | 0.25 |
| Q5 | Order total within a 5,000-cent range | 0.10 | 0.25 |
| Q6 | 100 most recent orders by descending `order_date` | 0.05 | 0.20 |

Each run compares:

- **A: Baseline** - no secondary indexes
- **B: Single-field** - one index for each query field
- **C: Compound** - hand-designed compound and single-field indexes
- **D: Proposed** - up to three indexes selected separately for each collection size

The proposed configuration is chosen with a greedy tuning procedure. It evaluates candidate indexes, accepts only candidates within the storage and write-cost limits, and stops if the next candidate does not reduce weighted latency by at least 2%.

## Measurements

For each configuration, the script measures:

- Mean and 95th-percentile query latency
- Weighted and alternative-workload latency
- Estimated sequential weighted QPS
- Insert time per document
- Total secondary-index storage
- MongoDB documents and keys examined
- Query result counts

Weighted QPS is the inverse of weighted mean latency. It represents estimated sequential throughput, not concurrent server capacity.

P95 latency is calculated across equally sampled query measurements, without workload weighting. The alternative workload is a reweighting of the same test samples, not a separate concurrent workload.

Count checks verify that result counts match across configurations. They do not establish that the documents returned are identical, so representative IDs and query plans should also be inspected.

## Smoke-test results

The included `smoke_results` run used 10,000 documents and 3 repeats. Its environment was Windows 10, Python 3.14.2, and MongoDB 9.0.9.

| Method | Weighted latency | Weighted QPS | Insert ms/document | Secondary index storage |
| --- | ---:| ---:| ---:| ---:|
| Baseline | 6.985 ms | 143.2 | 0.0086 ms | 0.0039 MB |
| Single-field | 4.576 ms | 218.5 | 0.0286 ms | 0.5234 MB |
| Compound | 4.187 ms | 238.9 | 0.0248 ms | 0.5117 MB |
| Proposed | 4.737 ms | 211.1 | 0.0221 ms | 0.2813 MB |

In this small smoke run, the compound configuration had the lowest weighted latency. The proposed configuration improved latency by about 32% over the baseline while using less storage than the fixed configurations.

These results are illustrative only. Smoke tests do not establish that the proposed strategy is generally optimal. Full-size runs, additional repetitions, and results across different machines are needed.

## Generated outputs

The output directory contains:

| File | Contents |
| --- | --- |
| `raw.csv` | Every measured query result |
| `summary.csv` | Aggregated latency, throughput, insert, and storage metrics |
| `execution_stats.csv` | Documents examined, keys examined, and returned counts |
| `selection.json` | Greedy index-selection candidates and decisions |
| `environment.json` | Platform, Python, MongoDB, and database details |
| `*.png` | Charts for latency, throughput, insert cost, storage, and query types |

CPU and RAM should be recorded manually for comparable experiment reports.

## Experimental caveats

- Run the full experiment repeatedly on the same machine.
- Rotate configuration order in follow-up runs to reduce ordering effects.
- Report variability across runs.
- Record CPU, memory, MongoDB, Python, and OS versions.
- The index storage budget and write tolerance are illustrative design choices.
- The proposed configuration is tuned separately at each collection size; no claim of global optimality is made.
- Verify representative result IDs and query plans in addition to result counts.
