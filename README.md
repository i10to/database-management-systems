# MongoDB Workload-Aware Indexing Benchmark

This notebook compares four MongoDB indexing configurations on query latency, throughput, insert cost and index storage, using synthetic e-commerce order data.

## Video walkthrough

The explanatory video (code walkthrough and demo run) is here: [Google Drive recording](https://drive.google.com/drive/folders/1ICKGlQLblwCbIRguGQvrb2jriphifo-0?usp=sharing)

## Requirements

- MongoDB Community Server running locally (default address `mongodb://localhost:27017`, tested with 9.0.9)
- Python 3.10 or later (tested with 3.12.10)
- Python packages listed in `requirements.txt`: `pymongo`, `pandas`, `matplotlib`, `notebook`

## Installation

1. Clone the repository and move into the folder:

```bash
git clone https://github.com/i10to/database-management-systems.git
cd database-management-systems
```

2. Install the Python packages:

```bash
python -m pip install -r requirements.txt
```

3. Start the MongoDB server. The notebook checks the connection in section 3 and stops with an error if MongoDB cannot be reached within 5 seconds.

If your MongoDB instance needs a username and password, set the `MONGO_URI` environment variable before opening the notebook, instead of editing the code:

```bash
# Windows PowerShell
$env:MONGO_URI="mongodb://user:password@localhost:27017"
# macOS / Linux
export MONGO_URI="mongodb://user:password@localhost:27017"
```

## How to run

All the code is in `benchmark.ipynb`. Open it from the project folder:

```bash
python -m notebook
```

1. In the browser page that opens, click `benchmark.ipynb`.
2. Choose **Run > Run All Cells**.

The settings are in section 2 of the notebook. It is saved with the full experiment selected:

| Setting | Meaning | Full run | Demo run |
|---|---|---|---|
| `SIZES` | Collection sizes (number of documents) to test | `[10000, 50000, 100000, 500000]` | `[10000]` |
| `REPEATS` | Number of times each query type is timed per configuration | `30` | `3` |
| `OUT_FOLDER` | Folder where the outputs are saved (created if it does not exist) | `'full_run'` | `'demo_run'` |

The full run took about 22 minutes on our computer. For the short demo run, change these three values to the ones in the last column before running the cells.

Other applications should be closed while the full run is going, because background activity affects the timings. The notebook creates a new database named `seg2102_bench_<timestamp>` and does not modify any existing database. Progress is printed under section 9 after each configuration, and the notebook ends with the message `Finished. Dedicated database retained: <database name>`.

## Test environment

Windows 10 (build 19045), Intel Core i7-12650H (10 cores / 16 threads), 16 GB DDR4-3200, Kingston 512 GB NVMe SSD, MongoDB 9.0.9, Python 3.12.10.

## Outputs

The outputs of the full run are in `full_run/`, and the outputs of the demo run are in `demo_run/`. Both folders contain the same files:

| File | Contents |
|---|---|
| `raw.csv` | Every individual query timing |
| `summary.csv` | Weighted latency, p95 latency, throughput (QPS), alternative-workload latency, insert time and index size for each size and configuration |
| `execution_stats.csv` | Documents examined, index keys examined and documents returned, from MongoDB `explain` |
| `selection.json` | Indexes chosen by the proposed method (configuration D) at each size, and every candidate tested |
| `environment.json` | Operating system, Python version, MongoDB version and database name |
| `*.png` | Charts of latency, QPS, insert time, index size and alternative-workload latency against collection size, plus per-query latency at the largest size |

## Screenshots

### 1. Full benchmark run in the notebook

![Full benchmark run in the notebook](full_run_proof.png)

### 2. Weighted latency chart

![Weighted latency chart](full_run/latency_ms.png)
