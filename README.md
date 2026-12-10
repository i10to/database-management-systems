# SEG2102 MongoDB indexing experiment

A Group project dedicating to research and test whether a smarter indexing strategy can give MongoDB faster query processing time. It also checks that the strategy doesn't waste storage or slow down inserts.

Main Problem:
Indexes speed up searches, but every index takes up storage and slows down inserts, due to it has to be updated each time. Too few indexes means slow queries, and too many means wasted resources. So the real question is how to pick the right ones for a given workload

Code Explanation:
benchmark.py generates fake e-commerce orders with fields like customer, category, date, region, status and price. It loads them into a local MongoDB and runs 6 typical queries, weighted by how often each one would happen. It always repeat this under 4 index setups:

- No extra indexes (this is the baseline, which scans everything)
- One index per queried field
- Compound indexes that cover two fields together
- The proposed method, which is a greedy algorithm adds whichever index cuts the weighted query time the most. it will stop as soon as it reaches 3 indexes, when the gain drops below 2%, or when an index costs too much storage or insert time.

What gets measured:
Query latency, throughput, insert time per document, index size and how these change as the data grows.

Tools used:
MongoDB community server to build the local server, and Python, the results will be an output in CSV files and graphs


(the text below is the one generated from Alyssa's chatgpt, see what to do with that later)

Use the smoke run first. The full run may take a long time because broad queries retrieve all matching documents. Reduce the maximum size if necessary and document it. Set MONGO_URI in your environment for an authenticated local instance. Never commit credentials. The script creates a uniquely named test database and retains it for inspection. It repeatedly drops only the orders collection in that new database. Remove that test database manually when no longer needed.

Outputs: raw.csv, summary.csv, execution_stats.csv, selection.json, environment.json, six PNG charts. Record CPU/RAM manually. The weighted QPS is estimated sequential throughput (inverse weighted mean latency), not concurrent server capacity. P95 is unweighted across equally sampled query types. Alternative workload is a reweighting of the same test samples, not a new concurrent workload. Count checks do not establish full document equality. Inspect representative returned IDs and query plans separately. Repeat the entire experiment on the same machine, rotate configuration order in a follow-up run, and report variability. The proposed configuration is tuned separately at each size. No claim of global optimality is made. The index storage budget and write tolerance are illustrative design choices. Code syntax checked, not executed against MongoDB in the authoring environment.
