# Contributing to Know What You Buy

Thank you for helping improve consumer product transparency!

## Scientific & Editorial Standards
1. **No Uncited Claims:** Every new ingredient monograph or regulatory update in `backend/app/data/knowledge_base.py` MUST include at least one authoritative citation (FDA, EFSA, WHO/JECFA, EU CosIng, Codex Alimentarius, FSSAI, PubChem, or peer-reviewed literature).
2. **Non-Alarmist Framing:** Always distinguish intrinsic **hazard** from **risk at typical exposure** and include dose/route-of-exposure context.
3. **Zero Commercial Bias:** Do not add promotional product copy or brand-biased scoring rules.

## Development Workflow
1. Branch from `develop` using `feature/<topic>` or `fix/<topic>`.
2. Run the test suite before opening a PR:
   ```bash
   python3 -m unittest discover -s tests -v
   ```
3. Ensure frontend JavaScript and JSON manifests validate cleanly.
