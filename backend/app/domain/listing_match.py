"""Is a store listing really the catalogue product? Pure scoring, no I/O.

Discovery finds candidate pages by search, and searches return look-alikes,
bundles, refurbished units and mis-priced marketplace offers. Title parsing
and validation already reject the obvious ones; this score decides the rest:

- score >= AUTO_APPROVE_SCORE  -> AUTO_APPROVED (shown and refreshed at once)
- otherwise                    -> PENDING_REVIEW (hidden until an admin decides)
- validation REJECTED          -> REJECTED (never shown, never re-added)

Signals, each with a human-readable reason so a reviewer sees *why*:
  * exact model + storage match (required to get here at all)
  * brand named in the title
  * RAM agrees (or the catalogue does not pin RAM)
  * the product page itself was fetched and shows the same variant
  * the price agrees with what other stores charge for the same variant
    (median of their accepted prices) or with the reference price
  * validation did not flag the reading
"""

from dataclasses import dataclass, field
from statistics import median

from .constants import ListingMatch, ReadingStatus

AUTO_APPROVE_SCORE = 75
BASE_SCORE = 40  # model + storage already matched exactly
PEER_CLOSE = 0.20  # within 20% of other stores' median -> agrees
PEER_FAR = 0.35  # more than 35% away -> suspicious


@dataclass
class MatchAssessment:
    status: str
    score: int
    reasons: list[str] = field(default_factory=list)

    @property
    def reason_text(self) -> str:
        return "; ".join(self.reasons)


def assess_listing(
    *,
    reading_status: str,
    validation_reasons: list[str] | None = None,
    brand_in_title: bool,
    variant_ram_gb: int | None,
    title_ram_gb: int | None,
    page_confirmed: bool,
    price: int | None,
    peer_prices: list[int] | None = None,
    reference_price: int | None = None,
) -> MatchAssessment:
    if reading_status == ReadingStatus.REJECTED:
        reasons = ["rejected by validation"] + list(validation_reasons or [])
        return MatchAssessment(ListingMatch.REJECTED, 0, reasons)

    score, reasons = BASE_SCORE, ["model and storage match exactly"]

    if brand_in_title:
        score += 10
        reasons.append("brand named in title")
    else:
        reasons.append("brand not named in title")

    if variant_ram_gb is not None and title_ram_gb is not None:
        if title_ram_gb == variant_ram_gb:
            score += 15
            reasons.append("RAM matches")
    else:
        score += 10
        reasons.append("RAM not pinned by catalogue or title")

    if page_confirmed:
        score += 15
        reasons.append("product page confirms the same variant")
    else:
        reasons.append("only seen in search results")

    peers = [p for p in (peer_prices or []) if p and p > 0]
    anchor = median(peers) if peers else reference_price
    if price is None:
        reasons.append("no price yet")
    elif anchor:
        gap = abs(price - anchor) / anchor
        source = f"{len(peers)} other store(s)" if peers else "reference price"
        if gap <= PEER_CLOSE:
            score += 20
            reasons.append(f"price agrees with {source}")
        elif gap > PEER_FAR:
            score -= 30
            reasons.append(f"price {round(gap * 100)}% away from {source}")
        else:
            score += 5
            reasons.append(f"price {round(gap * 100)}% away from {source}")
    else:
        score += 10
        reasons.append("first price seen for this variant")

    if reading_status == ReadingStatus.FLAGGED:
        score -= 10
        reasons.append("validation flagged: " + "; ".join(validation_reasons or []))

    status = (
        ListingMatch.AUTO_APPROVED if score >= AUTO_APPROVE_SCORE else ListingMatch.PENDING_REVIEW
    )
    return MatchAssessment(status, max(0, min(100, score)), reasons)
