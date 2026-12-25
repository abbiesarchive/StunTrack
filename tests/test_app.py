"""Opens the pages without a browser and checks the main user flow."""

from datetime import date, timedelta
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def open_page(name: str) -> AppTest:
    """Start at the home page and go to `name`, like a real visitor."""
    page = AppTest.from_file(str(ROOT / "app.py"), default_timeout=60).run()
    return page if name == "app.py" else page.switch_page(name)


def fill_and_submit(page: AppTest, height: float, weight: float) -> AppTest:
    page.run()
    page.date_input[0].set_value(date.today() - timedelta(days=550))
    page.number_input[0].set_value(height)
    page.number_input[1].set_value(weight)
    page.radio(key="LowBirthWeight").set_value("Ya")
    return page.button[0].click().run()


def test_home_and_empty_list_open():
    assert not open_page("app.py").run().exception
    assert not open_page("pages/3_Prioritas_Kader.py").run().exception


def test_severely_stunted_child_is_referred_and_saved():
    page = fill_and_submit(open_page("pages/1_Skrining_Anak.py"), 70.0, 7.0)
    assert not page.exception
    assert "Sangat pendek" in page.error[0].value
    assert page.metric[1].value == "Mendesak"
    assert any("Segera bawa anak ke puskesmas" in m.value for m in page.markdown)
    page.button[1].click().run()
    assert len(page.session_state["children"]) == 1

    todo = open_page("pages/3_Prioritas_Kader.py")
    todo.session_state["children"] = page.session_state["children"]
    todo.run()
    assert not todo.exception and len(todo.dataframe[0].value) == 1


def test_missing_or_impossible_input_gives_a_message():
    page = open_page("pages/1_Skrining_Anak.py").run()
    page.button[0].click().run()
    assert "Isi tanggal lahir" in page.error[0].value
    page = fill_and_submit(open_page("pages/1_Skrining_Anak.py"), 125.0, 10.0)
    assert "tidak wajar" in page.error[0].value


def test_route_is_shown_for_a_home_and_a_far_point():
    page = open_page("pages/2_Cari_Posyandu.py")
    page.session_state["home"] = (-5.60, 119.75)
    page.run()
    assert not page.exception and "km lewat jalan" in page.success[0].value
    page.session_state["home"] = (-7.0, 112.0)
    assert "terlalu jauh" in page.run().error[0].value
