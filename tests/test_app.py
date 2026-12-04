import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "streamlit_app.py")


def test_property_page_demo():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    assert any("course's property CSV" in i.value for i in at.info) or at.warning  # no local data
    at.sidebar.radio(key="data_src").set_value("Synthetic demo data").run()
    assert not at.exception
    assert any("SYNTHETIC" in w.value for w in at.warning)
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
