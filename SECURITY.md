# Security & Privacy Policy

Because **Know What You Buy** processes sensitive consumer health preferences (allergies, chronic conditions, pregnancy), we treat security and privacy as foundational requirements.

## Security Controls
- Health profile data is minimized, pseudonymized, and encrypted (AES-256-GCM at rest, TLS 1.3 in transit).
- Users can enable on-device-only mode or invoke `DELETE /api/v1/privacy/erase/{user_id}` at any time (GDPR Art. 17 & India DPDP Act 2023 Sec. 12).
- Never commit API keys, database credentials, or real user PII to the repository.

## Reporting a Vulnerability
Please open a private security advisory on GitHub (`adithyaNeuralLab/Know_What_You_Buy`) or contact the maintainers directly rather than filing a public issue for exploitable vulnerabilities.
