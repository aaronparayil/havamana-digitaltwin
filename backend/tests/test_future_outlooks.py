"""Tests for the scenario name in GET /api/forecast/future."""
import pytest


def outlook(client, **query):
    return client.get("/api/forecast/future", query_string=query)


@pytest.mark.parametrize("bad", ["banana", "", "Immediate", "upcoming_monsoon "])
def test_unknown_scenario_returns_400(client, bad):
    res = outlook(client, scenario=bad)
    assert res.status_code == 400
    assert "upcoming_monsoon" in res.get_json()["error"]  # lists the valid names
    assert client.model.inputs == []  # rejected before the model runs


@pytest.mark.parametrize("scenario", [
    "immediate", "upcoming_monsoon", "monsoon_surge", "upcoming_summer", "north_heatwave",
    "post_monsoon", "bengaluru_showers", "upcoming_winter", "winter_chill",
])
def test_every_known_scenario_still_works(client, scenario):
    assert outlook(client, scenario=scenario).status_code == 200


def test_no_scenario_means_immediate(client):
    assert outlook(client).get_json() == outlook(client, scenario="immediate").get_json()
