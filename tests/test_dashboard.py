from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


def render():
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=20).run()
    assert not app.error and not app.exception
    return app


@pytest.mark.parametrize("view", ["Shortlist", "Compare profiles", "Rank sensitivity", "Method"])
def test_views(view):
    app = render()
    app.segmented_control[0].set_value(view).run()
    assert not app.error and not app.exception
    if view == "Compare profiles":
        assert app.selectbox[-1].value != app.selectbox[-2].value
    if view == "Rank sensitivity":
        assert app.dataframe[0].value.shape == (10, 4)


def test_switch_role_and_filter():
    app = render()
    app.selectbox[0].select("Data engineer").run()
    assert app.selectbox[3].value == "P-006"
    app.selectbox[1].select(100).run()
    assert len(app.selectbox[3].options) == 1
    app.slider[0].set_value(0).run()
    assert not app.error and not app.exception
