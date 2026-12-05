"""AI API security: vulnerabilities in AI APIs, SDKs, model servers and agent tools, and how to prevent them.

No AI and no new collection: the CVEs already collected (NVD, CISA KEV, GitHub advisories) are tagged with
the AI components they affect and their attack type, and each attack type links to the OWASP prevention
guidance it comes from (catalog.py). Classification is deterministic and records why it matched.
"""

from app.ai_security.classify import apply, classify, classify_pending

__all__ = ["apply", "classify", "classify_pending"]
