from __future__ import annotations

import pytest

from climate_dsge.modfile import read_mod, read_parameters
from climate_dsge.steady_state import govbar_for_government_share, great_ratios
from tests.conftest import BASE, MODEL


def test_base_shares_of_gdp() -> None:
    r = great_ratios(read_parameters(BASE))
    assert (r.consumption, r.investment, r.government, r.exports) == pytest.approx(
        (0.5659, 0.2048, 0.2293, 0.3735), abs=5e-5
    )
    assert abs(r.goods_market_residual) < 1e-12


def test_the_model_keeps_the_base_government_share() -> None:
    assert great_ratios(read_mod(MODEL).parameters).government == pytest.approx(
        great_ratios(read_parameters(BASE)).government, abs=1e-4
    )


def test_closed_form_govbar_inverts_the_base_steady_state() -> None:
    p = read_parameters(BASE)
    share = great_ratios(p).government
    assert govbar_for_government_share(p, share) == pytest.approx(p["Govbar"], abs=1e-12)
