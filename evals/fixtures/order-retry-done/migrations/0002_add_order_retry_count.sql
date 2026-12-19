-- ADR-ORDER-RETRY-02: thêm retry_count theo expand & contract, không backfill bằng UPDATE.
ALTER TABLE orders ADD COLUMN retry_count INT NOT NULL DEFAULT 0;
