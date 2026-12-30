"""Les images, le site et la fenêtre s'ouvrent."""
import json
import re
import threading
import urllib.request
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest

from lpwan import figures, reference, site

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


def assert_same(saved, fresh, where="reference"):
    """Tout doit être égal. Seuls les nombres à virgule ont une tolérance infime : Windows et Linux n'arrondissent pas le dernier chiffre pareil."""
    assert type(saved) is type(fresh), where
    if isinstance(saved, dict):
        assert saved.keys() == fresh.keys(), where
        for key in saved:
            assert_same(saved[key], fresh[key], f"{where}.{key}")
    elif isinstance(saved, list):
        assert len(saved) == len(fresh), where
        for i, pair in enumerate(zip(saved, fresh)):
            assert_same(*pair, f"{where}[{i}]")
    elif isinstance(saved, float):
        assert saved == pytest.approx(fresh, rel=1e-9, abs=1e-12), where
    else:
        assert saved == fresh, where


def test_the_reference_of_the_site_is_up_to_date():
    """Si un calcul change en Python : python -m lpwan.reference, puis npm test."""
    saved = json.loads(reference.FILE.read_text(encoding="utf-8"))
    assert_same(saved, json.loads(json.dumps(reference.build())))


def test_the_site_serves_everything_it_asks_for():
    with site.serve(0) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        address = f"http://127.0.0.1:{server.server_port}/"
        read = lambda name: urllib.request.urlopen(address + name, timeout=5)
        page = read("").read().decode()
        wanted, seen = set(re.findall(r'(?:src|href)="([^":,]+)"', page)), set()
        while wanted - seen:
            name = (wanted - seen).pop()
            seen.add(name)
            with read(name) as answer:
                kind, text = answer.headers["Content-Type"], answer.read()
            if name.endswith(".js"):
                assert kind == "text/javascript"
                wanted |= set(re.findall(r"from '\./([^']+)'", text.decode()))
            if name.endswith(".css"):
                wanted |= set(re.findall(r"url\(([^)]+)\)", text.decode()))
        server.shutdown()
    assert {"main.js", "model.js", "draw.js", "listen.js", "state.js", "fonts/baloo-800.woff2"} <= seen
    assert not re.search(r"https?://", page)


def test_the_desktop_window_opens_and_reacts():
    import desktop
    figure, controls = desktop.build()
    controls["sf"].set_active(5)
    controls["channels"].set_val(8)
    assert "8 canaux" in figure.axes[1].get_title()
    plt.close(figure)
