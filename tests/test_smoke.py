from tenk_assistant import main


def test_package_imports() -> None:
    assert not callable(main)
