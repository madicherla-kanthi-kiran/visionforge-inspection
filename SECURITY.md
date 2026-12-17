# Security Policy — VisionForge Inspection Platform

- **Upload Hardening**: Enforces 5 MB maximum payload size and validates every uploaded buffer with `PIL.Image.verify()` before pixel decoding, capping resized longest side at `640 px` to prevent decompression/RAM bombs.
- **CSV Formula Injection Neutralization**: `sanitize_csv_cell()` prefixes leading `=`, `+`, `-`, `@`, `\t`, and `\r` tokens before CSV serialization.
- **Abuse Controls & CSP**: Sliding-window HTTP `429` rate limiter, explicit CORS origins, strict security response headers, and sanitized HTTP 500 JSON responses.
