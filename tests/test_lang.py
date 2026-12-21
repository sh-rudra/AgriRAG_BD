from src.lang import bangla_ratio, detect_language, infer_crop, is_agricultural_query, looks_garbled_bangla


def test_language_detection():
    assert detect_language("ধানের ব্লাস্ট রোগ কী?") == "bn"
    assert detect_language("How do I store potatoes?") == "en"
    assert bangla_ratio("ধান rice") > 0


def test_crop_inference():
    assert infer_crop("আলুর রোগ কী?") == "potato"
    assert infer_crop("rice blast") == "rice"
    assert infer_crop("What is the weather?") is None


def test_agricultural_scope_gate():
    assert is_agricultural_query("আলুর নাবি ধসা রোগের অনুকূল আবহাওয়া কী?")
    assert is_agricultural_query("What weather favours late blight?")
    assert not is_agricultural_query("Who won the football World Cup?")
    assert not is_agricultural_query("Write a JavaScript sorting function.")


def test_garbled_bangla_detection():
    assert looks_garbled_bangla("à¦§à¦¾à¦¨ à§‹ �")
    assert not looks_garbled_bangla("ধানের ব্লাস্ট রোগ")

