"""Title matching against the *live* catalogue (seeded + admin-added).

Built once per service instance (one request / one worker run), so products
added at runtime are matched by the next discovery or refresh without a
restart or code change.
"""

import re

from ..domain.matching import ParsedTitle, build_patterns, model_regex, parse_title
from ..infrastructure.repositories import ProductRepository


class CatalogueMatcher:
    def __init__(self, db):
        self.patterns = build_patterns(ProductRepository(db).brand_model_pairs())

    def parse(self, title: str) -> ParsedTitle:
        return parse_title(title, self.patterns)

    @staticmethod
    def brand_in_title(title: str, brand: str) -> bool:
        return bool(brand and re.search(model_regex(brand), title or "", re.I))
