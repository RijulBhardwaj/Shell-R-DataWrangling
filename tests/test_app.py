from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def test_property_page_real_data_from_cache():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert any("real Melbourne sales" in x.value for x in at.caption)
    assert any(m.label == "MAE: suburb+type median" for m in at.metric)
    at.button[0].click().run()
    assert not at.exception and any(s.value == "Comparable past sales" for s in at.subheader)


def test_property_page_demo():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    at.sidebar.radio(key="data_src").set_value("Synthetic demo data").run()
    at.sidebar.radio(key="data_src").set_value("Synthetic demo data").run()
    assert not at.exception
    assert any("Synthetic demo data" in w.value for w in at.warning)
    assert any(m.label == "Held-out MAE" for m in at.metric)
    at.sidebar.multiselect[0].set_value(["Toorak"]).run()
    assert not at.exception


def test_estimator_form():
    at = AppTest.from_file(APP, default_timeout=120).run()
    at.sidebar.radio(key="data_src").set_value("Synthetic demo data").run()
    asking = [n for n in at.number_input if n.label.startswith("Asking")][0]
    asking.set_value(9_000_000)
    at.button[0].click().run()
    assert not at.exception
    assert any("Verdict" in e.value for e in list(at.error) + list(at.info) + list(at.success))


def test_dialogue_page():
    at = AppTest.from_file(APP, default_timeout=180).run()
    at.sidebar.radio(key="page").set_value("Chatbot usefulness").run()
    assert not at.exception
    assert any(m.label == "Training dialogues" and m.value == "303" for m in at.metric)
    at.toggle[0].set_value(True).run()
    assert not at.exception and any("nearly noise" in w.value for w in at.warning)
