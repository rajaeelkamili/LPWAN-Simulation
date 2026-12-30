"""Chaque valeur est comparée à une source ou à un calcul fait autrement."""
import math

import numpy as np
import pytest

from lpwan import adr, energy, radio, technologies


# Calculées à la main avec la formule de la fiche SX1276, pour 20 octets.
@pytest.mark.parametrize("sf, milliseconds", [(7, 56.6), (8, 102.9), (9, 185.3), (10, 370.7), (11, 741.4), (12, 1318.9)])
def test_airtime(sf, milliseconds):
    assert radio.airtime_ms(sf) == pytest.approx(milliseconds, abs=.06)


def test_airtime_grows_with_the_message():
    assert radio.airtime_ms(7, 51) > radio.airtime_ms(7, 20) > radio.airtime_ms(7, 0)


def test_sensitivities_are_those_of_the_datasheet():
    assert [radio.MODES[sf].sensitivity for sf in radio.SPREADING_FACTORS] == [-123, -126, -129, -132, -133, -136]


def test_bit_rates():
    assert [round(radio.bit_rate_kbps(sf), 2) for sf in radio.SPREADING_FACTORS] == [5.47, 3.12, 1.76, .98, .54, .29]


def test_okumura_hata():
    # Ville, 868 MHz, 30 m et 1,5 m : 126,0 dB à 1 km, puis 35,2 dB par décade.
    assert float(radio.path_loss_db(1000, "urban")) == pytest.approx(126.0, abs=.1)
    assert float(radio.path_loss_db(10_000, "urban") - radio.path_loss_db(1000, "urban")) == pytest.approx(35.22, abs=.01)
    town, suburb, country = (float(radio.path_loss_db(5000, env)) for env in ("urban", "suburban", "rural"))
    assert town > suburb > country
    with pytest.raises(ValueError):
        radio.path_loss_db(1000, "lune")


def test_the_normal_law_matches_the_exact_one():
    for z in np.linspace(-6, 6, 97):
        assert float(radio._normal_tail(z)) == pytest.approx(math.erfc(z / math.sqrt(2)) / 2, abs=2e-7)


def test_being_heard_matches_random_draws():
    away, sensitivity = 4000, radio.MODES[9].sensitivity
    draws = radio.received_dbm(away) + np.random.default_rng(0).normal(0, radio.SHADOWING_DB, 200_000) >= sensitivity
    assert float(radio.heard_probability(away, sensitivity)) == pytest.approx(draws.mean(), abs=.004)


def test_range_is_where_nine_messages_out_of_ten_pass():
    reach = [radio.range_m(radio.MODES[sf].sensitivity) for sf in radio.SPREADING_FACTORS]
    assert reach == sorted(reach)
    assert float(radio.heard_probability(reach[0], -123)) == pytest.approx(.9, abs=1e-6)


def test_rain_hardly_matters():
    # UIT-R P.838-3 à 1 GHz : k = 0,0000259 et alpha = 0,9691.
    assert radio.rain_db_per_km(20) == pytest.approx(.000472, abs=1e-6)
    assert radio.rain_db_per_km(50) * 20 < .05


# ---- Réglage adapté ----
def test_a_larger_margin_is_more_careful():
    for away in np.linspace(200, 6000, 40):
        assert adr.best_sf(away, margin_db=5) >= adr.best_sf(away, margin_db=0)
    assert any(adr.best_sf(away, margin_db=5) > adr.best_sf(away) for away in np.linspace(200, 6000, 40))


def test_the_fastest_setting_that_works_is_chosen():
    for away in (500, 2000, 3000, 4000, 5000):
        chosen = adr.best_sf(away)
        assert float(radio.heard_probability(away, radio.MODES[chosen].sensitivity)) >= .9
        if chosen > 7:
            assert float(radio.heard_probability(away, radio.MODES[chosen - 1].sensitivity)) < .9
    assert adr.best_sf(30_000) == 12


# ---- Énergie ----
def test_the_radio_sleeps_between_the_listening_windows():
    # Deux fenêtres de 8 symboles : 8 × 1,024 ms puis 8 × 32,768 ms, et non une seconde entière.
    assert energy.listening_s(7) == pytest.approx(.2703, abs=1e-4)


def test_a_battery_never_outlives_its_shelf():
    for sf in radio.SPREADING_FACTORS:
        lives = [energy.battery_years(sf, count) for count in (1, 10, 100, 1000)]
        assert lives == sorted(lives, reverse=True) and max(lives) <= energy.SHELF_LIFE_YEARS


def test_battery_life_by_hand():
    # SF12, 144 messages : 144 × (44 × 1,3189 + 11,5 × 0,5243) mA·s et le sommeil, soit 2,59 mAh par jour,
    # plus 75 mAh perdus chaque année par la pile elle-même.
    per_day = (144 * (44 * 1.3189 + 11.5 * .52429) + .0015 * (86400 - 144 * 1.8432)) / 3600
    assert energy.battery_years(12, 144) == pytest.approx(2500 / (per_day * 365 + 75), rel=1e-3)


# ---- Technologies ----
def test_reach_follows_the_published_losses():
    reach = {name: technologies.reach_km(name) for name in technologies.MAX_LOSS_DB}
    assert reach["NB-IoT"] > reach["Sigfox"] > reach["LoRa"] > reach["GPRS"]
    assert all(technologies.reach_km(name, indoor_db=20) < reach[name] / 3 for name in reach)
