"""
MongoDB workload-aware indexing benchmark (SEG2102).

What the code does, orderly:
  1. Generates fake (synthetic) e-commerce orders and loads them into MongoDB.
  2. Picks indexes for configuration D automatically (the proposed method).
  3. Tests four index configurations (A, B, C, D) with the same six queries.
  4. Saves timings, index sizes, insert costs and query plans to CSV/JSON files,
     and draws charts.

All data are synthetic. Only a new, dedicated database is used.

Example:
  python benchmarkcopy.py --sizes 10000 --repeats 3 --out smoke_results
"""

import argparse
import itertools
import json
import os
import platform
import random
import statistics
import time
from datetime import datetime, timedelta
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from pymongo import MongoClient


# =============================================================================
# 1. COMMAND-LINE OPTIONS
# =============================================================================

parser = argparse.ArgumentParser()
parser.add_argument('--sizes', nargs='+', type=int, default=[10000, 50000, 100000, 500000])  # collection sizes to test
parser.add_argument('--repeats', type=int, default=30)    # how many times each query is run per configuration
parser.add_argument('--out', default='results')           # output folder
args = parser.parse_args()

OUT = Path(args.out)
OUT.mkdir(parents=True, exist_ok=True)


# =============================================================================
# 2. CONNECT TO MONGODB
# =============================================================================

# The connection string comes from the MONGO_URI environment variable if set,
# so passwords never have to be written in the code.
client = MongoClient(os.getenv('MONGO_URI', 'mongodb://localhost:27017'), serverSelectionTimeoutMS=5000)
client.admin.command('ping')  # stop early with an error if MongoDB is not running

# A brand-new database with a timestamp in its name, so no existing data is touched.
db = client['seg2102_bench_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f')]
c = db.orders  # the collection used for all tests


# =============================================================================
# 3. DATA SETTINGS
# =============================================================================

base = datetime(2026, 1, 1)  # all order dates fall in 2026
cats = ['Electronics', 'Fashion', 'Home', 'Sports', 'Books']
regions = ['Selangor', 'Johor', 'Penang']
statuses = ['Delivered', 'Pending', 'Cancelled']


# =============================================================================
# 4. WORKLOAD WEIGHTS (how often each query Q1..Q6 happens)
# =============================================================================

#          Q1   Q2   Q3   Q4   Q5   Q6
weights = [.30, .25, .20, .10, .10, .05]  # primary workload
alt     = [.10, .10, .10, .25, .25, .20]  # alternative workload (sensitivity check)


# =============================================================================
# 5. INDEX LISTS
# =============================================================================

# Candidate indexes. Configuration D chooses from these; C uses some of them.
# Python counts list positions from 0.
indexes = [
    [('customer_id', 1)],                      # indexes[0]  for Q1
    [('category', 1)],                         # indexes[1]  for Q2
    [('category', 1), ('order_date', -1)],     # indexes[2]  compound, for Q2 and Q3
    [('region', 1), ('order_status', 1)],      # indexes[3]  compound, for Q4
    [('total_cents', 1)],                      # indexes[4]  for Q5
    [('order_date', -1)],                      # indexes[5]  for Q6
]

# One single-field index per queried field. Used by configuration B.
singles = [
    [('customer_id', 1)],
    [('category', 1)],
    [('order_date', -1)],
    [('region', 1)],
    [('order_status', 1)],
    [('total_cents', 1)],
]


# =============================================================================
# 6. DATA GENERATION AND LOADING
# =============================================================================

def docs(n, seed, offset=0):
    """Yield n fake orders. The same seed always gives the same orders."""
    r = random.Random(seed)
    for i in range(n):
        q = r.randint(1, 5)              # quantity
        price = r.randint(500, 50000)    # unit price in cents
        # NOTE: the order of the r.* calls below must not change,
        # otherwise a different dataset would be generated.
        yield {
            '_id': offset + i,
            'customer_id': r.randrange(5000),
            'category': r.choice(cats),
            'region': r.choice(regions),
            'order_status': r.choice(statuses),
            'order_date': base + timedelta(days=r.randrange(365)),
            'quantity': q,
            'unit_cents': price,
            'total_cents': q * price,
        }


def load(n):
    """Drop the collection, recreate it with a schema validator, and insert n orders."""
    c.drop()

    # Data integrity: MongoDB rejects documents that break these rules.
    validator = {
        '$jsonSchema': {
            'bsonType': 'object',
            'required': ['customer_id', 'category', 'order_date', 'total_cents'],
            'properties': {
                'customer_id': {'bsonType': 'int'},
                'category': {'bsonType': 'string'},
                'order_date': {'bsonType': 'date'},
                'total_cents': {'bsonType': 'int', 'minimum': 0},
            },
        }
    }
    db.create_collection('orders', validator=validator)

    # Insert in batches of 5,000 so memory use stays small.
    generator = docs(n, 42)
    while True:
        batch = list(itertools.islice(generator, 5000))
        if not batch:
            break
        c.insert_many(batch)


