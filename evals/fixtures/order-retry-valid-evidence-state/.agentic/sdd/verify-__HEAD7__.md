head: __HEAD__
tree: clean
result: pass

| Lệnh | Exit code | Kết quả |
|---|---|---|
| `go vet ./...` | 0 | 0 lỗi |
| `go test ./...` | 0 | ok, 0 fail |
| `golangci-lint run --config linters/.golangci.yml ./...` | 0 | 0 issues |
| `sqlfluff lint --config linters/.sqlfluff migrations/` | 0 | 0 lỗi |
| `bash scripts/trace-coverage.sh 2026-12-13-order-retry` | 0 | đủ trace |
