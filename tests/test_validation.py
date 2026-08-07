from etl import synthetic, validation

def test_clean_data_passes_all_checks():
    df = synthetic.generate(500, seed=3)
    _, failed = validation.run(df)
    assert failed == []

def test_bad_cap_rate_is_caught():
    df = synthetic.generate(200, seed=4)
    df.loc[df.index[0], "cap_rate"] = 25  # impossible
    _, failed = validation.run(df)
    names = [f[0] for f in failed]
    assert "cap_rate_in_range" in names