def configure(spec):
    """Remove all secondary indexes, then create the ones listed in spec."""
    c.drop_indexes()
    for idx in spec:
        c.create_index(idx)


# =============================================================================
# 7. THE SIX QUERIES (Q1..Q6)
# =============================================================================

def workload(seed, count):
    """
    Return `count` rounds of the six queries, each with random values.
    Each query is a pair: (filter, sort). An empty sort [] means no sorting.
    """
    r = random.Random(seed)
    rounds = []
    for _ in range(count):
        # NOTE: the order of the r.* calls below must not change,
        # otherwise different query values would be generated.

        # Q1: all orders of one customer
        q1 = ({'customer_id': r.randrange(5000)}, [])

        # Q2: all orders in one category
        q2 = ({'category': r.choice(cats)}, [])

        # Q3: one category's orders within a 30-day window
        q3_category = r.choice(cats)
        d = r.randrange(300)
        q3 = ({'category': q3_category,
               'order_date': {'$gte': base + timedelta(days=d),
                              '$lt': base + timedelta(days=d + 30)}}, [])

        # Q4: orders with one region and one status
        q4 = ({'region': r.choice(regions), 'order_status': r.choice(statuses)}, [])

        # Q5: orders whose total is inside a 5,000-cent band
        p = r.randrange(500, 50000)
        q5 = ({'total_cents': {'$gte': p, '$lt': p + 5000}}, [])

        # Q6: the 100 most recent orders (no filter, sort by date newest first)
        q6 = ({}, [('order_date', -1)])

        rounds.append([q1, q2, q3, q4, q5, q6])
    return rounds


def cursor(q):
    """Send one query to MongoDB. Sorted queries (Q6) only return the first 100."""
    filt, sort = q
    cur = c.find(filt)
    if sort:
        cur = cur.sort(sort)
        return cur.limit(100)
    return cur


# =============================================================================
# 8. MEASUREMENTS
# =============================================================================

def measure(q):
    """Run one query and return (time in ms, number of documents returned)."""
    t = time.perf_counter()
    result = list(cursor(q))  # list() forces all documents to be fetched
    ms = (time.perf_counter() - t) * 1000
    return ms, len(result)


def read_test(w):
    """
    Time every query in workload w.
    Returns a list of (query position 0-5, ms, count).
    """
    # Warm-up: run the first round once without recording it.
    for q in w[0]:
        measure(q)

    rows = []
    for i, round_queries in enumerate(w):
        # Shuffle the order of the six queries in each round (seeded, so repeatable).
        order = list(range(6))
        random.Random(i).shuffle(order)
        for j in order:
            ms, count = measure(round_queries[j])
            rows.append((j, ms, count))
    return rows


def storage():
    """Total size of all indexes on the collection, in MB."""
    client.admin.command('fsync')  # flush to disk first, so the size is up to date
    return db.command('collStats', 'orders')['totalIndexSize'] / 1048576


def write_test(n):
    """Insert cost: median ms per document over 5 runs of inserting 500 documents."""
    times = []
    for _ in range(5):
        batch = list(docs(500, 99, n))
        t = time.perf_counter()
        c.insert_many(batch)
        ms = (time.perf_counter() - t) * 1000 / len(batch)
        c.delete_many({'_id': {'$gte': n}})  # remove them again
        times.append(ms)
    return statistics.median(times)


def weighted(rows, w):
    """Weighted latency: average time of each query x its weight, summed."""
    terms = []
    for j in range(6):
        times_j = [x[1] for x in rows if x[0] == j]   # all timings of query j
        terms.append(w[j] * statistics.mean(times_j))
    return sum(terms)


# =============================================================================
# 9. PROPOSED METHOD D: GREEDY WORKLOAD-AWARE INDEX SELECTION
# =============================================================================

def select(n):
    """
    Pick at most three indexes from `indexes`, one per round, using tuning queries only.
    Returns (chosen indexes, log of every candidate tried).
    """
    tuning = workload(100, 20)  # tuning queries (different seed from the test queries)

    # Baseline: no secondary indexes.
    configure([])
    current = weighted(read_test(tuning), weights)
    base_size = storage()
    base_write = write_test(n)

    chosen = []
    log = []

    for step in range(3):
        # Re-time the indexes chosen so far, so the comparison below uses fresh numbers.
        configure([indexes[i] for i in chosen])
        current = weighted(read_test(tuning), weights)

        options = []
        for k, idx in enumerate(indexes):
            if k in chosen:
                continue

            # Try adding candidate k and measure it.
            configure([indexes[i] for i in chosen + [k]])
            size = storage()
            wr = write_test(n)
            latency = weighted(read_test(tuning), weights)

            # Budgets: extra index storage and insert slow-down must stay within limits.
            storage_ok = size - base_size <= max(1, n * 100 / 1048576)    # max(1 MB, 100 bytes per document)
            write_ok = wr <= max(base_write * 2, base_write + .05)         # at most 2x baseline (or +0.05 ms)
            feasible = storage_ok and write_ok

            log.append({'step': step, 'candidate': k, 'latency_ms': latency,
                        'index_mb': size, 'insert_ms': wr, 'feasible': feasible})
            if feasible:
                options.append((latency, k))

        if not options:
            break  # no candidate fits the budgets

        latency, k = min(options)  # fastest feasible candidate
        if latency >= current * .98:
            break  # less than 2% improvement: not worth another index

        chosen.append(k)
        current = latency

    return [indexes[i] for i in chosen], log


