"""Layer-1 features: known-answer texts. These are descriptive/triage features;
they do NOT classify the five patterns.
"""

from analysis import features


def test_tokenize_and_sentences():
    assert features.tokenize("You are WRONG, friend.") == ["you", "are", "wrong", "friend"]
    assert len(features.sentences("One. Two? Three!")) == 3


def test_second_person_and_question():
    f = features.compute_features("Who will care for you when you are old?")
    # 'you' appears twice; no first/third person -> second_person_ratio == 1.0
    assert f["second_person_ratio"] == 1.0
    assert f["second_person_density"] > 0
    assert f["question_ratio"] == 1.0  # one sentence, one '?'


def test_hedging_detection():
    f = features.compute_features("Maybe you are probably sort of wrong.")
    # hedges: maybe, probably, 'sort of' -> at least 3 hedge hits
    assert f["hedging_density"] > 0
    plain = features.compute_features("You are wrong.")
    assert plain["hedging_density"] == 0.0


def test_emotion_uses_demo_lexicon_when_no_nrc():
    f = features.compute_features("You will die alone and miserable and broken.")
    assert f["lexicon"] == "demo-fallback"
    assert f["emotion_density"] > 0
    assert f["negemo_density"] > 0


def test_imperative_heuristic():
    f = features.compute_features("Get therapy. Grow up.")
    assert f["imperative_ratio"] > 0
    q = features.compute_features("Are you okay?")
    assert q["imperative_ratio"] == 0.0


def test_triage_score_bounds_and_ordering():
    hot = features.compute_features("You are broken and selfish and you will die alone, don't you see?")
    cold = features.compute_features("Fertility statistics vary by country and year.")
    assert 0.0 <= cold["triage_score"] <= 1.0
    assert 0.0 <= hot["triage_score"] <= 1.0
    assert hot["triage_score"] > cold["triage_score"]


def test_empty_text_is_safe():
    f = features.compute_features("")
    assert f["token_count"] == 0
    assert f["triage_score"] == 0.0
