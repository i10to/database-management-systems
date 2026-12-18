# MongoDB Workload-Aware Indexing Benchmark

This script compares four MongoDB indexing configurations on query latency, throughput, insert cost and index storage, using synthetic e-commerce order data.

## Requirements

- MongoDB Community Server running locally (default address `mongodb://localhost:27017`)
- Python 3.10 or later
- Python packages listed in `requirements.txt`: `pymongo`, `pandas`, `matplotlib`

## Installation

1. Clone the repository and move into the folder:

```bash
git clone https://github.com/<your-username>/<repo-name>.git
cd <repo-name>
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

| Option | Meaning |
|---|---|
| `--sizes` | Collection sizes (number of documents) to test |
| `--repeats` | Number of times each query type is timed per configuration |
| `--out` | Folder where the outputs are saved (created if it does not exist) |

The full run takes around 25 minutes. Other applications should be closed while it runs, because background activity affects the timings. The script creates a new database named `seg2102_bench_<timestamp>` and does not modify any existing database. Progress is printed in the terminal after each configuration, and the script ends with the message `Finished. Dedicated database retained: <database name>`.

## Outputs

All outputs are saved in the `results/` folder:

| File | Contents |
|---|---|
| `raw.csv` | Every individual query timing |
| `summary.csv` | Weighted latency, p95 latency, throughput (QPS), alternative-workload latency, insert time and index size for each size and configuration |
| `execution_stats.csv` | Documents examined, index keys examined and documents returned, from MongoDB `explain` |
| `selection.json` | Indexes chosen by the proposed method (configuration D) at each size, and every candidate tested |
| `environment.json` | Operating system, Python version, MongoDB version and database name |
| `*.png` | Charts of latency, QPS, insert time, index size and alternative-workload latency against collection size, plus per-query latency at the largest size |

## Screenshots

### 1. MongoDB server running

![MongoDB server running](screenshots/mongodb.png)

### 2. Running the benchmark

![Benchmark command and terminal output](screenshots/run.png)

### 3. Completed run

![Finished message in the terminal](screenshots/finished.png)

### 4. Output files

![Files in the results folder](screenshots/results-folder.png)

### 5. Sample chart

![Weighted latency chart](screenshots/latency_ms.png)