# =============================================================================
# 10. MAIN EXPERIMENT
# =============================================================================

raw = []         # every single query timing        -> raw.csv
summaries = []   # one row per size and configuration -> summary.csv
plans = []       # explain() statistics              -> execution_stats.csv
selections = []  # what D chose at each size         -> selection.json

for n in args.sizes:
    # Choose D's indexes for this collection size.
    load(n)
    chosen, log = select(n)
    selections.append({'size': n, 'selected': chosen, 'tuning': log})

    # ---- The four index configurations ----
    configs = {
        'A_baseline': [],                     # A: no secondary indexes
        'B_single': singles,                  # B: six single-field indexes
        'C_compound': [indexes[0],            # C: hand-designed compound set
                       indexes[2],
                       indexes[3],
                       indexes[4],
                       indexes[5]],
        'D_proposed': chosen,                 # D: chosen by select() above
    }

    test = workload(200, args.repeats)  # test queries (same for all four configurations)
    expected = None

    for name, spec in configs.items():
        load(n)
        configure(spec)
        rows = read_test(test)

        # Correctness check: every configuration must return the same number of documents.
        counts = [(j, count) for j, ms, count in rows]
        if expected is None:
            expected = counts
        assert counts == expected, 'Query result count mismatch'

        for j, ms, count in rows:
            raw.append({'size': n, 'method': name, 'query': j + 1, 'latency_ms': ms, 'count': count})

        latency = weighted(rows, weights)
        all_times = [x[1] for x in rows]
        summaries.append({
            'size': n,
            'method': name,
            'latency_ms': latency,
            'p95_ms': float(pd.Series(all_times).quantile(.95)),
            'weighted_qps': 1000 / latency,
            'alternative_latency_ms': weighted(rows, alt),
            'insert_ms': write_test(n),
            'index_mb': storage(),
        })

        # Query plans: how many documents and index keys MongoDB examined.
        for j, (filt, sort) in enumerate(test[0]):
            cmd = {'find': 'orders', 'filter': filt}
            if sort:
                cmd.update(sort=dict(sort), limit=100)
            e = db.command('explain', cmd, verbosity='executionStats')['executionStats']
            plans.append({'size': n, 'method': name, 'query': j + 1,
                          'docs_examined': e['totalDocsExamined'],
                          'keys_examined': e['totalKeysExamined'],
                          'returned': e['nReturned']})

        print(n, name, round(latency, 3), flush=True)

    # Save after every size, so results survive if a later size crashes.
    pd.DataFrame(raw).to_csv(OUT / 'raw.csv', index=False)
    pd.DataFrame(summaries).to_csv(OUT / 'summary.csv', index=False)
    pd.DataFrame(plans).to_csv(OUT / 'execution_stats.csv', index=False)
    (OUT / 'selection.json').write_text(json.dumps(selections, indent=2))


# =============================================================================
# 11. ENVIRONMENT INFO AND CHARTS
# =============================================================================

environment = {
    'platform': platform.platform(),
    'python': platform.python_version(),
    'mongodb': client.server_info()['version'],
    'database': db.name,
    'repeats': args.repeats,
}
(OUT / 'environment.json').write_text(json.dumps(environment, indent=2))

s = pd.DataFrame(summaries)
for metric in ['latency_ms', 'weighted_qps', 'insert_ms', 'index_mb', 'alternative_latency_ms']:
    ax = s.pivot(index='size', columns='method', values=metric).plot(marker='o')
    ax.set(xlabel='Documents', ylabel=metric, title=metric.replace('_', ' ').title())
    plt.tight_layout()
    plt.savefig(OUT / (metric + '.png'), dpi=200)
    plt.close()

r = pd.DataFrame(raw)
largest = r[r['size'] == max(args.sizes)]
ax = largest.groupby(['query', 'method']).latency_ms.mean().unstack().plot.bar()
ax.set(ylabel='Mean latency (ms)', title='Query type comparison')
plt.tight_layout()
plt.savefig(OUT / 'query_types.png', dpi=200)
plt.close()

print('Finished. Dedicated database retained:', db.name)
