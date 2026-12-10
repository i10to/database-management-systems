# SEG2102 MongoDB indexing experiment
Install MongoDB Community Server and Python 3.10+. Start MongoDB locally. In this folder run:

    python -m pip install -r requirements.txt
    python benchmark.py --sizes 1000 --repeats 3 --out smoke_results
    python benchmark.py --sizes 10000 50000 100000 500000 --repeats 30 --out results

Use the smoke run first. The full run may take a long time because broad queries retrieve all matching documents. Reduce the maximum size if necessary and document it. Set MONGO_URI in your environment for an authenticated local instance. Never commit credentials. The script creates a uniquely named test database and retains it for inspection. It repeatedly drops only the orders collection in that new database. Remove that test database manually when no longer needed.

Outputs: raw.csv, summary.csv, execution_stats.csv, selection.json, environment.json, six PNG charts. Record CPU/RAM manually. The weighted QPS is estimated sequential throughput (inverse weighted mean latency), not concurrent server capacity. P95 is unweighted across equally sampled query types. Alternative workload is a reweighting of the same test samples, not a new concurrent workload. Count checks do not establish full document equality. Inspect representative returned IDs and query plans separately. Repeat the entire experiment on the same machine, rotate configuration order in a follow-up run, and report variability. The proposed configuration is tuned separately at each size. No claim of global optimality is made. The index storage budget and write tolerance are illustrative design choices. Code syntax checked, not executed against MongoDB in the authoring environment.
