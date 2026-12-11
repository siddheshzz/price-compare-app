"""Back-compat shim. Pure calculation: app.domain.consensus.
DB submissions: app.application.community_service."""
from .application.community_service import (CommunityService, active_submissions,
                                            consensus_for, expire_old, submit)
from .domain.consensus import EXPIRY, compute_consensus

__all__ = ["compute_consensus", "EXPIRY", "CommunityService", "submit",
           "consensus_for", "expire_old", "active_submissions"]
