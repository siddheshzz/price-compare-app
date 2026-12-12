from app.validation import Extraction, parse_title, validate

S25_256 = dict(
    variant_brand="Samsung", variant_model="Galaxy S25", variant_storage_gb=256, variant_ram_gb=12
)
# Numbers below are test inputs only, never presented as live prices.
GOOD = (
    "Samsung Galaxy S25 5G Smartphone with Galaxy AI "
    "(Mint, 12GB RAM, 256GB Storage), Snapdragon 8 Elite"
)


def ex(title=GOOD, **kw):
    base = dict(price=70000, mrp=90000, in_stock=True, seller="Retailer X")
    base.update(kw)
    return Extraction(title=title, **base)


def test_parse_real_amazon_title_shape():
    p = parse_title(GOOD)
    assert (p.brand, p.model, p.storage_gb, p.ram_gb, p.colour) == (
        "Samsung",
        "Galaxy S25",
        256,
        12,
        "Mint",
    )


def test_parse_flipkart_title_shape():
    p = parse_title("Samsung Galaxy S25 5G Snapdragon (Navy, 256 GB) 12 GB RAM | 256 GB ROM")
    assert (p.model, p.storage_gb, p.ram_gb, p.colour) == ("Galaxy S25", 256, 12, "Navy")


def test_parse_ram_storage_shorthand():
    # Indian-retail shorthand "(12/256)" = RAM/storage (Girias titles).
    p = parse_title("GALAXY S25 (12/256) (S931BC) - MOBILE PHONE - SAMSUNG")
    assert (p.model, p.ram_gb, p.storage_gb) == ("Galaxy S25", 12, 256)


def test_parse_storage_before_colour_word():
    # Apple buy-page style: "iPhone 18 Pro 256GB Silver" (no parentheses).
    p = parse_title("iPhone 18 Pro 256GB Silver")
    assert (p.model, p.storage_gb) == ("iPhone 18 Pro", 256)
    p = parse_title("iPhone 18 Pro Max 1TB Burgundy")
    assert (p.model, p.storage_gb) == ("iPhone 18 Pro Max", 1024)


def test_parse_colour_from_storage_first_parenthetical():
    # Vijay-style titles: "(256GB Storage, Burgundy)" — colour is 2nd segment.
    p = parse_title("Apple iPhone 18 Pro (256GB Storage, Burgundy)")
    assert p.colour == "Burgundy" and p.storage_gb == 256


def test_correct_product_accepted():
    assert validate(ex(), **S25_256).status == "accepted"


def test_lookalike_ultra_rejected_for_base_variant():
    t = "Samsung Galaxy S25 Ultra 5G (Titanium Black, 12GB RAM, 256GB Storage)"
    r = validate(ex(title=t), **S25_256)
    assert r.status == "rejected" and "look-alike" in r.reasons[0]


def test_lookalike_fe_rejected():
    t = "Samsung Galaxy S25 FE 5G (JetBlack, 8GB RAM, 256GB Storage)"
    assert validate(ex(title=t), **S25_256).status == "rejected"


def test_pro_max_not_matched_as_pro():
    kw = dict(variant_brand="Apple", variant_model="iPhone 18 Pro", variant_storage_gb=256)
    t = "Apple iPhone 18 Pro Max (256 GB)"
    assert validate(ex(title=t), **kw).status == "rejected"


def test_storage_mismatch_rejected():
    t = "Samsung Galaxy S25 5G (Mint, 12GB RAM, 128GB Storage)"
    assert validate(ex(title=t), **S25_256).status == "rejected"


def test_ram_mismatch_rejected():
    kw = dict(S25_256, variant_ram_gb=12)
    t = "Samsung Galaxy S25 5G (Mint, 8GB RAM, 256GB Storage)"
    assert validate(ex(title=t), **kw).status == "rejected"


def test_colour_mismatch_rejected_when_variant_colour_known():
    kw = dict(S25_256, variant_colour="Navy")
    assert validate(ex(), **kw).status == "rejected"  # GOOD title is Mint


def test_refurbished_rejected():
    assert validate(ex(title=GOOD + " Renewed"), **S25_256).status == "rejected"
    assert validate(ex(condition="refurbished"), **S25_256).status == "rejected"


def test_suspicious_price_flagged_not_accepted():
    kw = dict(S25_256, reference_price=90000)
    assert validate(ex(price=40000), **kw).status == "flagged"  # >40% below
    assert validate(ex(price=100000), **kw).status == "flagged"  # >10% above


def test_price_jump_flagged():
    assert validate(ex(price=90000), previous_price=70000, **S25_256).status == "flagged"


def test_out_of_stock_handling():
    r = validate(ex(price=None, in_stock=False), **S25_256)
    assert r.status == "out_of_stock"


def test_no_price_is_unavailable():
    assert validate(ex(price=None, in_stock=None), **S25_256).status == "unavailable"


def test_accessory_title_rejected_even_with_matching_variant_words():
    t = "Samsung Galaxy S25 Case (Mint, 12GB RAM, 256GB Storage)"  # accessory keyword wins
    assert validate(ex(title=t), **S25_256).status == "rejected"
    t2 = "Store Display Unit - Samsung Galaxy S25 Anti-reflecting Film"
    assert validate(ex(title=t2), **S25_256).status == "rejected"


def test_unknown_model_rejected():
    assert validate(ex(title="OnePlus Nord 6 8GB+256GB"), **S25_256).status == "rejected"
