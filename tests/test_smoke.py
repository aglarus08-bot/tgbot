def test_project_smoke():
    from app.config import Settings
    s = Settings("token", ("bamjonok",), "data/test.db")
    assert "bamjonok" in s.admin_usernames
