# SEG2102 MongoDB indexing experiment

A Group project dedicating to research and test whether a smarter indexing strategy can give MongoDB faster query processing time. It also checks that the strategy doesn't waste storage or slow down inserts.

1. Background

Indexes speed up reads, but every index takes disk space and slows down writes, because MongoDB has to update each index on every insert, making it slower too. Indexing every field therefore is not always a solution. A workload-aware strategy chooses indexes based on which queries actually run and how often, and stops adding indexes once the extra benefit no longer justifies the cost
("workload" means "the searches peoples do")
 
3. What the program does in order:

   - Measure query latency and throughput with no secondary as our baseline.
   - Compare a naive single-filed indexing approach against hand-designed compound indexes
   - Implement a greedy, workload-aware index selection method with storage and write-cost limits.
   - Evaluate how each configuration scales from small to large collections.
   - Check how sensitive each configuration is to change in query mixes.
  
4. Tools we use:

   - MongoDB community server running locally on one of the group member's laptop (default address, mongodb://localhost:27017)
   - Python 3.10 on vscode IDE
   - Python packages: pymongo, pandas, matplotlib

5. Data explanation
   Every data we use here are not real(synthetic) and was generated with a fixed random seed (42), so every run produces the same documents. Each document in the **orders** has these variables:
   
Colons can be used to align columns.

| Variables     | Type          | Values  |
| ------------- |:-------------:| -----:|
| _id           | int           | Sequential order number |
| customer_id   | int           |   0 to 4999 |
| category      | string        |    Electronics, Fashion, Home, Sports, Books |
| region        | string        | Selangor, Johor, Penang |
| order_status  | string        |   Delivered, Pending, Cancelled |
| order_date    | date          |    	A day in 2026 |
| quantity      | int           | 1 to 5 |
| unit_cents    | int           |   	500 to 50000 (price in cents) |
| total_cents   | int           |    quantity * unit_cents |

The collection has a JSON schema validator that requires customer_id, category, order_date and total_cents, checks their types and reject negative totals. Documents are inserted in batches of 5000.

5. The queries
   Workload

   Six query types are used. Each has a weight for how often it occurs in the primary workload, and a second weight for an alternative workload used in the sensitivity check.

|   #   | query                                                               | Primary weight| Alternative weight  |
| ----- | --------------------------------------------------------------------|:-------  ----:| -------------------:|
|  q1   | Orders of one customer (customer_id = x)                            | 0.30          | 0.10 |
|  q2   | Orders in one category                                              | 0.25          | 0.10 |
|  q3   | One category within a 30-day date range                             | 0.20          | 0.10 |
|  q4   | Region + order status                                               | 0.10          | 0.25 |
|  q5   | Order total within a 5,000-cent band                                | 0.10          | 0.25 |
|  q6   |100 most recent orders (sort by order_date descending, limit 100)    | 0.05          | 0.25 |
  
   
Query latency, throughput, insert time per document, index size and how these change as the data grows.

Tools used:
MongoDB community server to build the local server, and Python, the results will be an output in CSV files and graphs


(the text below is the one generated from Alyssa's chatgpt, see what to do with that later)

Use the smoke run first. The full run may take a long time because broad queries retrieve all matching documents. Reduce the maximum size if necessary and document it. Set MONGO_URI in your environment for an authenticated local instance. Never commit credentials. The script creates a uniquely named test database and retains it for inspection. It repeatedly drops only the orders collection in that new database. Remove that test database manually when no longer needed.

Outputs: raw.csv, summary.csv, execution_stats.csv, selection.json, environment.json, six PNG charts. Record CPU/RAM manually. The weighted QPS is estimated sequential throughput (inverse weighted mean latency), not concurrent server capacity. P95 is unweighted across equally sampled query types. Alternative workload is a reweighting of the same test samples, not a new concurrent workload. Count checks do not establish full document equality. Inspect representative returned IDs and query plans separately. Repeat the entire experiment on the same machine, rotate configuration order in a follow-up run, and report variability. The proposed configuration is tuned separately at each size. No claim of global optimality is made. The index storage budget and write tolerance are illustrative design choices. Code syntax checked, not executed against MongoDB in the authoring environment.
