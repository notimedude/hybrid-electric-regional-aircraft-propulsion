import hep70_study_v4 as mod
from hep70_study_v4 import simulate_case, build_mission_steps

def _params():
    p = {k: getattr(mod, k) for k in dir(mod) if k.isupper() and not k.startswith('_')}
    p.setdefault('CHARGE_GRID_EFF', 1.00)
    p.setdefault('MAX_PACK_KW_PER_KG', 2.0)
    return p

def test_baseline_simulation():
    p = _params()
    base = simulate_case(0.0, 1.00, 600.0, p)
    assert abs(base['m_TO_kg'] - 21734.6) < 0.5
    assert base['converged'] is True
    assert base['bat_power_ok'] is True

def test_charging_loss_increases_hybrid_energy_delta():
    p = _params()
    b0 = simulate_case(0.0, 1.00, 600.0, p)
    h0 = simulate_case(0.25, 1.00, 600.0, p)
    d0 = (h0['MJ_t_km_exact'] - b0['MJ_t_km_exact']) / b0['MJ_t_km_exact']
    p_loss = dict(p)
    p_loss['CHARGE_GRID_EFF'] = 0.85
    b1 = simulate_case(0.0, 1.00, 600.0, p_loss)
    h1 = simulate_case(0.25, 1.00, 600.0, p_loss)
    d1 = (h1['MJ_t_km_exact'] - b1['MJ_t_km_exact']) / b1['MJ_t_km_exact']
    assert d1 > d0

def test_mission_steps_non_empty():
    p = _params()
    steps = build_mission_steps(p)
    assert len(steps) > 0
