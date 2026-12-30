"""Les images, le site et la fenêtre s'ouvrent, et le site montre les bons chiffres."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest
from streamlit.testing.v1 import AppTest

from lpwan import figures

ROOT = Path(__file__).resolve().parents[1]


def test_twenty_five_graphs():
    assert sum(len(panels()) for _, panels in figures.PARTS.values()) == 25
    assert {f.stem for f in (ROOT / "graphs").glob("*.png")} == set(figures.PARTS)


@pytest.mark.parametrize("name", figures.PARTS)
def test_every_figure_is_drawn(name):
    figure = figures.build(name)
    figure.canvas.draw()
    assert all(ax.has_data() or ax.images for ax in figure.axes)
    plt.close(figure)


def metrics(app):
    return {metric.label: metric.value for metric in app.metric}


def test_the_site_opens_at_once_and_reacts():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
    assert not app.exception and len(app.tabs) == 5
    before = metrics(app)
    app.sidebar.slider[1].set_value(1440)
    app.sidebar.select_slider[0].set_value(12).run()
    after = metrics(app)
    assert not app.exception and app.warning
    percent = lambda text: int(text.split()[0])
    assert percent(after["Messages reçus"]) < percent(before["Messages reçus"])
    assert percent(after["Appareils entendus"]) > percent(before["Appareils entendus"])


def test_few_messages_arrive_unless_out_of_range():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
    app.sidebar.slider[1].set_value(10)
    app.sidebar.select_slider[0].set_value(7)
    app.sidebar.selectbox[0].set_value(5).run()
    assert int(metrics(app)["Messages reçus"].split()[0]) >= 97


def test_the_desktop_window_opens_and_reacts():
    import desktop
    figure, controls = desktop.build()
    controls["sf"].set_active(5)
    controls["channels"].set_val(8)
    assert "8 canaux" in figure.axes[1].get_title()
    plt.close(figure)
