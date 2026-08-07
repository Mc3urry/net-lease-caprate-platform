from etl import synthetic

def test_generate_shape_and_ranges():
    df = synthetic.generate(300, seed=1)
    assert len(df) == 300
    for col in ["deal_id","tenant_name","sector","credit_tier","cap_rate",
                "remaining_term_years","price","noi","lat","lng","status"]:
        assert col in df.columns
    assert df.cap_rate.between(2.5, 13).all()
    assert df.remaining_term_years.ge(0).all()
    assert set(df.status.unique()) <= {"closed","listing"}

def test_ig_qsr_tighter_than_subig_dollar():
    df = synthetic.generate(3000, seed=2)
    c = df[df.status=="closed"]
    ig_qsr = c[(c.sector=="qsr")&(c.credit_tier=="IG")].cap_rate.mean()
    dollar = c[c.sector=="dollar"].cap_rate.mean()
    assert ig_qsr < dollar   # credit + sector logic holds
