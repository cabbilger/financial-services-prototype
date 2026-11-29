-- Page-count tables (ADR-0010). Columns are fixed by tests/test_config.py.
CREATE TABLE tagged (hour INTEGER NOT NULL, page TEXT NOT NULL, tag TEXT NOT NULL);
CREATE TABLE untagged (hour INTEGER NOT NULL, site TEXT NOT NULL, page TEXT NOT NULL, referrer TEXT NOT NULL, country TEXT, organization TEXT, device TEXT NOT NULL);
CREATE INDEX tagged_expiry ON tagged(hour);
CREATE INDEX untagged_expiry ON untagged(hour);
