
"""Structured policy classification for synthetic claims."""

# Synthetic procedure mappings.
# These are not official medical billing codes.

PROCEDURE_CATEGORIES = {
    "Synthetic therapy session": "THERAPY",
    "Synthetic MRI scan": "IMAGING",
    "Synthetic imaging procedure": "IMAGING",
    "Synthetic ACL reconstruction": "SURGERY",
    "Synthetic outpatient surgery": "SURGERY",
}

# Policy mappings for Example Silver and Example Gold.

POLICY_CATEGORIES = {
    # Example Silver — PLN-001
    "POL001": "SURGERY",
    "POL002": "SURGERY",
    "POL003": "AUTHORISATION",
    "POL004": "IMAGING",
    "POL005": "NETWORK",
    "POL006": "COST_SHARING",
    "POL007": "APPEALS",
    "POL008": "THERAPY",

    # Example Gold — PLN-002
    "POL009": "THERAPY",
    "POL010": "NETWORK",
    "POL011": "IMAGING",
    "POL012": "SURGERY",
    "POL013": "AUTHORISATION",
}


def classify_policy(procedure, document_id):
    """
    Classify a synthetic policy's relevance to a procedure.

    Returns:
        DIRECT
        SUPPORTING
        UNRELATED
        UNKNOWN
    """

    procedure_category = PROCEDURE_CATEGORIES.get(
        (procedure or "").strip()
    )

    policy_category = POLICY_CATEGORIES.get(
        (document_id or "").strip().upper()
    )

    if procedure_category is None or policy_category is None:
        return "UNKNOWN"

    if procedure_category == policy_category:
        return "DIRECT"

    if policy_category in {
        "NETWORK",
        "AUTHORISATION",
        "COST_SHARING",
    }:
        return "SUPPORTING"

    return "UNRELATED"
