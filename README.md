# MongoDB Workload-Aware Indexing Benchmark

This script compares four MongoDB indexing configurations on query latency, throughput, insert cost and index storage, using synthetic e-commerce order data.

## Video walkthrough

The explanatory video (code walkthrough and demo run) is here: [Google Drive recording](https://drive.google.com/drive/folders/1ICKGlQLblwCbIRguGQvrb2jriphifo-0?usp=sharing)

## Requirements

- MongoDB Community Server running locally (default address `mongodb://localhost:27017`, tested with 9.0.9)
- Python 3.10 or later (tested with 3.14.2)
- Python packages listed in `requirements.txt`: `pymongo`, `pandas`, `matplotlib`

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

3. Start the MongoDB server. The script checks the connection first and stops with an error if MongoDB cannot be reached within 5 seconds.

If your MongoDB instance needs a username and password, set the `MONGO_URI` environment variable instead of editing the code:

```bash
# Windows PowerShell
$env:MONGO_URI="mongodb://user:password@localhost:27017"
# macOS / Linux
export MONGO_URI="mongodb://user:password@localhost:27017"
```

## How to run

Run the full experiment with the following command:

```bash
python benchmark.py --sizes 10000 50000 100000 500000 --repeats 30 --out results
```

These are also the default values, so `python benchmark.py` alone runs the same experiment.

| Option | Meaning |
|---|---|
| `--sizes` | Collection sizes (number of documents) to test |
| `--repeats` | Number of times each query type is timed per configuration |
| `--out` | Folder where the outputs are saved (created if it does not exist) |

A short test run, as shown in the video:

```bash
python benchmark.py --sizes 10000 --repeats 3 --out demo_run
```

Other applications should be closed while the full run is going, because background activity affects the timings. The script creates a new database named `seg2102_bench_<timestamp>` and does not modify any existing database. Progress is printed in the terminal after each configuration, and the script ends with the message `Finished. Dedicated database retained: <database name>`.

## Test environment

Windows 10 (build 19045), Intel Core i7-12650H (10 cores / 16 threads), 16 GB DDR4-3200, Kingston 512 GB NVMe SSD, MongoDB 9.0.9, Python 3.14.2.

## Outputs

The results reported in our paper are in the `results/` folder:

| File | Contents |
|---|---|
| `raw.csv` | Every individual query timing |
| `summary.csv` | Weighted latency, p95 latency, throughput (QPS), alternative-workload latency, insert time and index size for each size and configuration |
| `execution_stats.csv` | Documents examined, index keys examined and documents returned, from MongoDB `explain` |
| `selection.json` | Indexes chosen by the proposed method (configuration D) at each size, and every candidate tested |
| `environment.json` | Operating system, Python version, MongoDB version and database name |
| `*.png` | Charts of latency, QPS, insert time, index size and alternative-workload latency against collection size, plus per-query latency at the largest size |

## Screenshots

### 1. Full benchmark run in the terminal

![Benchmark run in the terminal](screenshot_run_proof/run_proof.png)

### 2. Benchmark database in MongoDB

![Benchmark database in MongoDB](screenshot_run_proof/database_on_mongodb.png)

### 3. Weighted latency chart

![Weighted latency chart](results/latency_ms.png)
