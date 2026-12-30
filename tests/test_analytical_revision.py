"""Independent exact-state and boundary checks of post-study extensions."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from itertools import product
import math

import numpy as np
import pytest

from market_making.execution import ReservationValueExecution, SmoothExecution
from market_making.execution_analytical import predict, probabilities
from market_making.spread_grid import analyze_grid
from market_making_revision.attribution import (
    attribution, reservation_attribution, reservation_closed_form, reservation_optimum,
)


def close(actual, expected):
    with localcontext() as ctx:
        ctx.prec = 70
        expected = D(expected.numerator)/D(expected.denominator) if isinstance(expected,F) else D(str(expected))
        assert abs(actual-expected) < D("1e-54")


def test_independent_rational_state_sweep():
    # Compute states directly as a two-type lottery, independently of allocation formulas.
    for a,u,i,s,c,d in product([F(0),F(1,4),F(1)], [F(0),F(1,2),F(1)],
                               [F(0),F(1,2),F(1)], [F(0),F(1,4)],
                               [F(0),F(1,8)], [F(0),F(1,2)]):
        def decimal(x):
            with localcontext() as ctx:
                ctx.prec=60
                return D(x.numerator)/D(x.denominator)
        result=attribution(*map(decimal,(a,s,d,c,u,i)))
        f=(1-a)*u+a*i
        A=(1-a)*(s-c)+a*(s-c-d)
        B=f*A
        C=(1-a)*u*(s-c)+a*i*(s-c-d)
        close(result.total,C-A)
        close(result.volume_first,B-A)
        close(result.selection_second,C-B)
        if f:
            beta=a*i/f
            reverse=(1-beta)*(s-c)+beta*(s-c-d)
            close(result.selection_first,reverse-A)
            close(result.volume_second,C-reverse)
            close(result.shapley_volume,((B-A)+(C-reverse))/2)
            close(result.shapley_selection,((reverse-A)+(C-B))/2)
            close(result.interaction,C-B-reverse+A)
            with localcontext() as ctx:
                ctx.prec=60
                close(result.shapley_volume+result.shapley_selection,C-A)
                close(result.selection_first+result.interaction,result.selection_second)
                close(result.volume_first+result.interaction,result.volume_second)
        else:
            assert result.beta is result.reverse_state is result.shapley_ratio is None
        if C == A:
            assert result.volume_first_ratio is result.selection_first_ratio is result.shapley_ratio is None


def test_central_reference_and_closed_form():
    with localcontext() as ctx:
        ctx.prec=60
        r=reservation_attribution(".3",".05",".1",".005",20)
        direct=reservation_closed_form(".3",".05",".1",".005",D(-1).exp())
        close(r.volume_first,direct["volume"])
        close(r.selection_second,direct["selection"])
        close(r.total,direct["total"])
        close(r.volume_first_ratio,F(2,3))
        close(direct["mandatory_break_even"],D(".45"))
        assert r.volume_first < 0 < r.volume_second
        assert r.selection_first_ratio > 1
        assert D(".93") < r.shapley_ratio < D(".94")
        # A two-player symmetric game has identical stand-alone changes.
        symmetric=attribution(".25",".065",".1",0,".25",".75")
        close(symmetric.volume_first,symmetric.selection_first)
        close(symmetric.shapley_volume,symmetric.shapley_selection)


def test_equal_execution_sensitivity_and_no_change():
    for model in (SmoothExecution(20,20),):
        u,i=probabilities(model,".05",".1")
        r=attribution(".3",".05",".1",".005",u,i)
        assert r.beta == D(".3") and r.selection_second == 0
        assert r.selection_first == r.interaction == r.shapley_selection == 0
    r=attribution(".3",".05",".1",".005",1,1)
    assert r.total == r.interaction == 0 and r.shapley_ratio is None


def test_favorable_selection_and_zero_total_cancellation():
    r=attribution(".3",".05",".1",".005",1,".5")
    assert r.selection_second > 0 and r.interaction < 0
    r=attribution(".5",".05",".1",0,0,0)
    assert r.total == 0 and r.beta is None
    r=attribution(".5",".05",".1",0,".5",".5")
    assert r.fill > 0 and r.total == 0 and r.shapley_ratio is None


@pytest.mark.parametrize("a,s,d,c,u",[
    (0,.05,.1,.005,0),(1,.05,.1,.005,.5),(.3,.05,.1,.005,1),
    (.3,.05,.1,.05,0),(.3,.05,0,.005,.5),(.8,.05,.1,.005,.5),
])
def test_reservation_degeneracies(a,s,d,c,u):
    r=attribution(a,s,d,c,u,1)
    f=reservation_closed_form(a,s,d,c,u)
    close(r.total,f["total"])
    close(r.selection_second,f["selection"])
    assert r.volume_first_ratio == f["selection_ratio"]
    if r.total == 0:
        assert f["selection_ratio"] is None


@pytest.mark.parametrize("bad",[True,-.1,1.1,float("nan"),float("inf")])
def test_invalid_probabilities(bad):
    with pytest.raises(ValueError):
        attribution(bad,.05,.1,.005,.5,1)


def test_optimization_candidate_completeness_against_dense_domain():
    # A numerical grid is a lower bound, not a purported proof of the global maximum.
    for a,d,c,k in product([0,.01,.3,.9,1],[0,.1,.3],[0,.005,.08],[5,20,80]):
        r=reservation_optimum(a,d,c,k)
        x=np.linspace(0,max(d,c+1/k)+.1,4001)
        y=(1-a)*np.exp(-k*x)*(x-c)+a*(x<d)*(x-c-d)
        assert float(r["maximum"]) >= float(y.max())-1e-12
        for s in r["maximizers"]:
            value=predict(ReservationValueExecution(k),a,str(s),d,c).per_arrival
            assert value == r["maximum"]
        if a == 1:
            assert r["flat_maximum_intervals"] == [[D(str(d)),None]]
        if d > 0:
            with localcontext() as ctx:
                ctx.prec=60
                close(r["threshold_value"]-r["threshold_left_limit"],D(str(a))*D(str(c)))
        else:
            assert r["jump"] is r["threshold_left_limit"] is None


def test_threshold_and_continuous_grid_counterexamples():
    assert reservation_optimum(.3,.1,.005,20)["maximizers"] == [.1]
    assert reservation_optimum(.3,.1,.005,5)["maximizers"] == [.205]
    low=reservation_optimum(.01,.3,.005,20)
    assert 0 < low["maximizers"][0] < .3
    assert reservation_optimum(0,.1,.005,20)["maximizers"] == pytest.approx([.055],abs=1e-15)
    grid=analyze_grid(ReservationValueExecution(20),0,.1,.005,[".05",".06"])
    assert grid["per_arrival_optimum"]["spreads"] == [D(".06")]
    at=reservation_attribution(.3,.1,.1,.005,20)
    below=reservation_attribution(.3,".099999999",.1,.005,20)
    assert at.beta == 0 and below.beta > 0
    assert math.isclose(float(at.selective-below.selective),.0015,abs_tol=1e-9)
