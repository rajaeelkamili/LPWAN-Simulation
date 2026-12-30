import math

import numpy as np
import pytest

from lpwan import network, radio

rng = lambda seed=0: np.random.default_rng(seed)


# ---- Les appareils et la couverture ----
def test_nodes_are_spread_over_the_surface():
    away = np.linalg.norm(network.place_nodes(100_000, rng()), axis=1)
    # La moitié du rayon ne couvre qu'un quart de la surface.
    assert (away < radio.AREA_RADIUS_M / 2).mean() == pytest.approx(.25, abs=.01)
    assert away.max() <= radio.AREA_RADIUS_M


def test_coverage_of_the_area():
    assert float(np.nanmean(network.coverage_map(1, 7)[1])) == pytest.approx(.63, abs=.01)


def test_the_centre_is_covered_and_nothing_drops_at_the_edges():
    for count in (1, 3, 5):
        assert network.coverage_ring(50, count, 7) > .95
    ring = [network.coverage_ring(away, 5, 12) for away in range(100, 5500, 300)]
    assert min(ring) > .99


def test_more_gateways_cover_more():
    means = [float(np.nanmean(network.coverage_map(count, 7)[1])) for count in (1, 3, 5)]
    assert means == sorted(means)
    with pytest.raises(ValueError):
        network.gateway_positions(4)


# ---- Le canal ----
def test_ten_messages_a_day_hardly_collide():
    """L'ancienne interface multipliait par 24 au lieu de diviser et affichait 22 %."""
    assert network.no_collision(200, 10 / 24, 7) == pytest.approx(.997, abs=.001)


def test_channels_share_the_load():
    assert network.channel_load(300, 6, 9, 3) == pytest.approx(network.channel_load(100, 6, 9, 1))
    assert network.no_collision(300, 6, 9, 8) > network.no_collision(300, 6, 9, 3) > network.no_collision(300, 6, 9, 1)


def test_duty_cycle():
    assert [network.max_messages_per_hour(sf) for sf in radio.SPREADING_FACTORS] == [636, 349, 194, 97, 48, 27]
    assert network.allowed_rate(12, 10) == 10
    assert network.allowed_rate(12, 60) == pytest.approx(36 / 1.3189, abs=.01)


def test_enough_nodes_and_not_one_more():
    for sf in radio.SPREADING_FACTORS:
        most = network.max_nodes(6, sf)
        assert network.no_collision(most, 6, sf) >= .9 > network.no_collision(most + 1, 6, sf)
        assert network.no_collision(network.busiest_nodes(6, sf), 6, sf) == pytest.approx(math.exp(-1), abs=.005)


# ---- La simulation ----
def slow_simulation(nodes, sf, per_hour, seed, gateways, channels, capture):
    """La même expérience, écrite naïvement : chaque message est comparé à tous les autres."""
    draw, airtime = rng(seed), radio.MODES[sf].airtime_s
    away = np.linalg.norm(network.place_nodes(nodes, draw)[:, None, :] - network.gateway_positions(gateways), axis=-1)
    power = radio.received_dbm(away) + draw.normal(0, radio.SHADOWING_DB, away.shape)
    sender = np.repeat(np.arange(nodes), draw.poisson(per_hour, nodes))
    channel, start = draw.integers(channels, size=sender.size), draw.random(sender.size) * 3600
    received = 0
    for i in range(sender.size):
        for g in range(gateways):
            mine = power[sender[i], g]
            rivals = [power[sender[j], g] for j in range(sender.size) if sender[j] != sender[i] and channel[j] == channel[i]
                      and abs(start[i] - start[j]) < airtime and power[sender[j], g] >= radio.MODES[sf].sensitivity]
            if mine >= radio.MODES[sf].sensitivity and all(capture and mine >= rival + network.CAPTURE_DB for rival in rivals):
                received += 1
                break
    return sender.size, received


@pytest.mark.parametrize("sf, gateways, channels, capture", [(12, 1, 1, False), (12, 1, 1, True), (11, 3, 1, True), (12, 1, 3, False), (10, 5, 3, True)])
def test_the_fast_simulation_counts_like_the_naive_one(sf, gateways, channels, capture):
    for seed in range(3):
        fast = network.simulate(60, sf, 10, rng(seed), gateways=gateways, channels=channels, capture=capture)
        assert (fast.sent, fast.received) == slow_simulation(60, sf, 10, seed, gateways, channels, capture)


@pytest.mark.parametrize("sf, nodes, channels", [(7, 500, 1), (9, 300, 1), (12, 100, 1), (12, 300, 3)])
def test_the_simulation_agrees_with_the_formula(sf, nodes, channels):
    heard = float(np.nanmean(network.coverage_map(1, sf)[1]))
    mean, error = network.repeat(30, 5, "survival", nodes=nodes, sf=sf, messages_per_hour=6, channels=channels)
    assert mean == pytest.approx(network.no_collision(nodes * heard, 6, sf, channels), abs=2 * error + .005)


def test_capture_and_gateways_help():
    options = dict(nodes=300, sf=9, messages_per_hour=20)
    plain, kept = (network.repeat(8, 1, capture=flag, **options)[0] for flag in (False, True))
    assert kept > plain
    assert network.repeat(8, 1, capture=True, gateways=5, **options)[0] > kept


def test_same_seed_same_result():
    assert network.simulate(50, 9, 6, rng(3)) == network.simulate(50, 9, 6, rng(3))
    assert network.simulate(1, 7, 0, rng()).delivery == 1.0


def test_confidence_interval():
    """Un intervalle à 95 % doit contenir la vraie valeur dans environ 95 % des cas."""
    options = dict(nodes=20, sf=9, messages_per_hour=6)
    truth = float(np.mean([network.simulate(rng=rng((99, i)), **options).delivery for i in range(4000)]))
    inside = [abs(mean - truth) <= error for mean, error in (network.repeat(10, seed, **options) for seed in range(300))]
    assert .90 <= np.mean(inside) <= .985


def test_the_day_is_a_share_of_the_peak():
    activity = network.daily_activity()
    assert activity.shape == (24,) and activity.max() == 1 and activity.min() > 0
