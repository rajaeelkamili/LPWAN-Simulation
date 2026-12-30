"""La fenêtre de bureau : python desktop.py"""
import matplotlib.pyplot as plt
from matplotlib.widgets import RadioButtons, Slider

from lpwan import panels, radio


def build():
    figure = plt.figure("Simulation LoRaWAN, groupe G9", figsize=(13, 8))
    axes = figure.subplots(2, 2, gridspec_kw={"left": .25, "right": .97, "top": .93, "bottom": .08, "hspace": .5, "wspace": .25})
    place = lambda y, height=.03: figure.add_axes([.09, y, .1, height])
    controls = {
        "nodes": Slider(place(.86), "Appareils ", 10, 1000, valinit=200, valstep=10),
        "per_day": Slider(place(.80), "Messages/jour ", 1, 1440, valinit=144, valstep=1),
        "channels": Slider(place(.74), "Canaux ", 1, 8, valinit=3, valstep=1),
        "sf": RadioButtons(place(.45, .22), [f"SF{sf}" for sf in radio.SPREADING_FACTORS], active=2),
        "env": RadioButtons(place(.25, .14), ["suburban", "rural", "urban"]),
    }

    def redraw(_=None):
        sf, env, per_day = int(controls["sf"].value_selected[2:]), controls["env"].value_selected, controls["per_day"].val
        channels, shown = int(controls["channels"].val), tuple(sorted({7, sf, 12}))
        for ax in axes.flat:
            ax.clear()
        panels.distance(axes[0, 0], shown, env)
        panels.density(axes[0, 1], per_day / 24, shown, channels, 1000, controls["nodes"].val)
        panels.battery(axes[1, 0], per_day)
        panels.adr_delivery(axes[1, 1], env, 0.0, sf)
        figure.canvas.draw_idle()

    for control in controls.values():
        (control.on_changed if isinstance(control, Slider) else control.on_clicked)(redraw)
    redraw()
    return figure, controls


if __name__ == "__main__":
    kept = build()      # garder les boutons en mémoire, sinon ils cessent de répondre
    plt.show()
