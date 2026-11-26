#!/usr/bin/env python3
"""Real database runs behind Sections 5.2 and 5.3 of ch/backend-system-design.html.

  index     PostgreSQL 16: one query on 2M photo rows, without and with a B-tree index (EXPLAIN ANALYZE)
  anomalies PostgreSQL 16: lost update under READ COMMITTED, the REPEATABLE READ error, write skew under
            REPEATABLE READ and the SERIALIZABLE error (two real connections interleaved step by step)
  lsm       SQLite (B-tree) versus RocksDB (LSM, via rocksdict): 1M random-key inserts, time and write amplification

Setup used: apt-get install postgresql; service postgresql start; createdb shop; pip install "psycopg[binary]" rocksdict
Run: python3 db_experiments.py [index|anomalies|lsm]
"""
import sys, time, os, random, shutil, sqlite3, tempfile
import psycopg

DSN = 'dbname=shop'


def index():
    c = psycopg.connect(DSN, autocommit=True)
    c.execute('drop table if exists photos')
    c.execute('create table photos (id bigserial primary key, user_id bigint not null, created_at timestamptz not null, '
              'url text not null)')
    c.execute("insert into photos (user_id, created_at, url) select (random()*200000)::bigint, "
              "now() - random()*interval '365 days', 'https://cdn.example/p/' || g from generate_series(1, 2000000) g")
    c.execute('analyze photos')
    q = 'explain (analyze, buffers off) select id, url from photos where user_id = 4242 order by created_at desc limit 20'

    def plan():
        rows = [r[0] for r in c.execute(q).fetchall()]
        return [r for r in rows if any(w in r for w in ('Scan', 'Execution Time', 'Sort', 'Limit'))]
    print('-- without index'); print('\n'.join(plan()))
    t = time.time(); c.execute('create index photos_user_created on photos (user_id, created_at desc)')
    print(f'-- create index: {time.time() - t:.1f} s')
    print('-- with index'); print('\n'.join(plan()))
    size = c.execute("select pg_size_pretty(pg_relation_size('photos')), pg_size_pretty(pg_relation_size('photos_user_created'))").fetchone()
    print(f'-- table {size[0]}, index {size[1]}')


def two():
    a = psycopg.connect(DSN); b = psycopg.connect(DSN)
    return a, b


def anomalies():
    s = psycopg.connect(DSN, autocommit=True)
    s.execute('drop table if exists posts; create table posts (id int primary key, likes int)')
    s.execute('drop table if exists oncall; create table oncall (doctor text primary key, on_duty bool)')

    def reset():
        s.execute('truncate posts; insert into posts values (1, 10)')
        s.execute("truncate oncall; insert into oncall values ('alice', true), ('bob', true)")

    # 1. lost update with read-modify-write in application code
    for level in ('read committed', 'repeatable read'):
        reset(); a, b = two()
        a.execute(f'set transaction isolation level {level}'); b.execute(f'set transaction isolation level {level}')
        va = a.execute('select likes from posts where id=1').fetchone()[0]
        vb = b.execute('select likes from posts where id=1').fetchone()[0]
        a.execute('update posts set likes=%s where id=1', (va + 1,)); a.commit()
        try:
            b.execute('update posts set likes=%s where id=1', (vb + 1,)); b.commit(); err = 'none'
        except psycopg.Error as e:
            err = str(e).splitlines()[0]; b.rollback()
        final = s.execute('select likes from posts where id=1').fetchone()[0]
        print(f'lost update, {level}: both read {va}/{vb}, both wrote +1 -> final {final}; error for B: {err}')
    reset(); a, b = two()
    a.execute('update posts set likes = likes + 1 where id=1'); b_t = time.time()
    import threading
    th = threading.Thread(target=lambda: (b.execute('update posts set likes = likes + 1 where id=1'), b.commit()))
    th.start(); time.sleep(0.2); a.commit(); th.join()
    print(f'atomic update (likes = likes + 1), read committed: final {s.execute("select likes from posts").fetchone()[0]} '
          f'(B waited for A\'s row lock)')

    # 2. write skew: each doctor goes off duty if at least two are on duty
    for level in ('repeatable read', 'serializable'):
        reset(); a, b = two()
        a.execute(f'set transaction isolation level {level}'); b.execute(f'set transaction isolation level {level}')
        na = a.execute('select count(*) from oncall where on_duty').fetchone()[0]
        nb = b.execute('select count(*) from oncall where on_duty').fetchone()[0]
        a.execute("update oncall set on_duty=false where doctor='alice'")
        b.execute("update oncall set on_duty=false where doctor='bob'")
        a.commit()
        try:
            b.commit(); err = 'none'
        except psycopg.Error as e:
            err = str(e).splitlines()[0]; b.rollback()
        left = s.execute('select count(*) from oncall where on_duty').fetchone()[0]
        print(f'write skew, {level}: both saw {na}/{nb} on duty; on duty after both commits: {left}; error for B: {err}')


def lsm():
    from rocksdict import Rdict, Options
    N = 1_000_000; rnd = random.Random(5)
    keys = [rnd.getrandbits(64).to_bytes(8, 'big') * 2 for _ in range(N)]
    vals = [rnd.randbytes(100) for _ in range(N)]   # distinct, incompressible values
    d = tempfile.mkdtemp(dir='/tmp')
    # SQLite: B-tree, WAL, batches of 10k per transaction
    db = sqlite3.connect(os.path.join(d, 'b.sqlite')); db.execute('pragma journal_mode=wal')
    db.execute('create table kv (k blob primary key, v blob) without rowid')
    t = time.time()
    for i in range(0, N, 10_000):
        db.executemany('insert into kv values (?, ?)', zip(keys[i:i + 10_000], vals[i:i + 10_000])); db.commit()
    tb = time.time() - t
    db.execute('pragma wal_checkpoint(truncate)'); db.close()
    sb = os.path.getsize(os.path.join(d, 'b.sqlite'))
    # RocksDB: LSM
    o = Options(); r = Rdict(os.path.join(d, 'r'), o)
    t = time.time()
    for k, v in zip(keys, vals):
        r[k] = v
    r.flush(); tr = time.time() - t
    r.compact_range(None, None)
    stats = r.property_value('rocksdb.stats') or ''
    r.close()
    sr = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(os.path.join(d, 'r')) for f in fs if f.endswith('.sst'))
    print(f'1M random inserts (16 B key, 100 B value): SQLite B-tree {tb:.1f} s, file {sb/1e6:.0f} MB; '
          f'RocksDB LSM {tr:.1f} s, SST {sr/1e6:.0f} MB')
    for line in stats.splitlines():
        if line.strip().startswith(('Sum', 'Cumulative writes', 'Cumulative compaction', 'Flush(GB)')):
            print('  rocksdb:', line.strip()[:150])
    shutil.rmtree(d)


if __name__ == '__main__':
    for name in sys.argv[1:] or ['index', 'anomalies', 'lsm']:
        print(f'== {name}'); globals()[name]()
