import re
def test_extract_claims_basic():
    text = "The first claim is long enough to be extracted. Another statement is also long enough to be extracted."
    parts = re.split(r"(?<=[.!?])\\s+|\\n+", text)
    claims = [x.strip() for x in parts if len(x.strip()) > 25]
    assert len(claims) == 2
